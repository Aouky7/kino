import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.AbstractList;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/**
 * Drives SourceViewModel.hasPlayableDetail(AbsXml) from one side's converted
 * JAR.  Every target/support class must report the expected JAR as its
 * CodeSource and issued Gson must come from the library JAR; Android and
 * LiveData types are test doubles from core_search_jvm.  No Android, device,
 * network or plugin code is executed.
 */
public final class PlayableDetailHarness {
    private PlayableDetailHarness() { }

    private static final String SOURCE_CLASS = "com.github.tvbox.osc.viewmodel.SourceViewModel";
    private static final String[] SUPPORT_CLASSES = {
        "com.github.tvbox.osc.bean.AbsXml",
        "com.github.tvbox.osc.bean.Movie",
        "com.github.tvbox.osc.bean.Movie$Video",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo",
        "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean",
    };
    private static final String GSON_CLASS = "com.google.gson.Gson";

    public static void main(String[] args) throws Exception {
        if (args.length != 6) {
            throw new IllegalArgumentException(
                    "usage: PlayableDetailHarness <fixture> <output> <sourceJar> <supportJar> <libraryJar> <origins>");
        }
        Path sourceJar = Paths.get(args[2]).toRealPath();
        Path supportJar = Paths.get(args[3]).toRealPath();
        Path libraryJar = Paths.get(args[4]).toRealPath();
        JsonObject origins = verifyOrigins(sourceJar, supportJar, libraryJar);
        Files.write(Paths.get(args[5]), origins.toString().getBytes(StandardCharsets.UTF_8));

        String raw = new String(Files.readAllBytes(Paths.get(args[0])), StandardCharsets.UTF_8);
        JsonArray cases = JsonParser.parseString(raw).getAsJsonArray();
        JsonArray out = new JsonArray();
        for (JsonElement element : cases) {
            out.add(runCase(element.getAsJsonObject()));
        }
        Files.write(Paths.get(args[1]), out.toString().getBytes(StandardCharsets.UTF_8));
        // SourceViewModel's static initializer creates non-daemon executors.
        System.exit(0);
    }

    private static JsonObject verifyOrigins(Path sourceJar, Path supportJar, Path libraryJar) throws Exception {
        ClassLoader loader = PlayableDetailHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        verifyClass(sourceJar, SOURCE_CLASS, loader, origins);
        for (String name : SUPPORT_CLASSES) {
            verifyClass(supportJar, name, loader, origins);
        }
        verifyClass(libraryJar, GSON_CLASS, loader, origins);
        JsonObject report = new JsonObject();
        report.addProperty("targetOriginsVerified", true);
        report.addProperty("gsonOriginVerified", true);
        report.addProperty("expectedJar", sourceJar.toString());
        report.addProperty("expectedSupportJar", supportJar.toString());
        report.addProperty("expectedLibraryJar", libraryJar.toString());
        report.add("origins", origins);
        return report;
    }

    private static void verifyClass(Path expectedJar, String name, ClassLoader loader,
                                    JsonObject origins) throws Exception {
        Class<?> type = Class.forName(name, false, loader);
        if (type.getClassLoader() != loader) {
            throw new AssertionError("Unexpected class loader for " + name);
        }
        if (type.getProtectionDomain() == null || type.getProtectionDomain().getCodeSource() == null) {
            throw new AssertionError("Missing CodeSource for " + name);
        }
        URL location = type.getProtectionDomain().getCodeSource().getLocation();
        if (location == null) {
            throw new AssertionError("Missing CodeSource location for " + name);
        }
        Path actual = Paths.get(location.toURI()).toRealPath();
        if (!expectedJar.equals(actual)) {
            throw new AssertionError("Wrong CodeSource for " + name + ": " + actual
                    + " expected " + expectedJar);
        }
        origins.addProperty(name, actual.toString());
    }

    private static JsonObject runCase(JsonObject testCase) {
        String name = testCase.has("name") && !testCase.get("name").isJsonNull()
                ? testCase.get("name").getAsString() : "";
        JsonObject observation = new JsonObject();
        observation.addProperty("name", name);
        try {
            AbsXml input = buildAbsXml(testCase.has("absXml") ? testCase.get("absXml") : JsonNull.INSTANCE);
            JsonElement before = dumpAbsXml(input);
            Boolean result = null;
            String exception = null;
            try {
                SourceViewModel model = new SourceViewModel();
                result = Boolean.valueOf(model.hasPlayableDetail(input));
            } catch (Throwable failure) {
                exception = failure.getClass().getName();
            }
            JsonElement after = dumpAbsXml(input);
            if (result == null) {
                observation.add("returned", JsonNull.INSTANCE);
            } else {
                observation.addProperty("returned", result.booleanValue());
            }
            if (exception == null) {
                observation.add("exception", JsonNull.INSTANCE);
            } else {
                observation.addProperty("exception", exception);
            }
            observation.addProperty("inputUnchanged", before.equals(after));
            observation.add("inputBefore", before);
            observation.add("inputAfter", after);
        } catch (Throwable failure) {
            observation.addProperty("buildError",
                    failure.getClass().getName() + ": " + failure.getMessage());
            observation.add("returned", JsonNull.INSTANCE);
            observation.add("exception", JsonNull.INSTANCE);
            observation.addProperty("inputUnchanged", false);
            observation.add("inputBefore", JsonNull.INSTANCE);
            observation.add("inputAfter", JsonNull.INSTANCE);
        }
        return observation;
    }

    private static String nullableString(JsonObject object, String key) {
        if (!object.has(key) || object.get(key).isJsonNull()) return null;
        return object.get(key).getAsString();
    }

    private static AbsXml buildAbsXml(JsonElement spec) {
        if (spec == null || spec.isJsonNull()) return null;
        JsonObject object = spec.getAsJsonObject();
        AbsXml xml = new AbsXml();
        JsonElement movieElement = object.get("movie");
        if (movieElement == null || movieElement.isJsonNull()) {
            xml.movie = null;
        } else {
            JsonObject movieObject = movieElement.getAsJsonObject();
            Movie movie = new Movie();
            JsonElement listElement = movieObject.get("videoList");
            if (listElement == null || listElement.isJsonNull()) {
                movie.videoList = null;
            } else if (listElement.isJsonObject()) {
                movie.videoList = hostileList(listElement.getAsJsonObject());
            } else {
                movie.videoList = buildVideos(listElement.getAsJsonArray());
            }
            xml.movie = movie;
        }
        return xml;
    }

    private static List hostileList(JsonObject marker) {
        String kind = marker.get("hostile").getAsString();
        if ("empty-false-get-oob".equals(kind)) return new HostileEmptyGetList();
        if ("null-iterator".equals(kind)) return new HostileNullIteratorList();
        throw new IllegalArgumentException("Unknown hostile list: " + kind);
    }

    private static List<Movie.Video> buildVideos(JsonArray array) {
        List<Movie.Video> videos = new ArrayList<Movie.Video>();
        for (JsonElement element : array) {
            if (element == null || element.isJsonNull()) {
                videos.add(null);
            } else {
                videos.add(buildVideo(element.getAsJsonObject()));
            }
        }
        return videos;
    }

    private static Movie.Video buildVideo(JsonObject object) {
        Movie.Video video = new Movie.Video();
        JsonElement urlBeanElement = object.get("urlBean");
        if (urlBeanElement == null || urlBeanElement.isJsonNull()) {
            video.urlBean = null;
        } else {
            JsonObject beanObject = urlBeanElement.getAsJsonObject();
            Movie.Video.UrlBean urlBean = new Movie.Video.UrlBean();
            JsonElement infoListElement = beanObject.get("infoList");
            if (infoListElement == null || infoListElement.isJsonNull()) {
                urlBean.infoList = null;
            } else if (infoListElement.isJsonObject()) {
                urlBean.infoList = hostileList(infoListElement.getAsJsonObject());
            } else {
                urlBean.infoList = buildInfos(infoListElement.getAsJsonArray());
            }
            video.urlBean = urlBean;
        }
        return video;
    }

    private static List<Movie.Video.UrlBean.UrlInfo> buildInfos(JsonArray array) {
        List<Movie.Video.UrlBean.UrlInfo> infos = new ArrayList<Movie.Video.UrlBean.UrlInfo>();
        for (JsonElement element : array) {
            if (element == null || element.isJsonNull()) {
                infos.add(null);
            } else {
                JsonObject object = element.getAsJsonObject();
                Movie.Video.UrlBean.UrlInfo info = new Movie.Video.UrlBean.UrlInfo();
                JsonElement beanListElement = object.get("beanList");
                if (beanListElement == null || beanListElement.isJsonNull()) {
                    info.beanList = null;
                } else if (beanListElement.isJsonObject()) {
                    info.beanList = hostileList(beanListElement.getAsJsonObject());
                } else {
                    info.beanList = buildBeans(beanListElement.getAsJsonArray());
                }
                infos.add(info);
            }
        }
        return infos;
    }

    private static List<Movie.Video.UrlBean.UrlInfo.InfoBean> buildBeans(JsonArray array) {
        List<Movie.Video.UrlBean.UrlInfo.InfoBean> beans =
                new ArrayList<Movie.Video.UrlBean.UrlInfo.InfoBean>();
        for (JsonElement element : array) {
            if (element == null || element.isJsonNull()) {
                beans.add(null);
            } else {
                JsonObject object = element.getAsJsonObject();
                beans.add(new Movie.Video.UrlBean.UrlInfo.InfoBean(
                        nullableString(object, "name"), nullableString(object, "url")));
            }
        }
        return beans;
    }

    private static JsonElement dumpAbsXml(AbsXml xml) {
        if (xml == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.add("movie", dumpMovie(xml.movie));
        return out;
    }

    private static JsonElement dumpMovie(Movie movie) {
        if (movie == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.add("videoList", dumpVideos(movie.videoList));
        return out;
    }

    private static JsonElement hostileMarker(Object list) {
        if (list instanceof HostileEmptyGetList) {
            JsonObject marker = new JsonObject();
            marker.addProperty("hostile", "empty-false-get-oob");
            return marker;
        }
        if (list instanceof HostileNullIteratorList) {
            JsonObject marker = new JsonObject();
            marker.addProperty("hostile", "null-iterator");
            return marker;
        }
        return null;
    }

    private static JsonElement dumpVideos(List<?> list) {
        if (list == null) return JsonNull.INSTANCE;
        JsonElement marker = hostileMarker(list);
        if (marker != null) return marker;
        JsonArray array = new JsonArray();
        for (Object item : list) {
            array.add(item == null ? JsonNull.INSTANCE : dumpVideo((Movie.Video) item));
        }
        return array;
    }

    private static JsonElement dumpVideo(Movie.Video video) {
        JsonObject out = new JsonObject();
        out.add("urlBean", dumpUrlBean(video.urlBean));
        return out;
    }

    private static JsonElement dumpUrlBean(Movie.Video.UrlBean urlBean) {
        if (urlBean == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.add("infoList", dumpInfos(urlBean.infoList));
        return out;
    }

    private static JsonElement dumpInfos(List<?> list) {
        if (list == null) return JsonNull.INSTANCE;
        JsonElement marker = hostileMarker(list);
        if (marker != null) return marker;
        JsonArray array = new JsonArray();
        for (Object item : list) {
            array.add(item == null ? JsonNull.INSTANCE
                    : dumpInfo((Movie.Video.UrlBean.UrlInfo) item));
        }
        return array;
    }

    private static JsonElement dumpInfo(Movie.Video.UrlBean.UrlInfo info) {
        JsonObject out = new JsonObject();
        out.add("beanList", dumpBeans(info.beanList));
        return out;
    }

    private static JsonElement dumpBean(Movie.Video.UrlBean.UrlInfo.InfoBean bean) {
        JsonObject out = new JsonObject();
        if (bean.url == null) out.add("url", JsonNull.INSTANCE);
        else out.addProperty("url", bean.url);
        return out;
    }

    private static JsonElement dumpBeans(List<?> list) {
        if (list == null) return JsonNull.INSTANCE;
        JsonElement marker = hostileMarker(list);
        if (marker != null) return marker;
        JsonArray array = new JsonArray();
        for (Object item : list) {
            array.add(item == null ? JsonNull.INSTANCE
                    : dumpBean((Movie.Video.UrlBean.UrlInfo.InfoBean) item));
        }
        return array;
    }

    /** Claims non-empty but get(0) always fails, reaching the unchecked get call. */
    private static final class HostileEmptyGetList extends AbstractList<Object> {
        @Override public Object get(int index) {
            throw new IndexOutOfBoundsException("hostile-empty-get-list");
        }
        @Override public int size() { return 0; }
        @Override public boolean isEmpty() { return false; }
    }

    /** Returns a null iterator once the non-null list guard has passed. */
    private static final class HostileNullIteratorList extends AbstractList<Object> {
        @Override public Object get(int index) {
            throw new UnsupportedOperationException("hostile-null-iterator-list");
        }
        @Override public int size() { return 1; }
        @Override public boolean isEmpty() { return false; }
        @Override public Iterator<Object> iterator() { return null; }
    }
}
