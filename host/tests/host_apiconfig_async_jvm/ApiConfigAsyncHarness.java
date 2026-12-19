// B5f harness: replay the host ApiConfig async fetch and jar download runnables against
// one host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line and that origin is
// proven before a case runs.  Everything the three submit methods and the six runnables
// touch at run time is either a deterministic double compiled into the harness directory
// (Hawk, LOG, MD5, FileUtils, LocalConfigSources, TextUtils, Base64, DefaultConfig,
// OkGoHelper, ProxyRule, ParseBean, IJKCode, SourceBean, LiveChannelItem/Group,
// TxtSubscribe, JarLoader, JsLoader, pyLoader, ExecutionGuard, Handler/Looper, Activity,
// the okhttp3 request/response doubles and the config helpers the constructor calls) or
// Gson from the pinned own host APK library JAR.
//
// The two executors (`configLoadExecutor`, `jarLoadExecutor`) are replaced with a recording
// executor that runs each submitted runnable inline, and the Handler double runs the
// posted result runnable inline too, so the callback each runnable reports is observed
// directly.  The okhttp3 doubles answer a scripted status/body/exception, so no socket is
// ever opened.  Fixtures are frozen inside this file and the Python gate additionally
// requires every observation to be byte-identical between the two builds.  No Android
// device, network, player or plugin is executed.
import android.app.Activity;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.SourceBean;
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
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import java.io.File;
import java.io.FileOutputStream;
import java.lang.reflect.Field;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.AbstractExecutorService;
import java.util.concurrent.TimeUnit;
import okhttp3.OkHttpClient;

public final class ApiConfigAsyncHarness {
    private static final String[] TARGET_CLASSES = {
            "com.github.tvbox.osc.api.ApiConfig",
    };
    private static final String[] LIBRARY_CLASSES = {
            "com.google.gson.Gson",
            "com.google.gson.JsonObject",
            "com.google.gson.JsonArray",
            "com.google.gson.JsonElement",
            "com.google.gson.JsonParser",
    };
    private static final String[] SHADOWED_CLASSES = {
            "android.app.Activity",
            "android.content.Context",
            "android.os.Handler",
            "android.os.Looper",
            "android.text.TextUtils",
            "android.util.Base64",
            "com.github.catvod.crawler.JarLoader",
            "com.github.catvod.crawler.JsLoader",
            "com.github.catvod.crawler.Spider",
            "com.github.catvod.crawler.pyLoader",
            "com.github.catvod.crawler.python.IPyLoader",
            "com.github.catvod.net.OkHttp",
            "com.github.tvbox.osc.base.App",
            "com.github.tvbox.osc.bean.IJKCode",
            "com.github.tvbox.osc.bean.LiveChannelGroup",
            "com.github.tvbox.osc.bean.LiveChannelItem",
            "com.github.tvbox.osc.bean.LiveSettingGroup",
            "com.github.tvbox.osc.bean.LiveSettingItem",
            "com.github.tvbox.osc.bean.ParseBean",
            "com.github.tvbox.osc.bean.ProxyRule",
            "com.github.tvbox.osc.bean.SourceBean",
            "com.github.tvbox.osc.player.MediaUriResolver",
            "com.github.tvbox.osc.security.ExecutionGuard",
            "com.github.tvbox.osc.server.ControlManager",
            "com.github.tvbox.osc.util.AES",
            "com.github.tvbox.osc.util.AdBlocker",
            "com.github.tvbox.osc.util.DefaultConfig",
            "com.github.tvbox.osc.util.FileUtils",
            "com.github.tvbox.osc.util.HistoryHelper",
            "com.github.tvbox.osc.util.LOG",
            "com.github.tvbox.osc.util.LocalConfigSources",
            "com.github.tvbox.osc.util.M3u8",
            "com.github.tvbox.osc.util.MD5",
            "com.github.tvbox.osc.util.OkGoHelper",
            "com.github.tvbox.osc.util.RegexUtils",
            "com.github.tvbox.osc.util.VideoParseRuler",
            "com.github.tvbox.osc.util.WebSniffRules",
            "com.github.tvbox.osc.util.live.TxtSubscribe",
            "com.github.tvbox.osc.viewmodel.SourceViewModel",
            "com.orhanobut.hawk.Hawk",
            "okhttp3.Call",
            "okhttp3.OkHttpClient",
            "okhttp3.Request",
            "okhttp3.Response",
            "okhttp3.ResponseBody",
            "org.json.JSONObject",
    };

    private static final String API_URL = "http://cfg.test/api.json";
    private static final String REQUEST_URL = "http://cfg.test/api.json?key=1";
    private static final String CONFIG_KEY = "cfgkey";
    private static final String CONFIG_BODY = "{\"sites\":[{\"key\":\"a\"}]}";
    private static final String IMG_BODY =
            "abcdefgh**aHR0cDovL2ltZy50ZXN0L2E=";
    private static final String LIVE_BODY = "plain body";

    private static final class FetchRecorder implements ApiConfig.ConfigFetchCallback {
        final List<String> calls = new ArrayList<String>();

        public void success(String body) {
            calls.add("success:" + body);
        }

        public void error(String message) {
            calls.add("error:" + message);
        }
    }

    private static final class JarLoadRecorder implements ApiConfig.JarLoadCallback {
        final List<String> calls = new ArrayList<String>();

        public void complete(boolean ok) {
            calls.add("complete:" + ok);
        }
    }

    private static final class JarDownloadRecorder implements ApiConfig.JarDownloadCallback {
        final List<String> calls = new ArrayList<String>();

        public void complete(File file, String message) {
            calls.add("complete:" + (file == null ? "null" : file.getName()) + ":" + message);
        }
    }

    private static final class InlineExecutor extends AbstractExecutorService {
        final List<String> calls = new ArrayList<String>();

        public void execute(Runnable command) {
            calls.add("execute");
            command.run();
        }

        public void shutdown() { }

        public List<Runnable> shutdownNow() {
            return new ArrayList<Runnable>();
        }

        public boolean isShutdown() {
            return false;
        }

        public boolean isTerminated() {
            return false;
        }

        public boolean awaitTermination(long timeout, TimeUnit unit) {
            return true;
        }
    }

    private static Path cacheDir;

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        cases.add(fetch("fetch-config-ok", 200, CONFIG_BODY, false, "", false));
        cases.add(fetch("fetch-config-http-error", 404, "", false, "", false));
        cases.add(fetch("fetch-config-http-error-managed", 404, "", false, "", true));
        cases.add(fetch("fetch-config-empty-body", 200, null, false, "", false));
        cases.add(fetch("fetch-config-throw", 200, "", true, "socket down", false));
        cases.add(set(set(fetch("fetch-config-clan", 200, CONFIG_BODY, false, "", false),
                "apiUrl", "clan://localhost/cfg/api.json"), "requestUrl",
                "http://cfg.test/clan/api.json"));
        cases.add(set(set(set(c("load-jar-ok", "loadJar"), "flag", true), "key", "jar-ok"),
                "text", "jar-body"));
        cases.add(set(set(set(c("load-jar-false", "loadJar"), "flag", true), "key", "jar-false"),
                "text", "jar-body"));
        cases.add(set(c("load-jar-missing", "loadJar"), "flag", false));
        cases.add(set(set(set(c("load-jar-throw", "loadJar"), "flag", true), "key", "jar-throw"),
                "text", "jar-body"));
        cases.add(download("download-jar-ok", 200, "jar-bytes", false, "", false, false));
        cases.add(download("download-jar-http-error", 404, "", false, "", false, false));
        cases.add(download("download-jar-empty-body", 200, null, false, "", false, false));
        cases.add(download("download-jar-img", 200, IMG_BODY, false, "", true, false));
        cases.add(download("download-jar-img-empty", 200, "no marker", false, "", true, false));
        cases.add(download("download-jar-throw", 200, "", true, "socket down", false, false));
        cases.add(download("download-jar-existing-tmp", 200, "jar-bytes", false, "", false, true));
        return cases;
    }

    private static JsonObject c(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        row.addProperty("apiUrl", API_URL);
        row.addProperty("requestUrl", REQUEST_URL);
        row.addProperty("configKey", CONFIG_KEY);
        row.addProperty("url", "http://jar.test/live.jar");
        row.addProperty("key", "jar-ok");
        row.addProperty("text", "");
        row.addProperty("body", CONFIG_BODY);
        row.addProperty("code", 200);
        row.addProperty("fail", false);
        row.addProperty("message", "");
        row.addProperty("managed", false);
        row.addProperty("flag", false);
        return row;
    }

    private static JsonObject fetch(String name, int code, String body, boolean fail,
                                    String message, boolean managed) {
        JsonObject row = c(name, "fetchConfig");
        row.addProperty("code", code);
        if (body == null) {
            row.add("body", com.google.gson.JsonNull.INSTANCE);
        } else {
            row.addProperty("body", body);
        }
        row.addProperty("fail", fail);
        row.addProperty("message", message);
        row.addProperty("managed", managed);
        return row;
    }

    private static JsonObject download(String name, int code, String body, boolean fail,
                                       String message, boolean img, boolean tmpExists) {
        JsonObject row = c(name, "downloadJar");
        row.addProperty("code", code);
        if (body == null) {
            row.add("body", com.google.gson.JsonNull.INSTANCE);
        } else {
            row.addProperty("body", body);
        }
        row.addProperty("fail", fail);
        row.addProperty("message", message);
        row.addProperty("flag", img);
        row.addProperty("managed", tmpExists);
        return row;
    }

    private static JsonObject set(JsonObject row, String key, Object value) {
        if (value == null) {
            row.add(key, com.google.gson.JsonNull.INSTANCE);
        } else {
            row.addProperty(key, String.valueOf(value));
        }
        return row;
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            System.exit(0);
        }
        if (args.length < 5) {
            throw new IllegalArgumentException(
                    "usage: ApiConfigAsyncHarness <fixtures.json> <observations.json>"
                            + " <source.jar> <library.jar> <origins.json>");
        }
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath());
        Files.write(Paths.get(args[4]), origins.toString().getBytes(StandardCharsets.UTF_8));
        cacheDir = Files.createTempDirectory("apiconfig-async");
        com.github.tvbox.osc.base.App.setFilesDir(cacheDir.toFile());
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
        ClassLoader loader = ApiConfigAsyncHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        Path harnessHome = codeSource(ApiConfigAsyncHarness.class.getName(), loader);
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

    private static JsonObject runCase(JsonObject testCase) {
        JsonObject observation = new JsonObject();
        observation.addProperty("name", text(testCase, "name"));
        observation.addProperty("entry", text(testCase, "entry"));
        try {
            dispatch(testCase, observation);
        } catch (Throwable failure) {
            observation.addProperty("exception", describe(failure));
            observation.addProperty("stack", frames(failure));
        }
        return observation;
    }

    private static void resetState() {
        Hawk.reset();
        LOG.reset();
        AdBlocker.reset();
        SourceViewModel.reset();
        DefaultConfig.reset();
        OkGoHelper.reset();
        VideoParseRuler.reset();
        WebSniffRules.reset();
        MD5.reset();
        LocalConfigSources.reset();
        FileUtils.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        com.github.tvbox.osc.security.ExecutionGuard.reset();
        OkHttpClient.reset(200, "", false, "");
        okhttp3.Response.reset();
        okhttp3.ResponseBody.reset();
        com.github.catvod.net.OkHttp.reset();
        android.os.Handler.posts.clear();
        ApiConfig.instance = null;
    }

    private static void setField(Object target, String name, Object value) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true);
        field.set(target, value);
    }

    private static void clearCache() {
        File[] files = cacheDir.toFile().listFiles();
        if (files != null) {
            for (File file : files) file.delete();
        }
    }

    private static String bodyOf(JsonObject row) {
        if (!row.has("body") || row.get("body").isJsonNull()) return null;
        return row.get("body").getAsString();
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        resetState();
        clearCache();
        ApiConfig config = new ApiConfig();
        InlineExecutor configExecutor = new InlineExecutor();
        InlineExecutor jarExecutor = new InlineExecutor();
        setField(config, "configLoadExecutor", configExecutor);
        setField(config, "jarLoadExecutor", jarExecutor);
        LOG.reset();
        Hawk.calls.clear();
        OkGoHelper.reset();
        OkHttpClient.reset(testCase.get("code").getAsInt(), bodyOf(testCase),
                testCase.get("fail").getAsBoolean(), text(testCase, "message"));
        String entry = text(testCase, "entry");
        Object result = null;
        if ("fetchConfig".equals(entry)) {
            if (testCase.get("managed").getAsBoolean()) {
                LocalConfigSources.managed.add(text(testCase, "apiUrl"));
            }
            FetchRecorder recorder = new FetchRecorder();
            config.fetchConfigAsync(text(testCase, "apiUrl"), text(testCase, "requestUrl"),
                    text(testCase, "configKey"), recorder);
            observation.add("callbackCalls", strings(recorder.calls));
        } else if ("loadJar".equals(entry)) {
            File file = new File(cacheDir.toFile(), text(testCase, "key"));
            if (testCase.get("flag").getAsBoolean()) {
                FileOutputStream stream = new FileOutputStream(file);
                try {
                    stream.write(text(testCase, "text").getBytes(StandardCharsets.UTF_8));
                } finally {
                    stream.close();
                }
            }
            String mode = text(testCase, "key");
            com.github.catvod.crawler.JarLoader.reset(!"jar-false".equals(mode));
            com.github.catvod.crawler.JarLoader.fail = "jar-throw".equals(mode);
            JarLoadRecorder recorder = new JarLoadRecorder();
            config.loadJarAsync(file, recorder);
            observation.add("callbackCalls", strings(recorder.calls));
            observation.addProperty("fileExists", file.exists());
        } else if ("downloadJar".equals(entry)) {
            File cache = new File(cacheDir.toFile(), "downloaded.jar");
            File tmp = new File(cache.getAbsolutePath() + ".tmp");
            if (testCase.get("managed").getAsBoolean()) {
                FileOutputStream stream = new FileOutputStream(tmp);
                try {
                    stream.write("stale".getBytes(StandardCharsets.UTF_8));
                } finally {
                    stream.close();
                }
            }
            JarDownloadRecorder recorder = new JarDownloadRecorder();
            config.downloadJarAsync(text(testCase, "url"), testCase.get("flag").getAsBoolean(),
                    cache, recorder);
            observation.add("callbackCalls", strings(recorder.calls));
            observation.addProperty("cacheExists", cache.exists());
            observation.addProperty("cacheSize", cache.exists() ? cache.length() : -1);
            observation.addProperty("tmpExists", tmp.exists());
        }
        if (result != null) {
            observation.addProperty("result", String.valueOf(result));
        }
        observation.add("configExecutorCalls", strings(configExecutor.calls));
        observation.add("jarExecutorCalls", strings(jarExecutor.calls));
        observation.addProperty("handlerPosts", android.os.Handler.posts.size());
        observation.add("logs", strings(LOG.calls));
        observation.add("okhttpCalls", strings(OkHttpClient.calls));
        observation.add("responseCalls", strings(okhttp3.Response.calls));
        observation.add("bodyCalls", strings(okhttp3.ResponseBody.calls));
        observation.add("fallbackClientCalls", strings(com.github.catvod.net.OkHttp.calls));
        observation.add("okGoCalls", strings(OkGoHelper.calls));
        observation.add("jarLoaderCalls",
                sanitized(com.github.catvod.crawler.JarLoader.calls));
        observation.add("localCalls", strings(LocalConfigSources.calls));
        observation.add("fileCalls", strings(FileUtils.calls));
        return;
    }

    private static JsonArray sanitized(List<String> values) {
        JsonArray out = new JsonArray();
        String root = cacheDir.toString();
        for (String value : values) {
            out.add(value.replace(root, "<cache>"));
        }
        return out;
    }

    private static JsonArray strings(List<String> values) {
        JsonArray out = new JsonArray();
        for (String value : values) out.add(value);
        return out;
    }

    private static String text(JsonObject row, String key) {
        if (!row.has(key) || row.get(key).isJsonNull()) return "";
        return row.get(key).getAsString();
    }

    private static String describe(Throwable failure) {
        return failure.getClass().getName() + ": " + failure.getMessage();
    }

    private static String frames(Throwable failure) {
        StringBuilder builder = new StringBuilder();
        StackTraceElement[] trace = failure.getStackTrace();
        for (int i = 0; i < trace.length && i < 6; i++) {
            builder.append(trace[i].toString()).append(" <- ");
        }
        return builder.toString();
    }
}
