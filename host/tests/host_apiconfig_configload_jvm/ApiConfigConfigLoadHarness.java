// B5e harness: replay the host ApiConfig config-loading seam against one host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line and that origin is
// proven before a case runs.  Everything the eight methods touch at run time is either a
// deterministic double compiled into the harness directory (Hawk, LOG, MD5, FileUtils,
// LocalConfigSources, TextUtils, Base64, DefaultConfig, OkGoHelper, ProxyRule, ParseBean,
// IJKCode, SourceBean, LiveChannelItem/Group, TxtSubscribe, JarLoader, JsLoader, pyLoader,
// ExecutionGuard, Handler/Looper, Activity and the config helpers the constructor calls) or
// Gson from the pinned own host APK library JAR.
//
// `loadConfig` and `loadLiveConfig` hand their fetch callback to the still-sealed
// `fetchConfigAsync`, which posts a runnable to `configLoadExecutor`.  The harness swaps
// that field for a recording executor that never runs the runnable (so no OkHttp request
// happens) and reads the callback out of the captured runnable to drive its success/error
// branches; both sides keep the same sealed `ApiConfig$3`, so the callback under test is
// the batch's own class.  Fixtures are frozen inside this file and the Python gate
// additionally requires every observation to be byte-identical between the two builds.
// No Android device, network, player or plugin is executed.
import android.app.Activity;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.IJKCode;
import com.github.tvbox.osc.bean.LiveChannelGroup;
import com.github.tvbox.osc.bean.LiveSettingGroup;
import com.github.tvbox.osc.bean.LiveSettingItem;
import com.github.tvbox.osc.bean.ParseBean;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.base.App;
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
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.AbstractExecutorService;
import java.util.concurrent.TimeUnit;

public final class ApiConfigConfigLoadHarness {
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
            "org.json.JSONObject",
    };

    private static final String CONFIG_URL = "http://cfg.test/api.json";
    private static final String CONFIG_BODY =
            "{\"sites\":[{\"key\":\"a\",\"api\":\"http://a.test/api\",\"name\":\"A\"}]}";
    private static final String LIVE_URL = "http://cfg.test/live.json";
    private static final String LIVE_BODY =
            "{\"sites\":[{\"key\":\"a\",\"api\":\"http://a.test/api\"}],"
                    + "\"lives\":[{\"name\":\"one\",\"url\":\"http://live.test/one\"}],"
                    + "\"spider\":\"./spider.jar\"}";
    private static final String LIVE_BODY_EMPTY =
            "{\"sites\":[{\"key\":\"a\",\"api\":\"http://a.test/api\"}]}";

    private static final class Recorder implements ApiConfig.LoadConfigCallback {
        final List<String> calls = new ArrayList<String>();

        public void notice(String text) {
            calls.add("notice:" + text);
        }

        public void success() {
            calls.add("success");
        }

        public void error(String text) {
            calls.add("error:" + text);
        }
    }

    private static final class RecordingExecutor extends AbstractExecutorService {
        final List<String> calls = new ArrayList<String>();
        Runnable captured;

        public void execute(Runnable command) {
            captured = command;
            calls.add("execute:" + command.getClass().getName());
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

    private static final class NodeFactory implements ApiConfig.NodeSpiderFactory {
        final List<String> calls = new ArrayList<String>();

        public com.github.catvod.crawler.Spider create(SourceBean bean) {
            calls.add("create:" + (bean == null ? "null" : bean.getKey()));
            return new com.github.catvod.crawler.Spider();
        }
    }

    private static Path cacheDir;

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        cases.add(c("load-config-empty", "loadConfigEmpty"));
        cases.add(set(c("load-config-cached", "loadConfigCached"), "hawk",
                "{\"api_url\":\"" + CONFIG_URL + "\"}"));
        cases.add(set(c("load-config-fetch", "loadConfigFetch"), "hawk",
                "{\"api_url\":\"" + CONFIG_URL + "\"}"));
        cases.add(set(c("load-config-callback-success", "loadConfigCallbackSuccess"), "hawk",
                "{\"api_url\":\"" + CONFIG_URL + "\"}"));
        cases.add(set(c("load-config-callback-switched", "loadConfigCallbackSwitched"), "hawk",
                "{\"api_url\":\"" + CONFIG_URL + "\"}"));
        cases.add(set(c("load-config-callback-switch-api", "loadConfigCallbackSwitchApi"),
                "hawk", "{\"api_url\":\"" + CONFIG_URL + "\"}"));
        cases.add(set(c("load-config-callback-error", "loadConfigCallbackError"), "hawk",
                "{\"api_url\":\"" + CONFIG_URL + "\"}"));
        cases.add(set(c("load-config-callback-error-cached", "loadConfigCallbackErrorCached"),
                "hawk", "{\"api_url\":\"" + CONFIG_URL + "\"}"));
        cases.add(c("load-live-config-empty", "loadLiveConfigEmpty"));
        cases.add(set(c("load-live-config-fetch", "loadLiveConfigFetch"), "hawk",
                "{\"live_api_url\":\"" + LIVE_URL + "\"}"));
        cases.add(set(c("load-live-config-cached", "loadLiveConfigCached"), "hawk",
                "{\"live_api_url\":\"" + LIVE_URL + "\"}"));
        cases.add(set(c("load-live-config-callback-success", "loadLiveConfigCallbackSuccess"),
                "hawk", "{\"live_api_url\":\"" + LIVE_URL + "\"}"));
        cases.add(set(c("load-live-config-callback-success-bad",
                "loadLiveConfigCallbackSuccessBad"), "hawk",
                "{\"live_api_url\":\"" + LIVE_URL + "\"}"));
        cases.add(set(c("load-live-config-callback-error", "loadLiveConfigCallbackError"),
                "hawk", "{\"live_api_url\":\"" + LIVE_URL + "\"}"));
        cases.add(set(c("load-live-config-callback-error-cached",
                "loadLiveConfigCallbackErrorCached"), "hawk",
                "{\"live_api_url\":\"" + LIVE_URL + "\"}"));
        cases.add(set(c("load-live-config-callback-error-managed",
                "loadLiveConfigCallbackErrorManaged"), "hawk",
                "{\"live_api_url\":\"" + LIVE_URL + "\"}"));
        cases.add(set(c("get-csp-node", "getCSPNode"), "text", "/spider/x"));
        cases.add(set(c("get-csp-js", "getCSPJs"), "text", "http://a.test/a.js"));
        cases.add(set(c("get-csp-js-query", "getCSPJsQuery"), "text", "http://a.test/a.js?v=1"));
        cases.add(set(c("get-csp-jar", "getCSPJar"), "text", "http://a.test/a.jar"));
        cases.add(set(c("get-js-csp", "getJsCSP"), "text", "http://a.test/live.js"));
        cases.add(set(c("get-live-csp-js", "getLiveCSPJs"), "text", "http://a.test/live.js"));
        cases.add(c("parse-bean-list", "getParseBeanList"));
        cases.add(c("set-node-factory", "setNodeSpiderFactory"));
        return cases;
    }

    private static JsonObject c(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        row.addProperty("hawk", "{}");
        row.addProperty("text", "");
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
                    "usage: ApiConfigConfigLoadHarness <fixtures.json> <observations.json>"
                            + " <source.jar> <library.jar> <origins.json>");
        }
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath());
        Files.write(Paths.get(args[4]), origins.toString().getBytes(StandardCharsets.UTF_8));
        cacheDir = Files.createTempDirectory("apiconfig-cache");
        App.setFilesDir(cacheDir.toFile());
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
        ClassLoader loader = ApiConfigConfigLoadHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        Path harnessHome = codeSource(ApiConfigConfigLoadHarness.class.getName(), loader);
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
        com.github.tvbox.osc.bean.ProxyRule.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        com.github.tvbox.osc.security.ExecutionGuard.reset();
        com.github.tvbox.osc.util.live.TxtSubscribe.reset();
        ApiConfig.instance = null;
    }

    private static void prefillHawk(JsonObject testCase) throws Exception {
        JsonObject store = JsonParser.parseString(text(testCase, "hawk")).getAsJsonObject();
        for (Map.Entry<String, JsonElement> entry : store.entrySet()) {
            JsonElement value = entry.getValue();
            Object stored;
            if (value.isJsonNull()) {
                stored = null;
            } else if (value.isJsonPrimitive() && value.getAsJsonPrimitive().isNumber()) {
                stored = Integer.valueOf(value.getAsInt());
            } else if (value.isJsonPrimitive() && value.getAsJsonPrimitive().isBoolean()) {
                stored = Boolean.valueOf(value.getAsBoolean());
            } else if (value.isJsonPrimitive()) {
                stored = value.getAsString();
            } else if (value.isJsonArray()) {
                ArrayList list = new ArrayList();
                for (JsonElement item : value.getAsJsonArray()) {
                    list.add(item.isJsonNull() ? null : item.getAsString());
                }
                stored = list;
            } else {
                stored = value;
            }
            Hawk.store.put(entry.getKey(), stored);
        }
        Hawk.calls.clear();
    }

    private static File cacheFile(String url) {
        return new File(cacheDir.toFile(), MD5.encode(url));
    }

    private static void writeCache(String url, String body) throws Exception {
        File file = cacheFile(url);
        FileOutputStream stream = new FileOutputStream(file);
        try {
            stream.write(body.getBytes(StandardCharsets.UTF_8));
        } finally {
            stream.close();
        }
    }

    private static void clearCache() {
        File[] files = cacheDir.toFile().listFiles();
        if (files != null) {
            for (File file : files) file.delete();
        }
    }

    private static ApiConfig.ConfigFetchCallback capturedCallback(RecordingExecutor executor)
            throws Exception {
        if (executor.captured == null) {
            return null;
        }
        Field field = executor.captured.getClass().getDeclaredField("val$callback");
        field.setAccessible(true);
        return (ApiConfig.ConfigFetchCallback) field.get(executor.captured);
    }

    private static void setField(Object target, String name, Object value) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true);
        field.set(target, value);
    }

    private static SourceBean bean(String key, String api) {
        SourceBean bean = new SourceBean();
        bean.setKey(key);
        bean.setApi(api);
        bean.setExt("ext");
        bean.setJar("jar");
        return bean;
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        resetState();
        clearCache();
        prefillHawk(testCase);
        ApiConfig config = new ApiConfig();
        RecordingExecutor executor = new RecordingExecutor();
        setField(config, "configLoadExecutor", executor);
        LOG.reset();
        Hawk.calls.clear();
        DefaultConfig.reset();
        MD5.reset();
        LocalConfigSources.reset();
        FileUtils.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        Recorder recorder = new Recorder();
        String entry = text(testCase, "entry");
        Object result = null;
        if ("loadConfigEmpty".equals(entry)) {
            config.loadConfig(true, recorder, new Activity());
        } else if ("loadConfigCached".equals(entry)) {
            writeCache(CONFIG_URL, CONFIG_BODY);
            MD5.reset();
            config.loadConfig(true, recorder, new Activity());
        } else if ("loadConfigFetch".equals(entry)) {
            config.loadConfig(true, recorder, new Activity());
        } else if ("loadConfigCallbackSuccess".equals(entry)) {
            config.loadConfig(true, recorder, new Activity());
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.success(CONFIG_BODY);
        } else if ("loadConfigCallbackSwitched".equals(entry)) {
            config.loadConfig(true, recorder, new Activity());
            Hawk.store.put("api_url", "http://other.test/api.json");
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.success(CONFIG_BODY);
        } else if ("loadConfigCallbackSwitchApi".equals(entry)) {
            config.loadConfig(true, recorder, new Activity());
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.success("line,http://other.test/api.json\n");
        } else if ("loadConfigCallbackError".equals(entry)) {
            config.loadConfig(true, recorder, new Activity());
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.error("timeout");
        } else if ("loadConfigCallbackErrorCached".equals(entry)) {
            writeCache(CONFIG_URL, CONFIG_BODY);
            MD5.reset();
            config.loadConfig(false, recorder, new Activity());
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.error("timeout");
        } else if ("loadLiveConfigEmpty".equals(entry)) {
            config.loadLiveConfig(true, recorder);
        } else if ("loadLiveConfigFetch".equals(entry)) {
            config.loadLiveConfig(true, recorder);
        } else if ("loadLiveConfigCached".equals(entry)) {
            writeCache(LIVE_URL, LIVE_BODY);
            MD5.reset();
            config.loadLiveConfig(true, recorder);
        } else if ("loadLiveConfigCallbackSuccess".equals(entry)) {
            config.loadLiveConfig(true, recorder);
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.success(LIVE_BODY);
        } else if ("loadLiveConfigCallbackSuccessBad".equals(entry)) {
            config.loadLiveConfig(true, recorder);
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.success(LIVE_BODY_EMPTY);
        } else if ("loadLiveConfigCallbackError".equals(entry)) {
            config.loadLiveConfig(true, recorder);
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.error("timeout");
        } else if ("loadLiveConfigCallbackErrorCached".equals(entry)) {
            writeCache(LIVE_URL, LIVE_BODY);
            MD5.reset();
            config.loadLiveConfig(false, recorder);
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.error("timeout");
        } else if ("loadLiveConfigCallbackErrorManaged".equals(entry)) {
            writeCache(LIVE_URL, LIVE_BODY);
            LocalConfigSources.managed.add(LIVE_URL);
            MD5.reset();
            config.loadLiveConfig(false, recorder);
            ApiConfig.ConfigFetchCallback callback = capturedCallback(executor);
            callback.error("timeout");
        } else if ("getCSPNode".equals(entry)) {
            NodeFactory factory = new NodeFactory();
            config.nodeSpiderFactory = factory;
            result = String.valueOf(config.getCSP(bean("k", text(testCase, "text"))) != null);
            observation.add("nodeCalls", strings(factory.calls));
        } else if ("getCSPJs".equals(entry) || "getCSPJsQuery".equals(entry)
                || "getCSPJar".equals(entry)) {
            result = String.valueOf(config.getCSP(bean("k", text(testCase, "text"))) != null);
        } else if ("getJsCSP".equals(entry)) {
            result = String.valueOf(config.getJsCSP(text(testCase, "text")) != null);
        } else if ("getLiveCSPJs".equals(entry)) {
            result = String.valueOf(config.getLiveCSP(text(testCase, "text")) != null);
        } else if ("getParseBeanList".equals(entry)) {
            ParseBean parse = new ParseBean();
            parse.setName("p");
            config.parseBeanList.add(parse);
            result = String.valueOf(config.getParseBeanList().size());
        } else if ("setNodeSpiderFactory".equals(entry)) {
            NodeFactory factory = new NodeFactory();
            config.setNodeSpiderFactory(factory);
            result = String.valueOf(config.nodeSpiderFactory == factory);
        }
        if (result != null) {
            observation.addProperty("result", String.valueOf(result));
        }
        observation.add("callbackCalls", strings(recorder.calls));
        observation.add("executorCalls", strings(executor.calls));
        observation.add("logs", strings(LOG.calls));
        observation.add("hawkCalls", strings(Hawk.calls));
        observation.add("md5Calls", strings(MD5.calls));
        observation.add("localCalls", strings(LocalConfigSources.calls));
        observation.add("fileCalls", strings(FileUtils.calls));
        observation.add("jarLoaderCalls",
                strings(com.github.catvod.crawler.JarLoader.calls));
        observation.add("jsLoaderCalls",
                strings(com.github.catvod.crawler.JsLoader.calls));
        observation.add("pyLoaderCalls",
                strings(com.github.catvod.crawler.pyLoader.calls));
        observation.add("defaultConfigCalls", strings(DefaultConfig.calls));
        observation.add("state", dumpState(config));
    }

    private static JsonObject dumpState(ApiConfig config) {
        JsonObject state = new JsonObject();
        state.addProperty("loadedLiveConfigUrl", config.loadedLiveConfigUrl);
        state.addProperty("currentPyKey", config.currentPyKey);
        state.addProperty("currentLivePyKey", config.currentLivePyKey);
        state.addProperty("currentLiveSpider", config.currentLiveSpider);
        state.addProperty("liveSpider", config.liveSpider);
        state.addProperty("liveChannelGroupCount", config.liveChannelGroupList.size());
        JsonArray groups = new JsonArray();
        for (Object item : config.liveSettingGroupList) {
            LiveSettingGroup group = (LiveSettingGroup) item;
            JsonArray row = new JsonArray();
            row.add(group.name == null ? null : group.name);
            JsonArray names = new JsonArray();
            if (group.items != null) {
                for (Object cell : group.items) {
                    names.add(((LiveSettingItem) cell).name);
                }
            }
            row.add(names);
            groups.add(row);
        }
        state.add("liveSettingGroups", groups);
        JsonArray siteKeys = new JsonArray();
        for (Object key : config.liveSiteMap.keySet()) {
            siteKeys.add((String) key);
        }
        state.add("liveSiteKeys", siteKeys);
        JsonArray sourceKeys = new JsonArray();
        for (Object key : config.sourceBeanList.keySet()) {
            sourceKeys.add((String) key);
        }
        state.add("sourceKeys", sourceKeys);
        state.addProperty("parseBeanCount", config.parseBeanList.size());
        JsonObject store = new JsonObject();
        for (Object keyObj : Hawk.store.keySet()) {
            String key = (String) keyObj;
            Object value = Hawk.store.get(key);
            store.addProperty(key, value == null ? null : String.valueOf(value));
        }
        state.add("hawkStore", store);
        return state;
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
