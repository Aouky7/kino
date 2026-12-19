// B5d harness: replay the host ApiConfig helper methods against one host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line and that origin is
// proven before a case runs.  Everything the thirty-one methods touch at run time is
// either a deterministic double compiled into the harness directory (Hawk, LOG, MD5,
// RegexUtils, Base64, TextUtils, DefaultConfig, OkGoHelper, ProxyRule, ParseBean, IJKCode,
// SourceBean, LiveChannelItem/Group, TxtSubscribe, JarLoader, JsLoader, pyLoader,
// ExecutionGuard, Handler/Looper and the config helpers the constructor calls) or Gson from
// the pinned own host APK library JAR.  `parseLiveText` and `parseLiveConfigContent` call
// the still-sealed `loadLives` / `loadLiveApi`; those execute identically on both sides
// from the side JAR and the fixtures only feed them an empty list or a document without
// "lives", which touches no player, plugin or network.  Fixtures are frozen inside this
// file, so the reference and the candidate DEX are judged by the same contract, and the
// Python gate additionally requires every observation to be byte-identical between the two
// builds.  No Android device, network, player or plugin is executed.
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.IJKCode;
import com.github.tvbox.osc.bean.LiveChannelGroup;
import com.github.tvbox.osc.bean.LiveChannelItem;
import com.github.tvbox.osc.bean.LiveSettingGroup;
import com.github.tvbox.osc.bean.LiveSettingItem;
import com.github.tvbox.osc.bean.ParseBean;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.AdBlocker;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.util.OkGoHelper;
import com.github.tvbox.osc.util.RegexUtils;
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

public final class ApiConfigHelpersHarness {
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
            "com.github.tvbox.osc.util.LOG",
            "com.github.tvbox.osc.util.DefaultConfig",
            "com.github.tvbox.osc.util.AdBlocker",
            "com.github.tvbox.osc.util.OkGoHelper",
            "com.github.tvbox.osc.util.VideoParseRuler",
            "com.github.tvbox.osc.util.WebSniffRules",
            "com.github.tvbox.osc.viewmodel.SourceViewModel",
            "com.github.tvbox.osc.util.MD5",
            "com.github.tvbox.osc.util.RegexUtils",
            "com.github.tvbox.osc.util.AES",
            "com.github.tvbox.osc.util.M3u8",
            "com.github.tvbox.osc.util.HistoryHelper",
            "com.github.tvbox.osc.bean.LiveSettingGroup",
            "com.github.tvbox.osc.bean.LiveSettingItem",
            "com.github.tvbox.osc.bean.LiveChannelGroup",
            "com.github.tvbox.osc.bean.LiveChannelItem",
            "com.github.tvbox.osc.bean.IJKCode",
            "com.github.tvbox.osc.bean.ParseBean",
            "com.github.tvbox.osc.bean.ProxyRule",
            "com.github.tvbox.osc.bean.SourceBean",
            "com.github.tvbox.osc.security.ExecutionGuard",
            "com.github.catvod.crawler.JarLoader",
            "com.github.catvod.crawler.JsLoader",
            "com.github.catvod.crawler.pyLoader",
            "com.github.catvod.crawler.python.IPyLoader",
            "com.github.catvod.crawler.Spider",
            "com.github.tvbox.osc.util.live.TxtSubscribe",
            "com.github.tvbox.osc.base.App",
            "com.github.tvbox.osc.player.MediaUriResolver",
            "com.github.tvbox.osc.server.ControlManager",
            "com.orhanobut.hawk.Hawk",
            "android.os.Handler",
            "android.os.Looper",
            "android.text.TextUtils",
            "android.util.Base64",
            "android.content.Context",
            "org.json.JSONObject",
    };

    private static final String LIVE_TEXT =
            "\ufeff#EXTM3U x-tvg-url=\"http://epg.test/a.xml\" tvg-url=\"http://epg.test/b.xml\"\n"
                    + "#EXTINF:-1 tvg-id=\"c1\" group-title=\"g1\",Channel One\n"
                    + "http://live.test/one.m3u8\n";
    private static final String EPG_URL_TVG =
            "#EXTM3U tvg-url=\"http://epg.test/b.xml\"\n#EXTINF:-1,c\nhttp://x/1.m3u8\n";
    private static final String EPG_URL_URLTVG =
            "#EXTM3U url-tvg=\"http://epg.test/c.xml\"\n#EXTINF:-1,c\nhttp://x/1.m3u8\n";
    private static final String EPG_PLAIN =
            "#EXTINF:-1,Channel\nhttp://live.test/one.m3u8\n";
    private static final String CONFIG_JSON =
            "{\"sites\":[{\"key\":\"a\",\"api\":\"https://a.test/api\"}],"
                    + "\"spider\":\"./spider.jar\",\"hosts\":[\"k=v\"]}";

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        cases.add(c("pyloader-first", "pyLoader"));
        cases.add(c("jsloader-first", "jsLoader"));
        cases.add(c("clear-loader-empty", "clearLoader"));
        cases.add(set(c("clear-loader-full", "clearLoader"), "flag", true));
        cases.add(set(c("clear-spider-cache", "clearSpiderCache"), "flag", true));
        cases.add(c("add-super-parse", "addSuperParse"));
        cases.add(c("set-default-parse", "setDefaultParse"));
        cases.add(set(c("load-proxy-rules-none", "loadProxyRules"), "json", "{\"sites\":[]}"));
        cases.add(set(c("load-proxy-rules-ok", "loadProxyRules"), "json",
                "{\"proxy\":[{\"name\":\"p\"}]}"));
        cases.add(set(c("load-proxy-rules-throw", "loadProxyRules"), "json",
                "{\"proxy\":[\"boom\"]}"));
        cases.add(set(c("get-danmaku-null", "getDanmaku"), "text", null));
        cases.add(set(c("get-danmaku-set", "getDanmaku"), "text", "danmu"));
        cases.add(set(c("json-ext", "jsonExt"), "text", "http://a.test/ext"));
        cases.add(set(c("json-ext-mix", "jsonExtMix"), "text", "http://a.test/mix"));
        cases.add(set(c("ijk-codec-found", "getIJKCodec"), "key", "soft"));
        cases.add(set(c("ijk-codec-first", "getIJKCodec"), "key", "missing"));
        cases.add(set(set(c("current-ijk-codec", "getCurrentIJKCode"), "key", "soft"), "hawk",
                "{\"ijk_codec\":\"soft\"}"));
        cases.add(set(c("img-jar-match", "getImgJar"), "text",
                "abcdefgh**aHR0cDovL2ltZy50ZXN0L2E="));
        cases.add(set(c("img-jar-nomatch", "getImgJar"), "text", "plain"));
        cases.add(c("getters", "getters"));
        cases.add(set(set(c("parse-live-text", "parseLiveText"), "text", LIVE_TEXT), "url",
                "http://cfg.test/live.txt"));
        cases.add(set(set(c("parse-live-text-null", "parseLiveText"), "text", null), "url",
                "http://cfg.test/live.txt"));
        cases.add(set(c("set-live-jar-js", "setLiveJar"), "text", "http://x.test/a.js"));
        cases.add(set(c("set-live-jar-jar", "setLiveJar"), "text", "http://x.test/a.jar"));
        cases.add(set(c("set-live-jar-empty", "setLiveJar"), "text", ""));
        cases.add(set(c("current-py-key-plain", "getCurrentPyKey"), "json",
                "[{\"key\":\"s1\",\"api\":\"http://x.test/a.jar\"}]"));
        cases.add(set(set(c("current-py-key-cached", "getCurrentPyKey"), "json",
                "[{\"key\":\"s1\",\"api\":\"http://x.test/a.jar\"}]"), "key", "s1"));
        cases.add(set(set(c("find-live-channel", "findLiveChannel"), "text", "one,two"), "key",
                "two"));
        cases.add(set(set(c("find-live-channel-missing", "findLiveChannel"), "text", "one,two"),
                "key", "three"));
        cases.add(set(c("find-live-channel-null", "findLiveChannel"), "text", "one,two"));
        cases.add(set(set(c("group-sites", "groupSites"), "json",
                "{\"cfg\":{\"sites\":[1,2]}}"), "key", "cfg"));
        cases.add(set(set(c("group-sites-missing", "groupSites"), "json", "{\"cfg\":1}"),
                "key", "cfg"));
        cases.add(set(set(c("group-sites-absent", "groupSites"), "json", "{}"), "key", "cfg"));
        cases.add(set(set(c("merge-live-channel-new", "mergeLiveChannel"), "json",
                "[{\"name\":\"one\",\"urls\":[\"u1\"],\"names\":[\"s1\"]}]"), "key", "two"));
        cases.add(set(c("merge-live-channel-dup", "mergeLiveChannel"), "json",
                "[{\"name\":\"one\",\"urls\":[\"u1\"],\"names\":[\"s1\"]}]"));
        cases.add(set(set(c("merge-live-channel-dup", "mergeLiveChannel"), "json",
                "[{\"name\":\"one\",\"urls\":[\"u1\"],\"names\":[\"s1\"]}]"), "key", "one"));
        cases.add(set(c("merge-live-channel-urls", "mergeLiveChannelUrls"), "json",
                "[{\"name\":\"t\",\"urls\":[\"u1\",\"u2\"],\"names\":null},"
                        + "{\"name\":\"s\",\"urls\":[\"u2\",\"u3\"],\"names\":[\"n2\",\"n3\"]}]"));
        cases.add(set(c("merge-live-channel-urls-null", "mergeLiveChannelUrls"), "json",
                "[{\"name\":\"t\",\"urls\":null,\"names\":null},"
                        + "{\"name\":\"s\",\"urls\":null,\"names\":null}]"));
        cases.add(set(c("epg-url-xtvg", "extractLiveTextEpg"), "text", LIVE_TEXT));
        cases.add(set(c("epg-url-tvg", "extractLiveTextEpg"), "text", EPG_URL_TVG));
        cases.add(set(c("epg-url-urltvg", "extractLiveTextEpg"), "text", EPG_URL_URLTVG));
        cases.add(set(c("epg-url-none", "extractLiveTextEpg"), "text", EPG_PLAIN));
        cases.add(set(c("epg-url-null", "extractLiveTextEpg"), "text", null));
        cases.add(set(c("py-site-keys", "getPySiteKeys"), "json",
                "[{\"key\":\"s1\",\"api\":\"http://x.test/a.py\"},"
                        + "{\"key\":\"s2\",\"api\":\"http://x.test/b.jar\"}]"));
        cases.add(set(c("parse-live-config-text-json", "parseLiveConfigContentText"), "json",
                CONFIG_JSON));
        cases.add(set(c("parse-live-config-text-plain", "parseLiveConfigContentText"), "json",
                LIVE_TEXT));
        cases.add(set(c("parse-live-config-text-broken", "parseLiveConfigContentText"), "json",
                "{broken"));
        cases.add(set(c("parse-live-config-file", "parseLiveConfigContentFile"), "json",
                CONFIG_JSON));
        return cases;
    }

    private static JsonObject c(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        row.addProperty("hawk", "{}");
        row.addProperty("json", "");
        row.addProperty("url", "");
        row.addProperty("key", "");
        row.addProperty("text", "");
        row.addProperty("flag", false);
        return row;
    }

    private static JsonObject set(JsonObject row, String key, Object value) {
        if (value == null) {
            row.add(key, com.google.gson.JsonNull.INSTANCE);
        } else if (value instanceof Boolean) {
            row.addProperty(key, (Boolean) value);
        } else if (value instanceof Number) {
            row.addProperty(key, (Number) value);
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
                    "usage: ApiConfigHelpersHarness <fixtures.json> <observations.json>"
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
        ClassLoader loader = ApiConfigHelpersHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        Path harnessHome = codeSource(ApiConfigHelpersHarness.class.getName(), loader);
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
        RegexUtils.reset();
        Base64_reset();
        com.github.tvbox.osc.bean.ProxyRule.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        com.github.tvbox.osc.security.ExecutionGuard.reset();
        com.github.tvbox.osc.util.live.TxtSubscribe.reset();
        ApiConfig.instance = null;
    }

    private static void Base64_reset() {
        try {
            Class<?> type = Class.forName("android.util.Base64");
            Field calls = type.getField("calls");
            ((List) calls.get(null)).clear();
        } catch (Exception ignored) {
        }
    }

    private static JsonArray base64Calls() {
        try {
            Class<?> type = Class.forName("android.util.Base64");
            Field calls = type.getField("calls");
            return strings((List<String>) calls.get(null));
        } catch (Exception ignored) {
            return new JsonArray();
        }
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

    private static void prefillLoaders(ApiConfig config) {
        config.jarLoader = new com.github.catvod.crawler.JarLoader();
        config.jsLoader = new com.github.catvod.crawler.JsLoader();
    }

    private static List<IJKCode> ijkCodes() {
        List<IJKCode> codes = new ArrayList<IJKCode>();
        for (String name : new String[] {"hard", "soft"}) {
            IJKCode code = new IJKCode();
            code.setName(name);
            codes.add(code);
        }
        return codes;
    }

    private static LiveChannelItem item(String name, String urls, String names) {
        LiveChannelItem item = new LiveChannelItem();
        item.setChannelName(name);
        if (urls != null) {
            item.setChannelUrls(split(urls));
        }
        if (names != null) {
            item.setChannelSourceNames(split(names));
        }
        return item;
    }

    private static String csv(JsonObject row, String key) {
        if (!row.has(key) || row.get(key).isJsonNull()) return null;
        JsonElement value = row.get(key);
        if (value.isJsonArray()) {
            StringBuilder builder = new StringBuilder();
            for (JsonElement cell : value.getAsJsonArray()) {
                if (builder.length() > 0) builder.append(',');
                builder.append(cell.getAsString());
            }
            return builder.toString();
        }
        return value.getAsString();
    }

    private static ArrayList split(String csv) {
        ArrayList out = new ArrayList();
        if (csv == null || csv.isEmpty()) return out;
        for (String part : csv.split(",")) out.add(part);
        return out;
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        resetState();
        prefillHawk(testCase);
        ApiConfig config = new ApiConfig();
        LOG.reset();
        Hawk.calls.clear();
        DefaultConfig.reset();
        Base64_reset();
        com.github.tvbox.osc.bean.ProxyRule.reset();
        com.github.catvod.crawler.JarLoader.reset(true);
        com.github.catvod.crawler.JsLoader.reset();
        com.github.catvod.crawler.pyLoader.reset();
        com.github.tvbox.osc.security.ExecutionGuard.reset();
        com.github.tvbox.osc.util.live.TxtSubscribe.reset();
        com.github.tvbox.osc.util.MD5.reset();
        RegexUtils.reset();
        OkGoHelper.reset();
        String entry = text(testCase, "entry");
        Object result = null;
        if ("pyLoader".equals(entry)) {
            Object first = config.pyLoader();
            Object second = config.pyLoader();
            observation.addProperty("same", first == second);
            observation.addProperty("constructed",
                    com.github.catvod.crawler.pyLoader.constructed);
        } else if ("jsLoader".equals(entry)) {
            Object first = config.jsLoader();
            Object second = config.jsLoader();
            observation.addProperty("same", first == second);
            observation.addProperty("constructed",
                    com.github.catvod.crawler.JsLoader.constructed);
        } else if ("clearLoader".equals(entry)) {
            if (testCase.get("flag").getAsBoolean()) {
                prefillLoaders(config);
                config.warmedSearchSpiderKeys.add("k1");
                config.warmedSearchSpiderKeys.add("k2");
            }
            config.clearLoader();
            observation.addProperty("warmedSize", config.warmedSearchSpiderKeys.size());
        } else if ("clearSpiderCache".equals(entry)) {
            prefillLoaders(config);
            config.currentPyKey = "pk";
            config.currentLivePyKey = "lk";
            config.currentLiveSpider = "ls";
            config.clearSpiderCache();
            observation.addProperty("currentPyKey", config.currentPyKey);
            observation.addProperty("currentLivePyKey", config.currentLivePyKey);
            observation.addProperty("currentLiveSpider", config.currentLiveSpider);
        } else if ("addSuperParse".equals(entry)) {
            ParseBean old = new ParseBean();
            old.setName("old");
            old.setUrl("http://old.test");
            old.setType(1);
            config.parseBeanList.add(old);
            config.addSuperParse();
            observation.add("parseBeans", parseBeans(config));
        } else if ("setDefaultParse".equals(entry)) {
            ParseBean old = new ParseBean();
            old.setName("old");
            old.setDefault(true);
            config.mDefaultParse = old;
            ParseBean next = new ParseBean();
            next.setName("next");
            config.setDefaultParse(next);
            observation.addProperty("defaultName", config.mDefaultParse.getName());
            observation.addProperty("oldDefault", old.isDefault);
            observation.addProperty("newDefault", next.isDefault);
        } else if ("loadProxyRules".equals(entry)) {
            config.loadProxyRules(
                    JsonParser.parseString(text(testCase, "json")).getAsJsonObject());
        } else if ("getDanmaku".equals(entry)) {
            JsonElement cell = testCase.get("text");
            if (cell != null && !cell.isJsonNull()) {
                config.danmaku = cell.getAsString();
            }
            result = config.getDanmaku();
        } else if ("jsonExt".equals(entry)) {
            config.jarLoader = new com.github.catvod.crawler.JarLoader();
            LinkedHashMap headers = new LinkedHashMap();
            headers.put("h", "1");
            result = String.valueOf(config.jsonExt(text(testCase, "text"), headers, "flag"));
        } else if ("jsonExtMix".equals(entry)) {
            config.jarLoader = new com.github.catvod.crawler.JarLoader();
            LinkedHashMap headers = new LinkedHashMap();
            headers.put("h", "1");
            result = String.valueOf(
                    config.jsonExtMix(text(testCase, "text"), "a", "b", headers, "flag"));
        } else if ("getIJKCodec".equals(entry)) {
            config.ijkCodes = ijkCodes();
            result = config.getIJKCodec(text(testCase, "key")).getName();
        } else if ("getCurrentIJKCode".equals(entry)) {
            config.ijkCodes = ijkCodes();
            result = config.getCurrentIJKCode().getName();
        } else if ("getImgJar".equals(entry)) {
            result = hex(ApiConfig.getImgJar(text(testCase, "text")));
        } else if ("getters".equals(entry)) {
            config.danmaku = "danmu";
            config.spider = "sp";
            config.vipParseFlags = new ArrayList();
            config.vipParseFlags.add("vip");
            config.ijkCodes = ijkCodes();
            config.configLives = new JsonArray();
            config.configLives.add("live");
            ParseBean parse = new ParseBean();
            parse.setName("p");
            config.mDefaultParse = parse;
            config.myHosts = new LinkedHashMap();
            config.myHosts.put("h", "1");
            LiveChannelGroup group = new LiveChannelGroup();
            group.setGroupName("g");
            config.liveChannelGroupList.add(group);
            JsonObject row = new JsonObject();
            row.addProperty("channelGroupList", String.valueOf(config.getChannelGroupList().size()));
            row.addProperty("configLives", String.valueOf(config.getConfigLives()));
            row.addProperty("defaultParse", String.valueOf(config.getDefaultParse().getName()));
            row.addProperty("ijkCodes", String.valueOf(config.getIjkCodes().size()));
            row.addProperty("myHost", String.valueOf(config.getMyHost()));
            row.addProperty("spider", String.valueOf(config.getSpider()));
            row.addProperty("vipParseFlags", String.valueOf(config.getVipParseFlags()));
            observation.add("getters", row);
        } else if ("parseLiveText".equals(entry)) {
            JsonElement cell = testCase.get("text");
            String value = cell == null || cell.isJsonNull() ? null : cell.getAsString();
            config.parseLiveText(text(testCase, "url"), value);
            observation.addProperty("liveSpider", config.liveSpider);
            observation.addProperty("currentLiveSpider", config.currentLiveSpider);
            observation.addProperty("currentLivePyKey", config.currentLivePyKey);
            observation.addProperty("channelGroups", config.liveChannelGroupList.size());
        } else if ("setLiveJar".equals(entry)) {
            config.liveSpider = "sp";
            config.setLiveJar(text(testCase, "text"));
            observation.addProperty("currentLiveSpider", config.currentLiveSpider);
            observation.addProperty("currentLivePyKey", config.currentLivePyKey);
        } else if ("getCurrentPyKey".equals(entry)) {
            JsonArray sources = JsonParser.parseString(text(testCase, "json")).getAsJsonArray();
            String firstKey = null;
            for (JsonElement element : sources) {
                JsonObject row = element.getAsJsonObject();
                SourceBean bean = new SourceBean();
                bean.setKey(row.get("key").getAsString());
                bean.setApi(row.get("api").getAsString());
                bean.setExt(row.has("ext") ? row.get("ext").getAsString() : "");
                config.sourceBeanList.put(bean.getKey(), bean);
                if (firstKey == null) firstKey = bean.getKey();
            }
            config.currentPlaySourceKey = firstKey;
            if (!text(testCase, "key").isEmpty()) {
                config.currentPyKey = text(testCase, "key");
            }
            result = config.getCurrentPyKey();
        } else if ("findLiveChannel".equals(entry)) {
            ArrayList list = new ArrayList();
            for (String name : text(testCase, "text").split(",")) {
                list.add(item(name, null, null));
            }
            JsonElement cell = testCase.get("key");
            String key = cell == null || cell.isJsonNull() || cell.getAsString().isEmpty()
                    ? null : cell.getAsString();
            LiveChannelItem found = config.findLiveChannel(list, key);
            result = found == null ? null : found.getChannelName();
        } else if ("groupSites".equals(entry)) {
            result = String.valueOf(ApiConfig.groupSites(
                    JsonParser.parseString(text(testCase, "json")).getAsJsonObject(),
                    text(testCase, "key")));
        } else if ("mergeLiveChannel".equals(entry)) {
            ArrayList list = new ArrayList();
            for (JsonElement element
                    : JsonParser.parseString(text(testCase, "json")).getAsJsonArray()) {
                JsonObject row = element.getAsJsonObject();
                list.add(item(row.get("name").getAsString(), csv(row, "urls"),
                        csv(row, "names")));
            }
            LiveChannelItem incoming = item(text(testCase, "key").isEmpty() ? "one"
                    : text(testCase, "key"), "u2", "s2");
            result = Boolean.valueOf(config.mergeLiveChannel(list, incoming));
            observation.add("channels", channels(list));
        } else if ("mergeLiveChannelUrls".equals(entry)) {
            JsonArray rows = JsonParser.parseString(text(testCase, "json")).getAsJsonArray();
            JsonObject left = rows.get(0).getAsJsonObject();
            JsonObject right = rows.get(1).getAsJsonObject();
            LiveChannelItem target = item(left.get("name").getAsString(), csv(left, "urls"),
                    csv(left, "names"));
            LiveChannelItem source = item(right.get("name").getAsString(), csv(right, "urls"),
                    csv(right, "names"));
            config.mergeLiveChannelUrls(target, source);
            observation.addProperty("urls", String.valueOf(target.getChannelUrls()));
            observation.addProperty("names", String.valueOf(target.getChannelSourceNames()));
        } else if ("extractLiveTextEpg".equals(entry)) {
            JsonElement cell = testCase.get("text");
            String value = cell == null || cell.isJsonNull() ? null : cell.getAsString();
            result = config.extractLiveTextEpg(value);
        } else if ("getPySiteKeys".equals(entry)) {
            for (JsonElement element
                    : JsonParser.parseString(text(testCase, "json")).getAsJsonArray()) {
                JsonObject row = element.getAsJsonObject();
                SourceBean bean = new SourceBean();
                bean.setKey(row.get("key").getAsString());
                bean.setApi(row.get("api").getAsString());
                config.sourceBeanList.put(bean.getKey(), bean);
            }
            JsonObject live = new JsonObject();
            live.addProperty("api", "http://x.test/live.py");
            config.liveSiteMap.put("live1", live);
            JsonObject plain = new JsonObject();
            plain.addProperty("api", "http://x.test/plain.jar");
            config.liveSiteMap.put("live2", plain);
            result = String.valueOf(config.getPySiteKeys());
        } else if ("parseLiveConfigContentText".equals(entry)) {
            config.parseLiveConfigContent(text(testCase, "url"), text(testCase, "json"));
        } else if ("parseLiveConfigContentFile".equals(entry)) {
            File file = File.createTempFile("livecfg", ".json");
            FileOutputStream stream = new FileOutputStream(file);
            try {
                stream.write(text(testCase, "json").getBytes(StandardCharsets.UTF_8));
            } finally {
                stream.close();
            }
            try {
                config.parseLiveConfigContent(text(testCase, "url"), file);
            } finally {
                file.delete();
            }
        }
        if (result != null) {
            observation.addProperty("result", String.valueOf(result));
        }
        observation.add("logs", strings(LOG.calls));
        observation.add("hawkCalls", strings(Hawk.calls));
        observation.add("jarLoaderCalls",
                strings(com.github.catvod.crawler.JarLoader.calls));
        observation.add("jsLoaderCalls",
                strings(com.github.catvod.crawler.JsLoader.calls));
        observation.add("pyLoaderCalls",
                strings(com.github.catvod.crawler.pyLoader.calls));
        observation.add("guardCalls",
                strings(com.github.tvbox.osc.security.ExecutionGuard.calls));
        observation.add("okGoCalls", strings(OkGoHelper.calls));
        observation.add("proxyRuleCalls",
                strings(com.github.tvbox.osc.bean.ProxyRule.calls));
        observation.add("md5Calls", strings(com.github.tvbox.osc.util.MD5.calls));
        observation.add("regexCalls", strings(RegexUtils.calls));
        observation.add("base64Calls", base64Calls());
        observation.add("defaultConfigCalls", strings(DefaultConfig.calls));
        observation.add("txtSubscribeCalls",
                strings(com.github.tvbox.osc.util.live.TxtSubscribe.calls));
        observation.add("state", dumpState(config));
    }

    private static JsonArray parseBeans(ApiConfig config) {
        JsonArray out = new JsonArray();
        for (Object element : config.parseBeanList) {
            ParseBean bean = (ParseBean) element;
            JsonObject row = new JsonObject();
            row.addProperty("name", bean.getName());
            row.addProperty("url", bean.getUrl());
            row.addProperty("ext", bean.getExt());
            row.addProperty("type", bean.getType());
            out.add(row);
        }
        return out;
    }

    private static JsonArray channels(List list) {
        JsonArray out = new JsonArray();
        for (Object element : list) {
            LiveChannelItem item = (LiveChannelItem) element;
            JsonObject row = new JsonObject();
            row.addProperty("name", item.getChannelName());
            row.addProperty("urls", String.valueOf(item.getChannelUrls()));
            row.addProperty("names", String.valueOf(item.getChannelSourceNames()));
            out.add(row);
        }
        return out;
    }

    private static JsonObject dumpState(ApiConfig config) {
        JsonObject state = new JsonObject();
        state.addProperty("currentPyKey", config.currentPyKey);
        state.addProperty("currentLivePyKey", config.currentLivePyKey);
        state.addProperty("currentLiveSpider", config.currentLiveSpider);
        state.addProperty("liveSpider", config.liveSpider);
        state.addProperty("spider", config.spider);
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
        JsonArray keys = new JsonArray();
        for (Object key : config.liveSiteMap.keySet()) {
            keys.add((String) key);
        }
        state.add("liveSiteKeys", keys);
        state.addProperty("liveChannelGroupCount", config.liveChannelGroupList.size());
        JsonArray channelGroups = new JsonArray();
        for (Object item : config.liveChannelGroupList) {
            channelGroups.add(((LiveChannelGroup) item).groupName);
        }
        state.add("liveChannelGroups", channelGroups);
        state.addProperty("myHosts", String.valueOf(config.myHosts));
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

    private static String hex(byte[] data) {
        if (data == null) return "null";
        StringBuilder builder = new StringBuilder();
        builder.append(data.length).append(':');
        for (byte value : data) {
            builder.append(Integer.toHexString((value >> 4) & 0xf));
            builder.append(Integer.toHexString(value & 0xf));
        }
        return builder.toString();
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
