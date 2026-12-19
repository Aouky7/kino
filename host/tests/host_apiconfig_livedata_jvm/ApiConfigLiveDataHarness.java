// B6b harness: replay the host ApiConfig live-api and live-list materialisation against one
// host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line and that origin is
// proven before a case runs.  Everything the two methods touch at run time is either a
// deterministic double compiled into the harness directory (Hawk, LOG, MD5, Uri, Base64,
// TextUtils, DefaultConfig, SourceBean, LiveChannelGroup/Item, JarLoader, JsLoader,
// pyLoader, Handler/Looper, App, the coil3/okio synthetic error helpers and the config
// helpers the constructor calls) or Gson from the pinned own host APK library JAR.
//
// Fixtures are frozen inside this file and the Python gate additionally requires every
// observation to be byte-identical between the two builds.  The `.py` spider branch of
// `loadLiveApi` is not driven: `IPyLoader` lives in the python provider, not the host DEX,
// so dex2jar turns its calls into `invokevirtual` and the reference side fails with an
// interface mismatch.  No Android device, network, player or plugin is executed.
import android.app.Activity;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.LiveChannelGroup;
import com.github.tvbox.osc.bean.LiveChannelItem;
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
import com.github.tvbox.osc.util.Proxy;
import com.github.tvbox.osc.util.VideoParseRuler;
import com.github.tvbox.osc.util.WebSniffRules;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public final class ApiConfigLiveDataHarness {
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
            "android.net.Uri",
            "android.os.Handler",
            "android.os.Looper",
            "android.text.TextUtils",
            "android.util.Base64",
            "coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637",
            "com.github.catvod.crawler.JarLoader",
            "com.github.catvod.crawler.JsLoader",
            "com.github.catvod.crawler.Spider",
            "com.github.catvod.crawler.pyLoader",
            "com.github.catvod.crawler.python.IPyLoader",
            "com.github.catvod.net.OkHttp",
            "com.github.tvbox.osc.api.$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93",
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
            "com.github.tvbox.osc.util.Proxy",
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
            "okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf",
            "org.json.JSONObject",
    };

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        cases.add(c("live-api-proxy-http", "loadLiveApi",
                "{\"api\":\"proxy://x?ext=http://a.test/live.txt\"}"));
        cases.add(c("live-api-proxy-plain", "loadLiveApi",
                "{\"api\":\"proxy://x?ext=plain-value\"}"));
        cases.add(c("live-api-proxy-no-ext", "loadLiveApi", "{\"api\":\"proxy://x?do=live\"}"));
        cases.add(c("live-api-type-default", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\"}"));
        cases.add(c("live-api-url-loopback", "loadLiveApi",
                "{\"api\":\"http://127.0.0.1:9978/live.txt\"}"));
        cases.add(c("live-api-url-field", "loadLiveApi",
                "{\"api\":\"a.jar\",\"url\":\"http://a.test/live.txt\"}"));
        cases.add(c("live-api-type-invalid", "loadLiveApi",
                "{\"api\":\"a.jar\",\"type\":\"1\"}"));
        cases.add(c("live-api-type-3-js", "loadLiveApi",
                "{\"api\":\"http://a.test/a.js\",\"type\":\"3\",\"ext\":{\"k\":1},"
                        + "\"jar\":\"http://a.test/j.jar\"}"));
        cases.add(c("live-api-type-3-js-plain-ext", "loadLiveApi",
                "{\"api\":\"http://a.test/a.js\",\"type\":\"3\",\"ext\":\"plain\","
                        + "\"jar\":\"http://a.test/j.jar\"}"));
        cases.add(c("live-api-type-3-jar", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"type\":\"3\","
                        + "\"jar\":\"http://a.test/j.jar\"}"));
        cases.add(set(c("live-api-type-3-livespider", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"type\":\"3\"}"), "liveSpider",
                "http://a.test/live.jar"));
        cases.add(set(c("live-api-settings", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"epg\":\"e.xml\",\"playerType\":\"1\","
                        + "\"timeout\":20,\"header\":{\"a\":\"b\",\"c\":\"d\"}}"), "flag", true));
        cases.add(c("live-api-ua", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"ua\":\"ua1\"}"));
        cases.add(c("live-api-no-header", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"epg\":\"e.xml\"}"));
        cases.add(c("live-api-timeout-low", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"timeout\":1}"));
        cases.add(c("live-api-timeout-high", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"timeout\":300}"));
        cases.add(c("live-api-header-throw", "loadLiveApi",
                "{\"api\":\"http://a.test/a.jar\",\"header\":\"not-an-object\"}"));
        cases.add(c("lives-simple", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\"c1\",\"urls\":[\"http://a/1\"]}]}]"));
        cases.add(c("lives-password", "loadLives",
                "[{\"group\":\"g1_pw\",\"channels\":[]}]"));
        cases.add(c("lives-urls-dollar", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\"c1\","
                        + "\"urls\":[\"http://a/1$src-one\",\"http://a/2\"]}]}]"));
        cases.add(c("lives-catchup-string", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\"c1\","
                        + "\"urls\":[\"http://a/1\"],\"catchup\":\"append\","
                        + "\"catchup-source\":\"?playseek\",\"catchup-replace\":\"a=b\"}]}]"));
        cases.add(c("lives-catchup-object", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\"c1\","
                        + "\"urls\":[\"http://a/1\"],\"catchup\":{\"type\":\"default\","
                        + "\"source\":\"s\"}}]}]"));
        cases.add(c("lives-header", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\"c1\","
                        + "\"urls\":[\"http://a/1\"],\"header\":{\"h1\":\"v1\"}}]}]"));
        cases.add(c("lives-fields", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\" c1 \",\"logo\":\"l\","
                        + "\"epg\":\"e\",\"ua\":\"u\",\"click\":\"ck\",\"format\":\"f\","
                        + "\"origin\":\"o\",\"referer\":\"r\",\"tvg-id\":\"i\","
                        + "\"tvg-name\":\"n\",\"parse\":3,\"urls\":[\"http://a/1\"]}]}]"));
        cases.add(c("lives-parse-throw", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\"c1\",\"parse\":\"nan\","
                        + "\"urls\":[\"http://a/1\"]}]}]"));
        cases.add(c("lives-merge-dup", "loadLives",
                "[{\"group\":\"g1\",\"channels\":["
                        + "{\"name\":\"c1\",\"urls\":[\"http://a/1\"]},"
                        + "{\"name\":\"c1\",\"urls\":[\"http://a/2\"]},"
                        + "{\"name\":\"c2\",\"urls\":[\"http://a/3\"]}]}]"));
        cases.add(c("lives-empty", "loadLives", "[]"));
        cases.add(c("lives-multi-group", "loadLives",
                "[{\"group\":\"g1\",\"channels\":[{\"name\":\"c1\",\"urls\":[\"http://a/1\"]}]},"
                        + "{\"group\":\"g2\",\"channels\":[{\"name\":\"c2\","
                        + "\"urls\":[\"http://a/2\"]}]}]"));
        return cases;
    }

    private static JsonObject c(String name, String entry, String json) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        row.addProperty("hawk", "{}");
        row.addProperty("json", json);
        row.addProperty("liveSpider", "");
        row.addProperty("flag", false);
        return row;
    }

    private static JsonObject set(JsonObject row, String key, Object value) {
        if (value == null) {
            row.add(key, com.google.gson.JsonNull.INSTANCE);
        } else if (value instanceof Boolean) {
            row.addProperty(key, (Boolean) value);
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
                    "usage: ApiConfigLiveDataHarness <fixtures.json> <observations.json>"
                            + " <source.jar> <library.jar> <origins.json>");
        }
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath());
        Files.write(Paths.get(args[4]), origins.toString().getBytes(StandardCharsets.UTF_8));
        App.setFilesDir(Files.createTempDirectory("apiconfig-livedata").toFile());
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
        ClassLoader loader = ApiConfigLiveDataHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        Path harnessHome = codeSource(ApiConfigLiveDataHarness.class.getName(), loader);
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
        Proxy.reset();
        android.net.Uri.reset();
        com.github.catvod.crawler.Spider.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.reset();
        okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.reset();
        com.github.tvbox.osc.api.$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93
                .reset();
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
            } else {
                stored = value;
            }
            Hawk.store.put(entry.getKey(), stored);
        }
        Hawk.calls.clear();
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        resetState();
        prefillHawk(testCase);
        ApiConfig config = new ApiConfig();
        LOG.reset();
        Hawk.calls.clear();
        DefaultConfig.reset();
        android.net.Uri.reset();
        com.github.catvod.crawler.Spider.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        if (testCase.get("flag").getAsBoolean()) {
            DefaultConfig.replacements.put("proxy://x?ext=http://a.test/live.txt",
                    "proxy://y?ext=http://a.test/live.txt");
        }
        config.liveSpider = text(testCase, "liveSpider");
        String entry = text(testCase, "entry");
        String json = text(testCase, "json");
        if ("loadLiveApi".equals(entry)) {
            config.loadLiveApi(JsonParser.parseString(json).getAsJsonObject());
        } else if ("loadLives".equals(entry)) {
            config.loadLives(JsonParser.parseString(json).getAsJsonArray());
        }
        observation.addProperty("currentLiveSpider", config.currentLiveSpider);
        observation.addProperty("currentLivePyKey", config.currentLivePyKey);
        observation.add("groups", groups(config.liveChannelGroupList));
        observation.add("logs", strings(LOG.calls));
        observation.add("hawkCalls", strings(Hawk.calls));
        observation.add("uriCalls", strings(android.net.Uri.calls));
        observation.add("defaultConfigCalls", strings(DefaultConfig.calls));
        observation.add("jarLoaderCalls", strings(com.github.catvod.crawler.JarLoader.calls));
        observation.add("jsLoaderCalls", strings(com.github.catvod.crawler.JsLoader.calls));
        observation.add("pyLoaderCalls", strings(com.github.catvod.crawler.pyLoader.calls));
        observation.add("state", dumpState(config));
    }

    private static JsonArray groups(List list) {
        JsonArray out = new JsonArray();
        for (Object element : list) {
            LiveChannelGroup group = (LiveChannelGroup) element;
            JsonObject row = new JsonObject();
            row.addProperty("name", group.getGroupName());
            row.addProperty("password", group.getGroupPassword());
            row.addProperty("index", group.getGroupIndex());
            JsonArray channels = new JsonArray();
            for (Object cell : group.getLiveChannels()) {
                LiveChannelItem item = (LiveChannelItem) cell;
                JsonObject channel = new JsonObject();
                channel.addProperty("name", item.getChannelName());
                channel.addProperty("logo", item.getChannelLogo());
                channel.addProperty("epg", item.getChannelEpg());
                channel.addProperty("ua", item.getChannelUa());
                channel.addProperty("click", item.getChannelClick());
                channel.addProperty("format", item.getChannelFormat());
                channel.addProperty("origin", item.getChannelOrigin());
                channel.addProperty("referer", item.getChannelReferer());
                channel.addProperty("tvgId", item.getChannelTvgId());
                channel.addProperty("tvgName", item.getChannelTvgName());
                channel.addProperty("parse",
                        item.getChannelParse() == null ? null
                                : String.valueOf(item.getChannelParse()));
                channel.addProperty("catchup",
                        item.getChannelCatchup() == null ? null
                                : item.getChannelCatchup().toString());
                channel.addProperty("header",
                        item.getChannelHeader() == null ? null
                                : new java.util.TreeMap(item.getChannelHeader()).toString());
                channel.addProperty("urls", String.valueOf(item.getChannelUrls()));
                channel.addProperty("names", String.valueOf(item.getChannelSourceNames()));
                channel.addProperty("channelIndex", item.getChannelIndex());
                channel.addProperty("channelNum", item.getChannelNum());
                channels.add(channel);
            }
            row.add("channels", channels);
            out.add(row);
        }
        return out;
    }

    private static JsonObject dumpState(ApiConfig config) {
        JsonObject state = new JsonObject();
        state.addProperty("liveSpider", config.liveSpider);
        JsonObject store = new JsonObject();
        for (Object keyObj : Hawk.store.keySet()) {
            String key = (String) keyObj;
            Object value = Hawk.store.get(key);
            if (value instanceof Map) {
                store.addProperty(key, new java.util.TreeMap((Map) value).toString());
            } else {
                store.addProperty(key, value == null ? null : String.valueOf(value));
            }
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
}