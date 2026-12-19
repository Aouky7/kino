// B6a harness: replay the host ApiConfig node-config and proxy-dispatch seam against one
// host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line and that origin is
// proven before a case runs.  Everything the six methods touch at run time is either a
// deterministic double compiled into the harness directory (Hawk, LOG, MD5, FileUtils,
// LocalConfigSources, TextUtils, Base64, DefaultConfig, OkGoHelper, ProxyRule, Proxy,
// ParseBean, IJKCode, SourceBean, LiveChannelItem/Group, TxtSubscribe, JarLoader,
// JsLoader, pyLoader, ExecutionGuard, Handler/Looper, Activity, the coil3/okio synthetic
// error helpers the Kotlin `error()`/`require()` calls compile to, and the config helpers
// the constructor calls) or Gson from the pinned own host APK library JAR.
//
// The reference class still routes `clearNodeSites()` through the shipped synthetic
// predicate, so the harness supplies that predicate as a double that delegates to the same
// `ApiConfig.isNodeJsSource` both sides call.  Fixtures are frozen inside this file and the
// Python gate additionally requires every observation to be byte-identical between the two
// builds.  No Android device, network, player or plugin is executed.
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
import com.github.tvbox.osc.util.Proxy;
import com.github.tvbox.osc.util.VideoParseRuler;
import com.github.tvbox.osc.util.WebSniffRules;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import java.io.File;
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

public final class ApiConfigProxyHarness {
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

    private static final String NODE_SITE =
            "{\"key\":\"n1\",\"type\":3,\"api\":\"/spider/node.js\",\"name\":\"N1\"}";
    private static final String NODE_CONFIG =
            "{\"sites\":[{\"key\":\"n1\",\"type\":3,\"api\":\"/spider/node.js\","
                    + "\"name\":\"N1\"}],\"parses\":[{\"name\":\"p1\",\"url\":\"u1\","
                    + "\"type\":0}],\"flags\":[\"youku\"],\"logo\":\"l.png\"}";

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        cases.add(set(c("clear-node-sites", "clearNodeSites"), "json",
                "[{\"key\":\"n1\",\"api\":\"/spider/a.js\"},"
                        + "{\"key\":\"j1\",\"api\":\"http://a.test/a.jar\"}]"));
        cases.add(set(set(c("clear-node-sites-plain", "clearNodeSites"), "json",
                "[{\"key\":\"j1\",\"api\":\"http://a.test/a.jar\"}]"), "flag", true));
        cases.add(set(c("append-node-sites-null", "appendNodeSites"), "json", "null"));
        cases.add(set(c("append-node-sites-object", "appendNodeSites"), "json", "{\"key\":\"x\"}"));
        cases.add(set(c("append-node-sites", "appendNodeSites"), "json",
                "[{\"key\":\" a \",\"type\":3,\"api\":\" http://a.test/a.jar \"},"
                        + "{\"key\":\"nokey\"},"
                        + "{\"key\":\"notype\",\"api\":\"x\"},"
                        + "{\"key\":\"noapi\",\"type\":1},"
                        + "{\"key\":\"badtype\",\"type\":{},\"api\":\"x\"},"
                        + "{\"key\":\"badapi\",\"type\":1,\"api\":{}},"
                        + "\"primitive\",{\"key\":\"\",\"type\":1,\"api\":\"x\"}]"));
        cases.add(set(c("append-node-sites-hide", "appendNodeSites"), "json",
                "[{\"key\":\"hidden\",\"type\":3,\"api\":\"x\",\"hide\":1},"
                        + "{\"key\":\"pushed\",\"type\":3,\"api\":\"x\",\"hide\":1,"
                        + "\"push\":1}]"));
        cases.add(set(c("apply-node-config-empty", "applyNodeConfig"), "text", ""));
        cases.add(set(c("apply-node-config-blank", "applyNodeConfig"), "text", "   "));
        cases.add(set(c("apply-node-config-null", "applyNodeConfig"), "text", null));
        cases.add(set(c("apply-node-config-no-sites", "applyNodeConfig"), "text",
                "{\"sites\":[{\"key\":\"x\"}]}"));
        cases.add(set(c("apply-node-config", "applyNodeConfig"), "text", NODE_CONFIG));
        cases.add(set(set(c("apply-node-config-home", "applyNodeConfig"), "text", NODE_CONFIG),
                "hawk", "{\"home_api\":\"nodejs_n1\"}"));
        cases.add(set(set(c("apply-node-config-video", "applyNodeConfig"), "text",
                "{\"video\":{\"sites\":[{\"key\":\"n1\",\"type\":3,"
                        + "\"api\":\"/spider/node.js\"}]}}"), "hawk",
                "{\"home_api\":\"n1\"}"));
        cases.add(set(c("proxy-direct-empty", "proxyDirect"), "text", ""));
        cases.add(set(c("proxy-direct-scheme", "proxyDirect"), "text", "ftp://a.test/a.m3u8"));
        cases.add(set(c("proxy-direct-not-video", "proxyDirect"), "text", "http://a.test/a.m3u8"));
        cases.add(set(set(c("proxy-direct-ok", "proxyDirect"), "text", "http://a.test/a.m3u8"),
                "flag", true));
        cases.add(set(c("proxy-direct-not-m3u8", "proxyDirect"), "text", "http://a.test/a.mp4"));
        cases.add(set(c("proxy-by-site-key-empty", "proxyBySiteKey"), "text", ""));
        cases.add(set(set(c("proxy-by-site-key-bean", "proxyBySiteKey"), "text", "s1"), "url",
                "/spider/a.js"));
        cases.add(set(set(c("proxy-by-site-key-live", "proxyBySiteKey"), "text", "a"), "json",
                "[{\"key\":\"a\",\"api\":\"/spider/a.js\"}]"));
        cases.add(set(set(c("proxy-by-site-key-missing", "proxyBySiteKey"), "text", "zzz"), "json",
                "[{\"key\":\"a\",\"api\":\"/spider/a.js\"}]"));
        cases.add(set(set(c("proxy-by-site-key-not-spider", "proxyBySiteKey"), "text", "a"),
                "json", "[{\"key\":\"a\",\"api\":\"http://a.test/a.jar\"}]"));
        cases.add(c("proxy-local-js", "proxyLocalJs"));
        cases.add(c("proxy-local-jar", "proxyLocalJar"));
        cases.add(c("proxy-local-live-js", "proxyLocalLiveJs"));
        cases.add(c("proxy-local-live-jar", "proxyLocalLiveJar"));
        cases.add(c("proxy-local-site-key-spider", "proxyLocalSiteKeySpider"));
        cases.add(c("proxy-local-site-key-invoke", "proxyLocalSiteKeyInvoke"));
        cases.add(c("proxy-local-site-key-direct", "proxyLocalSiteKeyDirect"));
        cases.add(c("proxy-local-site-key-none", "proxyLocalSiteKeyNone"));
        return cases;
    }

    private static JsonObject c(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        row.addProperty("hawk", "{}");
        row.addProperty("json", "");
        row.addProperty("text", "");
        row.addProperty("url", "http://a.test/a.m3u8");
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
                    "usage: ApiConfigProxyHarness <fixtures.json> <observations.json>"
                            + " <source.jar> <library.jar> <origins.json>");
        }
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath());
        Files.write(Paths.get(args[4]), origins.toString().getBytes(StandardCharsets.UTF_8));
        App.setFilesDir(Files.createTempDirectory("apiconfig-proxy").toFile());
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
        ClassLoader loader = ApiConfigProxyHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        Path harnessHome = codeSource(ApiConfigProxyHarness.class.getName(), loader);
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

    private static void setField(Object target, String name, Object value) throws Exception {
        Field field = target.getClass().getDeclaredField(name);
        field.setAccessible(true);
        field.set(target, value);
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

    private static SourceBean bean(String key, String api, int type) {
        SourceBean bean = new SourceBean();
        bean.setKey(key);
        bean.setApi(api);
        bean.setType(type);
        bean.setExt("ext");
        bean.setJar("jar");
        return bean;
    }

    private static Object[] result(Object[] value) {
        if (value == null) return null;
        return new Object[] {"hit:" + String.valueOf(value[0])};
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        resetState();
        prefillHawk(testCase);
        ApiConfig config = new ApiConfig();
        LOG.reset();
        Hawk.calls.clear();
        DefaultConfig.reset();
        Proxy.reset();
        com.github.catvod.crawler.Spider.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        com.github.tvbox.osc.api.$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93
                .reset();
        String entry = text(testCase, "entry");
        Object result = null;
        if ("clearNodeSites".equals(entry)) {
            for (JsonElement element
                    : JsonParser.parseString(text(testCase, "json")).getAsJsonArray()) {
                JsonObject row = element.getAsJsonObject();
                SourceBean bean = bean(row.get("key").getAsString(),
                        row.get("api").getAsString(), 0);
                config.sourceBeanList.put(bean.getKey(), bean);
            }
            if (testCase.get("flag").getAsBoolean()) {
                config.mHomeSource = bean("j1", "http://a.test/a.jar", 0);
            } else {
                config.mHomeSource = bean("n1", "/spider/a.js", 0);
            }
            config.clearNodeSites();
            observation.addProperty("sourceKeys", String.valueOf(config.sourceBeanList.keySet()));
            observation.addProperty("homeSource",
                    config.mHomeSource == null ? "null" : config.mHomeSource.getKey());
            observation.addProperty("cacheCalls", SourceViewModel.clearRuntimeCacheCalls);
        } else if ("appendNodeSites".equals(entry)) {
            LinkedHashMap map = new LinkedHashMap();
            JsonElement sites = JsonParser.parseString(text(testCase, "json"));
            ApiConfig.appendNodeSites(map, sites.isJsonNull() ? null : sites);
            observation.addProperty("sites", String.valueOf(map.keySet()));
        } else if ("applyNodeConfig".equals(entry)) {
            JsonElement cell = testCase.get("text");
            String text = cell == null || cell.isJsonNull() ? null : cell.getAsString();
            result = Integer.valueOf(config.applyNodeConfig(text));
        } else if ("proxyDirect".equals(entry)) {
            LinkedHashMap map = new LinkedHashMap();
            map.put("url", text(testCase, "text"));
            if (testCase.get("flag").getAsBoolean()) {
                DefaultConfig.videoFormats.add(text(testCase, "text"));
                Proxy.result = new Object[] {"direct"};
            }
            observation.add("result", json(result(config.proxyDirect(map))));
            observation.add("map", dumpMap(map));
        } else if ("proxyBySiteKey".equals(entry)) {
            LinkedHashMap map = new LinkedHashMap();
            map.put("url", text(testCase, "url"));
            String siteJson = text(testCase, "json");
            if (!siteJson.isEmpty()) {
                for (JsonElement element : JsonParser.parseString(siteJson).getAsJsonArray()) {
                    JsonObject row = element.getAsJsonObject();
                    JsonObject site = new JsonObject();
                    site.addProperty("api", row.get("api").getAsString());
                    config.liveSiteMap.put(row.get("key").getAsString(), site);
                }
            }
            SourceBean bean = "s1".equals(text(testCase, "text"))
                    ? bean("s1", text(testCase, "url"), 0) : null;
            com.github.catvod.crawler.JsLoader.proxyResult = new Object[] {"js"};
            com.github.catvod.crawler.pyLoader.proxyResult = new Object[] {"py"};
            observation.add("result",
                    json(result(config.proxyBySiteKey(bean, text(testCase, "text"), map))));
        } else if ("proxyLocalJs".equals(entry) || "proxyLocalJar".equals(entry)) {
            LinkedHashMap map = new LinkedHashMap();
            map.put("url", text(testCase, "url"));
            if ("proxyLocalJs".equals(entry)) {
                map.put("do", "js");
            }
            SourceBean source = bean("s1", "http://a.test/a.jar", 0);
            config.sourceBeanList.put("s1", source);
            config.currentPlaySourceKey = "s1";
            com.github.catvod.crawler.JsLoader.proxyResult = new Object[] {"js"};
            com.github.catvod.crawler.pyLoader.proxyResult = new Object[] {"py"};
            com.github.catvod.crawler.JarLoader.proxyResult = new Object[] {"jar"};
            observation.add("result", json(result(config.proxyLocal(map))));
        } else if ("proxyLocalLiveJs".equals(entry) || "proxyLocalLiveJar".equals(entry)) {
            LinkedHashMap map = new LinkedHashMap();
            map.put("url", text(testCase, "url"));
            Hawk.store.put("player_is_live", Boolean.TRUE);
            config.currentLiveSpider = "proxyLocalLiveJs".equals(entry)
                    ? "/spider/a.js" : "/spider/a.jar";
            config.currentLivePyKey = "livekey";
            SourceBean source = bean("s1", "http://a.test/a.jar", 0);
            config.sourceBeanList.put("s1", source);
            config.currentPlaySourceKey = "s1";
            com.github.catvod.crawler.JsLoader.proxyResult = new Object[] {"js"};
            com.github.catvod.crawler.pyLoader.proxyResult = new Object[] {"py"};
            com.github.catvod.crawler.JarLoader.proxyResult = new Object[] {"jar"};
            observation.add("result", json(result(config.proxyLocal(map))));
        } else if ("proxyLocalSiteKeySpider".equals(entry)
                || "proxyLocalSiteKeyInvoke".equals(entry)
                || "proxyLocalSiteKeyDirect".equals(entry)
                || "proxyLocalSiteKeyNone".equals(entry)) {
            LinkedHashMap map = new LinkedHashMap();
            map.put("url", text(testCase, "url"));
            map.put("siteKey", "s1");
            SourceBean source = bean("s1", "http://a.test/a.jar", 3);
            config.sourceBeanList.put("s1", source);
            config.currentPlaySourceKey = "s1";
            com.github.catvod.crawler.JarLoader.spider = new com.github.catvod.crawler.Spider();
            if ("proxyLocalSiteKeySpider".equals(entry)) {
                com.github.catvod.crawler.Spider.proxyResult = new Object[] {"spider"};
                DefaultConfig.videoFormats.add(text(testCase, "url"));
            } else if ("proxyLocalSiteKeyInvoke".equals(entry)) {
                com.github.catvod.crawler.JarLoader.proxyResult = new Object[] {"jar"};
            } else if ("proxyLocalSiteKeyDirect".equals(entry)) {
                DefaultConfig.videoFormats.add(text(testCase, "url"));
                Proxy.result = new Object[] {"direct"};
            }
            observation.add("result", json(result(config.proxyLocal(map))));
        }
        if (result != null) {
            observation.addProperty("result", String.valueOf(result));
        }
        observation.add("spiderCalls", strings(com.github.catvod.crawler.Spider.calls));
        observation.add("jarLoaderCalls", strings(com.github.catvod.crawler.JarLoader.calls));
        observation.add("jsLoaderCalls", strings(com.github.catvod.crawler.JsLoader.calls));
        observation.add("pyLoaderCalls", strings(com.github.catvod.crawler.pyLoader.calls));
        observation.add("proxyCalls", strings(Proxy.calls));
        observation.add("defaultConfigCalls", strings(DefaultConfig.calls));
        observation.add("logs", strings(LOG.calls));
        observation.add("hawkCalls", strings(Hawk.calls));
        observation.add("state", dumpState(config));
    }

    private static JsonArray json(Object[] value) {
        JsonArray out = new JsonArray();
        if (value == null) {
            out.add("null");
            return out;
        }
        for (Object item : value) out.add(String.valueOf(item));
        return out;
    }

    private static JsonObject dumpMap(Map map) {
        JsonObject out = new JsonObject();
        for (Object key : map.keySet()) {
            out.addProperty(String.valueOf(key), String.valueOf(map.get(key)));
        }
        return out;
    }

    private static JsonObject dumpState(ApiConfig config) {
        JsonObject state = new JsonObject();
        state.addProperty("currentLiveSpider", config.currentLiveSpider);
        state.addProperty("currentLivePyKey", config.currentLivePyKey);
        state.addProperty("currentPyKey", config.currentPyKey);
        state.addProperty("sourceKeys", String.valueOf(config.sourceBeanList.keySet()));
        state.addProperty("homeSource",
                config.mHomeSource == null ? "null" : config.mHomeSource.getKey());
        state.addProperty("liveChannelGroupCount", config.liveChannelGroupList.size());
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
}