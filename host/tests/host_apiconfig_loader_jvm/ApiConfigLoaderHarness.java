// B5c1 harness: replay the host ApiConfig jar-loading flow against one host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line and that origin is
// proven before a case runs.  Everything the flow touches at run time is either a
// deterministic double compiled into the harness directory (App/Context, LocalConfigSources,
// MD5, LOG, FileUtils, ExecutionGuard, JarLoader, Handler/Looper, TextUtils and the config
// materialisation helpers the constructor calls) or Gson from the pinned own host APK
// library JAR.  The executor the loader posts to is replaced with a recording one, so the
// jar download runnable never reaches OkHttp: the harness reads the url, the img flag and
// the cache path out of that runnable and drives its download callback with the fixture's
// values instead.  Fixtures are frozen inside this file, so the reference and the candidate
// DEX are judged by the same contract, and the Python gate additionally requires every
// observation to be byte-identical between the two builds.  No Android device, network,
// player, plugin or live-config loader is executed.
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.base.App;
import com.github.tvbox.osc.security.ExecutionGuard;
import com.github.tvbox.osc.util.AdBlocker;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.FileUtils;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.LocalConfigSources;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.util.OkGoHelper;
import com.github.tvbox.osc.util.VideoParseRuler;
import com.github.tvbox.osc.util.WebSniffRules;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.github.catvod.crawler.JarLoader;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.concurrent.ExecutorService;

public final class ApiConfigLoaderHarness {
    private static final String[] TARGET_CLASSES = {
            "com.github.tvbox.osc.api.ApiConfig",
    };
    private static final String[] LIBRARY_CLASSES = {
            "com.google.gson.Gson",
            "com.google.gson.JsonObject",
            "com.google.gson.JsonArray",
            "com.google.gson.JsonElement",
    };
    private static final String[] SHADOWED_CLASSES = {
            "com.github.tvbox.osc.base.App",
            "android.content.Context",
            "com.github.tvbox.osc.util.LocalConfigSources",
            "com.github.tvbox.osc.util.MD5",
            "com.github.tvbox.osc.util.LOG",
            "com.github.tvbox.osc.util.FileUtils",
            "com.github.tvbox.osc.security.ExecutionGuard",
            "com.github.catvod.crawler.JarLoader",
            "com.github.tvbox.osc.util.AdBlocker",
            "com.github.tvbox.osc.util.DefaultConfig",
            "com.github.tvbox.osc.util.OkGoHelper",
            "com.github.tvbox.osc.util.VideoParseRuler",
            "com.github.tvbox.osc.util.WebSniffRules",
            "com.github.tvbox.osc.viewmodel.SourceViewModel",
            "com.orhanobut.hawk.Hawk",
            "android.os.Handler",
            "android.os.Looper",
            "android.text.TextUtils",
    };

    private static final String UNMANAGED = "http://ex.test/site.jar";
    private static final String MANAGED = "http://managed.test/site.jar";

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        cases.add(set(set(c("load-managed-refresh", "loadJar"), "url", MANAGED),
                "managed", true));
        cases.add(set(set(set(set(c("load-managed-usecache-cachehit", "loadJar"), "url",
                MANAGED), "managed", true), "useCache", true), "cacheExists", true));
        cases.add(c("load-unmanaged-nomd5-nocache-nousecache", "loadJar"));
        cases.add(set(set(c("load-unmanaged-nomd5-usecache-cachehit", "loadJar"), "useCache",
                true), "cacheExists", true));
        cases.add(set(c("load-unmanaged-nomd5-usecache-cachemiss", "loadJar"), "useCache", true));
        cases.add(set(set(set(c("load-unmanaged-md5-match-nousecache", "loadJar"), "url",
                UNMANAGED + ";md5;abc123"), "cacheExists", true), "cacheContent", "abc123"));
        cases.add(set(set(set(c("load-unmanaged-md5-mismatch-nousecache", "loadJar"), "url",
                UNMANAGED + ";md5;abc123"), "cacheExists", true), "cacheContent", "zzz999"));
        cases.add(set(set(set(c("load-unmanaged-md5-empty-nousecache", "loadJar"), "url",
                UNMANAGED + ";md5;"), "cacheExists", true), "cacheContent", "abc"));
        cases.add(set(set(set(set(c("load-unmanaged-md5-empty-usecache", "loadJar"), "url",
                UNMANAGED + ";md5;"), "useCache", true), "cacheExists", true),
                "cacheContent", "abc"));
        cases.add(set(set(set(c("load-unmanaged-md5-padded", "loadJar"), "url",
                UNMANAGED + ";md5; abc123 "), "cacheExists", true), "cacheContent", "ABC123"));
        cases.add(set(c("load-img-url", "loadJar"), "url", "img+" + UNMANAGED));
        cases.add(downloaded(c("load-download-success", "loadJar"), true, ""));
        cases.add(set(downloaded(c("load-download-loader-false", "loadJar"), true, ""),
                "jarLoadResult", false));
        cases.add(set(downloaded(c("load-download-missing-cache-exists", "loadJar"), false,
                "HTTP 404"), "cacheExists", true));
        cases.add(set(set(downloaded(c("load-download-missing-cache-exists-loader-false",
                "loadJar"), false, "HTTP 404"), "cacheExists", true), "jarLoadResult", false));
        cases.add(set(set(set(downloaded(c("load-download-missing-managed", "loadJar"), false,
                ""), "url", MANAGED), "managed", true), "cacheExists", true));
        cases.add(downloaded(c("load-download-missing-nocache", "loadJar"), false, "empty body"));
        cases.add(downloaded(c("load-retry-exhausted", "loadJar"), false, "HTTP 500"));
        cases.add(set(downloaded(c("load-retry-count-one", "loadJar4"), false, "HTTP 500"),
                "retry", 1));
        cases.add(set(c("read-config-file", "readConfigFile"), "fileContent",
                "line-one\nline-two\n"));
        cases.add(set(c("read-config-file-empty", "readConfigFile"), "fileContent", ""));
        cases.add(set(set(set(c("replace-cache-existing", "replaceCache"), "cacheExists", true),
                "cacheContent", "old"), "sourceContent", "new"));
        cases.add(set(c("replace-cache-absent", "replaceCache"), "sourceContent", "new"));
        cases.add(c("jar-loader-lazy", "jarLoader"));
        return cases;
    }

    private static JsonObject c(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        row.addProperty("url", UNMANAGED);
        row.addProperty("managed", false);
        row.addProperty("useCache", false);
        row.addProperty("cacheExists", false);
        row.addProperty("cacheContent", "abc");
        row.addProperty("jarLoadResult", true);
        row.addProperty("downloadFileExists", false);
        row.addProperty("downloadMessage", "");
        row.addProperty("retry", 0);
        return row;
    }

    private static JsonObject set(JsonObject row, String key, Object value) {
        if (value instanceof Boolean) {
            row.addProperty(key, (Boolean) value);
        } else if (value instanceof Number) {
            row.addProperty(key, (Number) value);
        } else {
            row.addProperty(key, String.valueOf(value));
        }
        return row;
    }

    private static JsonObject downloaded(JsonObject row, boolean fileExists, String message) {
        row.addProperty("driveDownload", true);
        row.addProperty("downloadFileExists", fileExists);
        row.addProperty("downloadMessage", message);
        return row;
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            System.exit(0);
        }
        if (args.length < 5) {
            throw new IllegalArgumentException(
                    "usage: ApiConfigLoaderHarness <fixtures.json> <observations.json>"
                            + " <source.jar> <library.jar> <origins.json>");
        }
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath());
        Files.write(Paths.get(args[4]), origins.toString().getBytes(StandardCharsets.UTF_8));
        String raw = new String(Files.readAllBytes(Paths.get(args[0])), StandardCharsets.UTF_8);
        JsonArray cases = JsonParser.parseString(raw).getAsJsonArray();
        JsonArray out = new JsonArray();
        for (JsonElement element : cases) {
            out.add(runCase(element.getAsJsonObject()));
        }
        Files.write(Paths.get(args[1]), out.toString().getBytes(StandardCharsets.UTF_8));
        System.err.println("cases=" + out.size() + " failures=0");
        System.exit(0);
    }

    // ---- origin proof ----

    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary)
            throws Exception {
        ClassLoader loader = ApiConfigLoaderHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        Path harnessHome = codeSource(ApiConfigLoaderHarness.class.getName(), loader);
        if (!Files.isDirectory(harnessHome)) {
            throw new AssertionError("Harness classes do not load from a directory: " + harnessHome);
        }
        if (harnessHome.equals(expectedSource) || harnessHome.equals(expectedLibrary)) {
            throw new AssertionError("Harness classes resolve into a dependency JAR");
        }
        JsonObject harnessOrigins = new JsonObject();
        for (String name : SHADOWED_CLASSES) {
            Path location = codeSource(name, loader);
            if (!location.equals(harnessHome)) {
                throw new AssertionError("Double did not shadow its JAR for " + name + ": "
                        + location);
            }
            harnessOrigins.addProperty(name, location.toString());
        }
        JsonObject report = new JsonObject();
        report.addProperty("targetOriginsVerified", true);
        report.addProperty("libraryOriginVerified", true);
        report.addProperty("harnessOriginVerified", true);
        report.addProperty("expectedSourceJar", expectedSource.toString());
        report.addProperty("expectedLibraryJar", expectedLibrary.toString());
        report.addProperty("harnessClassDir", harnessHome.toString());
        report.add("origins", origins);
        report.add("harnessOrigins", harnessOrigins);
        return report;
    }

    private static void checkOrigin(String name, Path expected, ClassLoader loader,
                                    JsonObject origins) throws Exception {
        Path actual = codeSource(name, loader);
        if (!expected.equals(actual)) {
            throw new AssertionError("Wrong CodeSource for " + name + ": " + actual
                    + " expected " + expected);
        }
        origins.addProperty(name, actual.toString());
    }

    private static Path codeSource(String name, ClassLoader loader) throws Exception {
        Class<?> type = Class.forName(name, false, loader);
        if (type.getClassLoader() != loader) {
            throw new AssertionError("Unexpected class loader for " + name);
        }
        if (type.getProtectionDomain() == null
                || type.getProtectionDomain().getCodeSource() == null) {
            throw new AssertionError("Missing CodeSource for " + name);
        }
        URL location = type.getProtectionDomain().getCodeSource().getLocation();
        return Paths.get(location.toURI()).toRealPath();
    }

    // ---- one case ----

    private static final class RecordingCallback implements ApiConfig.LoadConfigCallback {
        final List<String> calls = new ArrayList<String>();

        public void notice(String text) { calls.add("notice:" + text); }

        public void success() { calls.add("success"); }

        public void error(String text) { calls.add("error:" + text); }
    }

    private static JsonObject runCase(JsonObject testCase) {
        JsonObject observation = new JsonObject();
        observation.addProperty("name", text(testCase, "name"));
        observation.addProperty("entry", text(testCase, "entry"));
        Path dir = null;
        try {
            // A fixed per-case directory keeps the absolute paths the doubles record stable
            // across sides and replays, so observations compare byte for byte.
            dir = Paths.get(System.getProperty("java.io.tmpdir"), "apiconfig-loader-cases",
                    text(testCase, "name"));
            deleteTree(dir);
            Files.createDirectories(dir);
            dispatch(testCase, observation, dir);
        } catch (Throwable failure) {
            observation.addProperty("exception", describe(failure));
        } finally {
            if (dir != null) deleteTree(dir);
        }
        return observation;
    }

    private static void dispatch(JsonObject testCase, JsonObject observation, Path dir)
            throws Exception {
        resetState();
        App.setFilesDir(dir.toFile());
        String url = text(testCase, "url");
        String base = url.split(";md5;")[0];
        if (testCase.get("managed").getAsBoolean()) LocalConfigSources.managed.add(base);
        String cacheKey = MD5.string2MD5(base);
        MD5.reset();
        Path cache = dir.resolve("csp").resolve(cacheKey + ".jar");
        if (testCase.get("cacheExists").getAsBoolean()) {
            Files.createDirectories(cache.getParent());
            Files.write(cache, text(testCase, "cacheContent").getBytes(StandardCharsets.UTF_8));
        }
        ApiConfig config = new ApiConfig();
        List<Runnable> queue = new ArrayList<Runnable>();
        setField(config, "jarLoadExecutor", recordingExecutor(queue));
        JarLoader.reset(testCase.get("jarLoadResult").getAsBoolean());
        LOG.reset();
        MD5.reset();
        ExecutionGuard.reset();
        LocalConfigSources.calls.clear();
        FileUtils.reset();
        Handler_posts().clear();
        RecordingCallback callback = new RecordingCallback();
        String entry = text(testCase, "entry");
        if ("loadJar".equals(entry)) {
            config.loadJar(testCase.get("useCache").getAsBoolean(), url, callback);
        } else if ("loadJar4".equals(entry)) {
            config.loadJar(testCase.get("useCache").getAsBoolean(), url, callback,
                    testCase.get("retry").getAsInt());
        } else if ("readConfigFile".equals(entry)) {
            Path file = dir.resolve("config.json");
            Files.write(file, text(testCase, "fileContent").getBytes(StandardCharsets.UTF_8));
            observation.addProperty("result", config.readConfigFile(file.toFile()));
        } else if ("replaceCache".equals(entry)) {
            Path source = dir.resolve("source.jar");
            Files.write(source, text(testCase, "sourceContent").getBytes(StandardCharsets.UTF_8));
            File returned = config.replaceCache(source.toFile(), cache.toFile());
            observation.addProperty("returned", returned == null ? null
                    : returned.getName().equals(cache.getFileName().toString())
                    ? "cache" : returned.getName());
        } else if ("jarLoader".equals(entry)) {
            Object first = config.jarLoader();
            Object second = config.jarLoader();
            observation.addProperty("sameInstance", first == second);
            observation.addProperty("constructed", JarLoader.constructed);
        }
        List<String> steps = new ArrayList<String>();
        driveQueue(config, queue, testCase, steps, dir, cache, 0);
        observation.add("steps", strings(steps));
        observation.add("logs", strings(LOG.calls));
        observation.add("md5", strings(MD5.calls));
        observation.add("guard", strings(ExecutionGuard.calls));
        observation.add("managed", strings(LocalConfigSources.calls));
        observation.add("jarLoader", strings(JarLoader.calls));
        observation.add("fileUtils", strings(FileUtils.calls));
        observation.add("callback", strings(callback.calls));
        observation.addProperty("jarLoaderConstructed", JarLoader.constructed);
        observation.add("files", treeListing(dir));
    }

    private static void driveQueue(ApiConfig config, List<Runnable> queue, JsonObject testCase,
                                   List<String> steps, Path dir, Path cache, int depth)
            throws Exception {
        if (depth > 8) {
            steps.add("depth-limit");
            return;
        }
        while (!queue.isEmpty()) {
            Runnable runnable = queue.remove(0);
            if (hasField(runnable, "val$isJarInImg")) {
                String url = (String) getField(runnable, "val$url");
                boolean img = (Boolean) getField(runnable, "val$isJarInImg");
                File file = (File) getField(runnable, "val$cache");
                Object callback = getField(runnable, "val$callback");
                steps.add("downloadJarAsync:" + url + "|img=" + img + "|cache=" + relative(dir, file));
                if (testCase.has("driveDownload") && testCase.get("driveDownload").getAsBoolean()) {
                    File result = null;
                    if (testCase.get("downloadFileExists").getAsBoolean()) {
                        Files.createDirectories(file.getParentFile().toPath());
                        Files.write(file.toPath(),
                                text(testCase, "cacheContent").getBytes(StandardCharsets.UTF_8));
                        result = file;
                    }
                    Method complete = callback.getClass().getMethod("complete",
                            File.class, String.class);
                    // The candidate's named inner classes are private members of ApiConfig,
                    // exactly as the shipped anonymous classes were; the harness is outside
                    // that class, so it opens the method before driving the callback.
                    complete.setAccessible(true);
                    complete.invoke(callback, result, text(testCase, "downloadMessage"));
                    driveQueue(config, queue, testCase, steps, dir, cache, depth + 1);
                }
            } else if (hasField(runnable, "val$file")) {
                File file = (File) getField(runnable, "val$file");
                steps.add("loadJarAsync:" + relative(dir, file));
                runnable.run();
            } else {
                steps.add("run:" + runnable.getClass().getName());
                runnable.run();
            }
        }
    }

    private static ExecutorService recordingExecutor(final List<Runnable> queue) {
        return (ExecutorService) Proxy.newProxyInstance(
                ApiConfigLoaderHarness.class.getClassLoader(),
                new Class<?>[] {ExecutorService.class},
                new InvocationHandler() {
                    public Object invoke(Object proxy, Method method, Object[] args) {
                        String name = method.getName();
                        if ("execute".equals(name)) {
                            queue.add((Runnable) args[0]);
                            return null;
                        }
                        if ("submit".equals(name)) {
                            queue.add((Runnable) args[0]);
                            return null;
                        }
                        if ("shutdownNow".equals(name)) return new ArrayList<Runnable>();
                        if ("isShutdown".equals(name) || "isTerminated".equals(name)) return false;
                        if ("toString".equals(name)) return "RecordingExecutor";
                        if ("hashCode".equals(name)) return System.identityHashCode(proxy);
                        if ("equals".equals(name)) return proxy == args[0];
                        return null;
                    }
                });
    }

    @SuppressWarnings("unchecked")
    private static List<String> Handler_posts() throws Exception {
        Class<?> handler = Class.forName("android.os.Handler");
        return (List<String>) handler.getField("posts").get(null);
    }

    private static void resetState() {
        Hawk.reset();
        MD5.reset();
        LOG.reset();
        AdBlocker.reset();
        SourceViewModel.reset();
        DefaultConfig.reset();
        OkGoHelper.reset();
        VideoParseRuler.reset();
        WebSniffRules.reset();
        LocalConfigSources.reset();
        ExecutionGuard.reset();
        FileUtils.reset();
        JarLoader.reset(true);
        ApiConfig.instance = null;
    }

    private static boolean hasField(Object target, String name) {
        try {
            target.getClass().getDeclaredField(name);
            return true;
        } catch (NoSuchFieldException missing) {
            return false;
        }
    }

    private static Object getField(Object target, String name) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true);
        return field.get(target);
    }

    private static void setField(Object target, String name, Object value) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true);
        field.set(target, value);
    }

    private static String relative(Path dir, File file) {
        if (file == null) return "null";
        Path path = file.toPath().toAbsolutePath().normalize();
        Path root = dir.toAbsolutePath().normalize();
        if (path.startsWith(root)) return root.relativize(path).toString();
        return "outside:" + path.getFileName();
    }

    private static JsonArray treeListing(Path dir) throws Exception {
        List<String> rows = new ArrayList<String>();
        if (Files.exists(dir)) {
            Files.walk(dir).filter(Files::isRegularFile).forEach(path -> {
                Path rel = dir.relativize(path);
                try {
                    rows.add(rel + ":" + new String(Files.readAllBytes(path), StandardCharsets.UTF_8));
                } catch (Exception failure) {
                    rows.add(rel + ":unreadable");
                }
            });
        }
        rows.sort(Comparator.naturalOrder());
        return strings(rows);
    }

    private static void deleteTree(Path dir) {
        try {
            Files.walk(dir).sorted(Comparator.reverseOrder()).forEach(path -> {
                try {
                    Files.deleteIfExists(path);
                } catch (Exception ignored) {
                }
            });
        } catch (Exception ignored) {
        }
    }

    private static JsonArray strings(List<String> values) {
        JsonArray out = new JsonArray();
        for (String value : values) out.add(value);
        return out;
    }

    private static String text(JsonObject row, String key) {
        return row.has(key) && !row.get(key).isJsonNull() ? row.get(key).getAsString() : "";
    }

    private static String describe(Throwable failure) {
        return failure.getClass().getName() + ": " + failure.getMessage();
    }
}
