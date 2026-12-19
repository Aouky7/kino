// B5c2 harness: replay the host ApiConfig live-config materialisation methods against one
// host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line and that origin is
// proven before a case runs.  Everything the twelve methods touch at run time is either a
// deterministic double compiled into the harness directory (Hawk, LOG, TextUtils, Base64,
// DefaultConfig, LiveSettingGroup/Item, LiveChannelGroup, Handler/Looper and the config
// helpers the constructor calls) or Gson from the pinned own host APK library JAR.
// `parseLiveJson` calls the still-sealed `loadLiveApi`, which executes identically on both
// sides from the side JAR; the fixtures only exercise its type "0" path, which touches no
// player, plugin or network.  Fixtures are frozen inside this file, so the reference and
// the candidate DEX are judged by the same contract, and the Python gate additionally
// requires every observation to be byte-identical between the two builds.  No Android
// device, network, player, plugin or live loader is executed.
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.LiveChannelGroup;
import com.github.tvbox.osc.bean.LiveSettingGroup;
import com.github.tvbox.osc.bean.LiveSettingItem;
import com.github.tvbox.osc.util.AdBlocker;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.OkGoHelper;
import com.github.tvbox.osc.util.VideoParseRuler;
import com.github.tvbox.osc.util.WebSniffRules;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import java.lang.reflect.Field;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public final class ApiConfigLiveHarness {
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
            "com.github.tvbox.osc.bean.LiveSettingGroup",
            "com.github.tvbox.osc.bean.LiveSettingItem",
            "com.github.tvbox.osc.bean.LiveChannelGroup",
            "com.orhanobut.hawk.Hawk",
            "android.os.Handler",
            "android.os.Looper",
            "android.text.TextUtils",
            "android.util.Base64",
    };

    private static final String SITES_JSON =
            "{\"sites\":[{\"key\":\"a\",\"api\":\"https://a.test/api\"},"
                    + "{\"key\":\" b \",\"api\":\"https://b.test/api\",\"name\":\"B\"},"
                    + "{\"key\":\"noapi\"},\"not-an-object\",{\"api\":\"nokey\"},"
                    + "{\"key\":\"site.xyz\",\"api\":\"https://c.test/api\"}],"
                    + "\"spider\":\"./spider.jar\",\"hosts\":[\"k1=v1\",\"k2=v2\",\"bad\"],"
                    + "\"lives\":[{\"name\":\"one\",\"url\":\"http://live.test/one\"},"
                    + "{\"url\":\"http://live.test/two\"}]}";
    private static final String LIVE_JSON =
            "{\"sites\":[{\"key\":\"a\",\"api\":\"https://a.test/api\"}],"
                    + "\"lives\":[{\"name\":\"one\",\"url\":\"http://live.test/one\"},"
                    + "{\"url\":\"http://live.test/two\"}],"
                    + "\"hosts\":[\"k1=v1\",\"k2=v2\",\"bad\"],\"spider\":\"./spider.jar\"}";
    private static final String LIVE_NO_LIVES_JSON =
            "{\"sites\":[{\"key\":\"a\",\"api\":\"https://a.test/api\"}],\"spider\":\"./s.jar\","
                    + "\"hosts\":[\"h=1\"]}";

    private static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        cases.add(c("init-live-settings-fresh", "initLiveSettings"));
        cases.add(set(c("init-live-settings-history", "initLiveSettings"), "hawk",
                "{\"live_api_history\":[\"h1\",\"h2\"]}"));
        cases.add(c("refresh-no-groups", "refreshNoGroups"));
        cases.add(set(c("refresh-after-init", "refreshAfterInit"), "hawk",
                "{\"live_api_history\":[\"h1\",\"h2\"]}"));
        cases.add(set(c("parse-live-sites", "parseLiveSites"), "json", SITES_JSON));
        cases.add(set(c("parse-live-sites-none", "parseLiveSites"), "json", "{\"spider\":\"x\"}"));
        cases.add(set(c("parse-live-sites-bad", "parseLiveSites"), "json", "{\"sites\":\"text\"}"));
        cases.add(set(set(c("parse-live-json", "parseLiveJson"), "json", LIVE_JSON), "url",
                "http://cfg.test/live.json"));
        cases.add(set(set(c("parse-live-json-no-lives", "parseLiveJson"), "json",
                LIVE_NO_LIVES_JSON), "url", "http://cfg.test/live.json"));
        cases.add(set(set(set(c("parse-live-json-index-clamp", "parseLiveJson"), "json",
                LIVE_JSON), "url", "http://cfg.test/live.json"), "hawk",
                "{\"live_group_index\":5}"));
        cases.add(set(set(set(c("parse-live-json-index-used", "parseLiveJson"), "json",
                LIVE_JSON), "url", "http://cfg.test/live.json"), "hawk",
                "{\"live_group_index\":1}"));
        cases.add(set(set(c("parse-live-json-bad-lives", "parseLiveJson"), "json",
                "{\"lives\":[\"not-an-object\"]}"), "url", "http://cfg.test/live.json"));
        cases.add(set(set(c("live-site-exact", "liveSite"), "json", SITES_JSON), "key", "a"));
        cases.add(set(set(c("live-site-suffix", "liveSite"), "json", SITES_JSON), "key",
                "xyz"));
        cases.add(set(set(c("live-site-missing", "liveSite"), "json", SITES_JSON), "key",
                "zzz"));
        cases.add(set(set(c("live-site-empty", "liveSite"), "json", SITES_JSON), "key", ""));
        cases.add(c("has-live-config-result-empty", "hasLiveConfigResult"));
        cases.add(set(c("has-live-config-result-group", "hasLiveConfigResult"), "addGroup", true));
        cases.add(set(c("is-live-json-content-object", "isLiveJsonContent"), "text",
                "{\"a\":1}"));
        cases.add(set(c("is-live-json-content-bom", "isLiveJsonContent"), "text",
                "\ufeff  {\"a\":1}"));
        cases.add(set(c("is-live-json-content-array", "isLiveJsonContent"), "text", "[1]"));
        cases.add(set(c("is-live-json-content-empty", "isLiveJsonContent"), "text", ""));
        cases.add(set(c("is-live-json-content-null", "isLiveJsonContent"), "text", null));
        cases.add(set(c("is-live-spider-api-py", "isLiveSpiderApi"), "text", "./a.py"));
        cases.add(set(c("is-live-spider-api-js", "isLiveSpiderApi"), "text", "./a.js"));
        cases.add(set(c("is-live-spider-api-jar", "isLiveSpiderApi"), "text", "./a.jar"));
        cases.add(set(c("live-connect-timeout-default", "getLiveConnectTimeoutSeconds"), "hawk",
                "{}"));
        cases.add(set(c("live-connect-timeout-set", "getLiveConnectTimeoutSeconds"), "hawk",
                "{\"live_connect_timeout\":3}"));
        cases.add(set(c("live-group-index-key-empty", "getLiveGroupIndexKey"), "hawk", "{}"));
        cases.add(set(c("live-group-index-key-url", "getLiveGroupIndexKey"), "hawk",
                "{\"live_api_url\":\"http://x.test/live.json\"}"));
        cases.add(set(c("live-group-index-default", "getLiveGroupIndex"), "hawk", "{}"));
        cases.add(set(c("live-group-index-set", "getLiveGroupIndex"), "hawk",
                "{\"live_api_url\":\"http://x.test/live.json\",\"live_group_index_http://x.test/live.json\":2}"));
        cases.add(set(c("set-live-group-index", "setLiveGroupIndex"), "index", 3));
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
        row.addProperty("index", 0);
        row.addProperty("addGroup", false);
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
                    "usage: ApiConfigLiveHarness <fixtures.json> <observations.json>"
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
        ClassLoader loader = ApiConfigLiveHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        Path harnessHome = codeSource(ApiConfigLiveHarness.class.getName(), loader);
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
        Base64_reset();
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

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        resetState();
        prefillHawk(testCase);
        ApiConfig config = new ApiConfig();
        LOG.reset();
        Hawk.calls.clear();
        DefaultConfig.reset();
        Base64_reset();
        String entry = text(testCase, "entry");
        Object result = null;
        if ("initLiveSettings".equals(entry)) {
            config.initLiveSettings();
        } else if ("refreshNoGroups".equals(entry)) {
            config.refreshLiveApiHistoryItems();
        } else if ("refreshAfterInit".equals(entry)) {
            config.initLiveSettings();
            LOG.reset();
            Hawk.calls.clear();
            config.refreshLiveApiHistoryItems();
        } else if ("parseLiveSites".equals(entry)) {
            config.parseLiveSites(JsonParser.parseString(text(testCase, "json")).getAsJsonObject());
        } else if ("parseLiveJson".equals(entry)) {
            config.parseLiveJson(text(testCase, "url"), text(testCase, "json"));
        } else if ("liveSite".equals(entry)) {
            config.parseLiveSites(JsonParser.parseString(text(testCase, "json")).getAsJsonObject());
            LOG.reset();
            Hawk.calls.clear();
            result = config.liveSite(text(testCase, "key"));
        } else if ("hasLiveConfigResult".equals(entry)) {
            if (testCase.get("addGroup").getAsBoolean()) {
                LiveChannelGroup group = new LiveChannelGroup();
                group.setGroupName("g");
                config.liveChannelGroupList.add(group);
            }
            result = Boolean.valueOf(config.hasLiveConfigResult());
        } else if ("isLiveJsonContent".equals(entry)) {
            JsonElement cell = testCase.get("text");
            String value = cell == null || cell.isJsonNull() ? null : cell.getAsString();
            result = Boolean.valueOf(config.isLiveJsonContent(value));
        } else if ("isLiveSpiderApi".equals(entry)) {
            result = Boolean.valueOf(config.isLiveSpiderApi(text(testCase, "text")));
        } else if ("getLiveConnectTimeoutSeconds".equals(entry)) {
            result = Integer.valueOf(config.getLiveConnectTimeoutSeconds());
        } else if ("getLiveGroupIndexKey".equals(entry)) {
            result = ApiConfig.getLiveGroupIndexKey();
        } else if ("getLiveGroupIndex".equals(entry)) {
            result = Integer.valueOf(ApiConfig.getLiveGroupIndex());
        } else if ("setLiveGroupIndex".equals(entry)) {
            ApiConfig.setLiveGroupIndex(testCase.get("index").getAsInt());
        }
        if (result != null) {
            observation.addProperty("result", String.valueOf(result));
        }
        observation.add("logs", strings(LOG.calls));
        observation.add("hawkCalls", strings(Hawk.calls));
        observation.add("defaultConfigCalls", strings(DefaultConfig.calls));
        observation.add("base64Calls", base64Calls());
        observation.add("state", dumpState(config));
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

    private static JsonObject dumpState(ApiConfig config) throws Exception {
        JsonObject state = new JsonObject();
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
        state.addProperty("liveSpider", config.liveSpider == null ? null : config.liveSpider);
        state.addProperty("currentLiveSpider",
                config.currentLiveSpider == null ? null : config.currentLiveSpider);
        JsonObject hosts = new JsonObject();
        if (config.myHosts != null) {
            for (Object key : config.myHosts.keySet()) {
                hosts.addProperty((String) key, String.valueOf(config.myHosts.get(key)));
            }
        }
        state.add("myHosts", hosts);
        JsonArray channelGroups = new JsonArray();
        for (Object item : config.liveChannelGroupList) {
            LiveChannelGroup group = (LiveChannelGroup) item;
            channelGroups.add(group.groupName == null ? null : group.groupName);
        }
        state.add("liveChannelGroups", channelGroups);
        state.addProperty("liveChannelGroupCount", config.liveChannelGroupList.size());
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
