// B4 harness: replay the host ApiConfig source-management methods against one host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line, and that origin is
// proven before a single case runs.  The tvbox core classes it calls at run time
// (SourceBean, MD5, LOG, AdBlocker, IJKCode, SourceViewModel) and the Android/Hawk
// dependencies are in-memory doubles compiled into the harness class directory, so they
// shadow the core and library JARs on the classpath; Gson comes from the pinned host
// library JAR.  The fixtures are frozen inside this file, so the reference and the
// candidate DEX are judged by the same contract, and the Python gate additionally
// requires every observation to be byte-identical between the two builds.  Nothing here
// runs Android, a network, a player, a database or any plugin code.
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.IJKCode;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.AdBlocker;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;
import com.orhanobut.hawk.Hawk;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class ApiConfigHarness {
    private static final String[] TARGET_CLASSES = {
            "com.github.tvbox.osc.api.ApiConfig",
    };
    private static final String[] LIBRARY_CLASSES = {
            "com.google.gson.Gson",
            "com.google.gson.JsonParser",
            "com.google.gson.JsonObject",
            "com.google.gson.JsonArray",
            "com.google.gson.JsonElement",
    };
    // Doubles compiled into the harness class directory: they must win over the core
    // JAR and the framework stubs, never resolve into a side JAR.
    private static final String[] SHADOWED_CLASSES = {
            "com.github.tvbox.osc.bean.SourceBean",
            "com.github.tvbox.osc.bean.IJKCode",
            "com.github.tvbox.osc.util.MD5",
            "com.github.tvbox.osc.util.LOG",
            "com.github.tvbox.osc.util.AdBlocker",
            "com.github.tvbox.osc.viewmodel.SourceViewModel",
            "com.orhanobut.hawk.Hawk",
            "android.os.Handler",
            "android.os.Looper",
            "android.text.TextUtils",
    };
    // A core-plugin class the frozen ApiConfig members reference but the cases never
    // call: it proves the dependency JAR is the one on the classpath.
    private static final String[] CORE_CLASSES = {
            "com.github.tvbox.osc.bean.LiveChannelGroup",
    };

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            System.exit(0);
        }
        if (args.length < 6) {
            throw new IllegalArgumentException(
                    "usage: ApiConfigHarness <fixtures.json> <observations.json> <source.jar>"
                            + " <library.jar> <core.jar> <origins.json>");
        }
        Path fixturePath = Paths.get(args[0]);
        Path outputPath = Paths.get(args[1]);
        JsonObject origins = verifyOrigins(Paths.get(args[2]).toRealPath(),
                Paths.get(args[3]).toRealPath(), Paths.get(args[4]).toRealPath());
        Files.write(Paths.get(args[5]), origins.toString().getBytes(StandardCharsets.UTF_8));
        String raw = new String(Files.readAllBytes(fixturePath), StandardCharsets.UTF_8);
        JsonArray cases = JsonParser.parseString(raw).getAsJsonArray();
        JsonArray out = new JsonArray();
        List<String> failures = new ArrayList<String>();
        for (JsonElement element : cases) {
            JsonObject testCase = element.getAsJsonObject();
            JsonObject observation = runCase(testCase);
            out.add(observation);
            verifyExpectations(testCase, observation, failures);
        }
        Files.write(outputPath, out.toString().getBytes(StandardCharsets.UTF_8));
        for (String line : failures) System.err.println("FAIL " + line);
        System.err.println("cases=" + out.size() + " failures=" + failures.size());
        System.exit(failures.isEmpty() ? 0 : 1);
    }

    // ---- origin proof ----

    private static JsonObject verifyOrigins(Path expectedSource, Path expectedLibrary,
                                            Path expectedCore) throws Exception {
        ClassLoader loader = ApiConfigHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        for (String name : CORE_CLASSES) checkOrigin(name, expectedCore, loader, origins);
        Path harnessHome = codeSource(ApiConfigHarness.class.getName(), loader);
        if (!Files.isDirectory(harnessHome)) {
            throw new AssertionError("Harness classes do not load from a directory: " + harnessHome);
        }
        if (harnessHome.equals(expectedSource) || harnessHome.equals(expectedLibrary)
                || harnessHome.equals(expectedCore)) {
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
        report.addProperty("coreOriginVerified", true);
        report.addProperty("harnessOriginVerified", true);
        report.addProperty("expectedSourceJar", expectedSource.toString());
        report.addProperty("expectedLibraryJar", expectedLibrary.toString());
        report.addProperty("expectedCoreJar", expectedCore.toString());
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
        if (type.getProtectionDomain() == null || type.getProtectionDomain().getCodeSource() == null) {
            throw new AssertionError("Missing CodeSource for " + name);
        }
        URL location = type.getProtectionDomain().getCodeSource().getLocation();
        return Paths.get(location.toURI()).toRealPath();
    }

    // ---- one case ----

    private static JsonObject runCase(JsonObject testCase) {
        JsonObject observation = new JsonObject();
        observation.addProperty("name", string(testCase, "name"));
        observation.addProperty("entry", string(testCase, "entry"));
        try {
            dispatch(testCase, observation);
        } catch (Throwable failure) {
            observation.addProperty("exception", describe(failure));
        }
        return observation;
    }

    private static void resetState() {
        Hawk.reset();
        MD5.reset();
        LOG.reset();
        AdBlocker.reset();
        SourceViewModel.reset();
        ApiConfig.instance = null;
    }

    private static void prefill(JsonObject testCase) {
        if (testCase.has("hawkStore") && testCase.get("hawkStore").isJsonObject()) {
            for (Map.Entry<String, JsonElement> entry
                    : testCase.getAsJsonObject("hawkStore").entrySet()) {
                JsonElement value = entry.getValue();
                Object stored;
                if (value.isJsonNull()) {
                    stored = null;
                } else if (value.isJsonPrimitive() && value.getAsJsonPrimitive().isBoolean()) {
                    stored = Boolean.valueOf(value.getAsBoolean());
                } else if (value.isJsonPrimitive() && value.getAsJsonPrimitive().isNumber()) {
                    stored = Integer.valueOf(value.getAsInt());
                } else {
                    stored = value.getAsString();
                }
                Hawk.store.put(entry.getKey(), stored);
            }
        }
        if (testCase.has("adHosts")) {
            for (JsonElement item : testCase.getAsJsonArray("adHosts")) {
                AdBlocker.hosts.add(item.getAsString());
            }
        }
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        String entry = string(testCase, "entry");
        resetState();
        prefill(testCase);
        if ("get".equals(entry)) {
            if (testCase.has("preset") && testCase.get("preset").getAsBoolean()) {
                ApiConfig preset = new ApiConfig();
                ApiConfig.instance = preset;
                Hawk.reset();
                MD5.reset();
                LOG.reset();
                AdBlocker.reset();
                SourceViewModel.reset();
                ApiConfig first = ApiConfig.get();
                ApiConfig second = ApiConfig.get();
                observation.addProperty("retSame", first == second && first == preset);
                observation.add("state", dumpState(first, first.searchSourceBeanList));
                observation.add("hawkCalls", strings(Hawk.calls));
                return;
            }
            ApiConfig first = ApiConfig.get();
            ApiConfig second = ApiConfig.get();
            observation.addProperty("retSame", first == second);
            observation.add("init", dumpInit(first));
            return;
        }
        ApiConfig cfg = new ApiConfig();
        ApiConfig.instance = cfg;
        if ("init".equals(entry)) {
            observation.add("init", dumpInit(cfg));
            return;
        }
        hydrate(cfg, testCase);
        Hawk.calls.clear();
        MD5.calls.clear();
        LOG.calls.clear();
        Object searchBefore = cfg.searchSourceBeanList;
        if ("getSource".equals(entry)) {
            SourceBean bean = cfg.getSource(string(testCase, "key"));
            observation.add("ret", dumpBean(bean));
            observation.add("state", dumpState(cfg, searchBefore));
            return;
        }
        if ("getSourceBeanList".equals(entry) || "getSwitchSourceBeanList".equals(entry)
                || "copySources".equals(entry)) {
            List list;
            if ("getSourceBeanList".equals(entry)) {
                list = cfg.getSourceBeanList();
            } else if ("getSwitchSourceBeanList".equals(entry)) {
                list = cfg.getSwitchSourceBeanList();
            } else {
                list = cfg.copySources();
            }
            observation.add("retList", dumpList(list));
            // The returned list is a snapshot: clearing it must not touch ApiConfig.
            list.clear();
            observation.add("state", dumpState(cfg, searchBefore));
            return;
        }
        if ("getHomeSourceBean".equals(entry)) {
            SourceBean bean = cfg.getHomeSourceBean();
            observation.add("ret", dumpBean(bean));
            observation.addProperty("retIsEmptyHome", bean == cfg.emptyHome);
            return;
        }
        if ("getPushSourceBean".equals(entry)) {
            observation.add("ret", dumpBean(cfg.getPushSourceBean()));
            return;
        }
        if ("getPushSourceBeanList".equals(entry)) {
            observation.add("retList", dumpList(cfg.getPushSourceBeanList()));
            return;
        }
        if ("clearAllSources".equals(entry)) {
            cfg.clearAllSources();
            observation.add("state", dumpState(cfg, searchBefore));
            return;
        }
        if ("removeSource".equals(entry)) {
            String key = testCase.has("key") && !testCase.get("key").isJsonNull()
                    ? testCase.get("key").getAsString() : null;
            observation.addProperty("retBool", cfg.removeSource(key));
            observation.add("state", dumpState(cfg, searchBefore));
            return;
        }
        if ("reorderSources".equals(entry)) {
            List<String> order = null;
            if (testCase.has("order") && !testCase.get("order").isJsonNull()) {
                order = new ArrayList<String>();
                for (JsonElement item : testCase.getAsJsonArray("order")) {
                    order.add(item.isJsonNull() ? null : item.getAsString());
                }
            }
            observation.addProperty("retBool", cfg.reorderSources(order));
            observation.add("state", dumpState(cfg, searchBefore));
            return;
        }
        if ("setSourceBean".equals(entry)) {
            SourceBean bean = testCase.has("bean") && !testCase.get("bean").isJsonNull()
                    ? bean(testCase.getAsJsonObject("bean")) : null;
            cfg.setSourceBean(bean);
            observation.add("state", dumpState(cfg, searchBefore));
            observation.add("hawkCalls", strings(Hawk.calls));
            observation.add("hawkStore", dumpHawkStore());
            observation.add("md5Calls", strings(MD5.calls));
            return;
        }
        if ("getCurrentProxySource".equals(entry)) {
            Map<String, Object> map = new LinkedHashMap<String, Object>();
            if (testCase.has("map") && testCase.get("map").isJsonObject()) {
                for (Map.Entry<String, JsonElement> item
                        : testCase.getAsJsonObject("map").entrySet()) {
                    map.put(item.getKey(), item.getValue().isJsonNull()
                            ? null : item.getValue().getAsString());
                }
            }
            SourceBean bean = cfg.getCurrentProxySource(map);
            observation.add("ret", dumpBean(bean));
            observation.addProperty("retIsEmptyHome", bean == cfg.emptyHome);
            observation.add("map", dumpMap(map));
            return;
        }
        if ("isNodeJsSource".equals(entry)) {
            SourceBean bean = testCase.has("bean") && !testCase.get("bean").isJsonNull()
                    ? bean(testCase.getAsJsonObject("bean")) : null;
            observation.addProperty("retBool", ApiConfig.isNodeJsSource(bean));
            return;
        }
        throw new IllegalArgumentException("unknown entry " + entry);
    }

    private static void hydrate(ApiConfig cfg, JsonObject testCase) {
        if (testCase.has("sources")) {
            for (JsonElement item : testCase.getAsJsonArray("sources")) {
                SourceBean bean = bean(item.getAsJsonObject());
                cfg.sourceBeanList.put(bean.key, bean);
            }
        }
        if (testCase.has("home") && !testCase.get("home").isJsonNull()) {
            String key = testCase.get("home").getAsString();
            SourceBean bean = (SourceBean) cfg.sourceBeanList.get(key);
            if (bean == null) {
                bean = new SourceBean();
                bean.setKey(key);
            }
            cfg.mHomeSource = bean;
        }
        if (testCase.has("play")) {
            cfg.currentPlaySourceKey = string(testCase, "play");
        }
        if (testCase.has("search") && testCase.get("search").getAsBoolean()) {
            List stale = new ArrayList();
            stale.add("stale");
            cfg.searchSourceBeanList = stale;
        }
    }

    private static SourceBean bean(JsonObject spec) {
        SourceBean bean = new SourceBean();
        if (spec.has("key")) bean.setKey(string(spec, "key"));
        if (spec.has("name")) bean.setName(string(spec, "name"));
        if (spec.has("api")) bean.setApi(string(spec, "api"));
        if (spec.has("type")) bean.setType(spec.get("type").getAsInt());
        if (spec.has("playerType")) bean.setPlayerType(spec.get("playerType").getAsInt());
        if (spec.has("push")) bean.setPush(spec.get("push").getAsInt());
        return bean;
    }

    private static String string(JsonObject object, String name) {
        if (!object.has(name)) return null;
        JsonElement value = object.get(name);
        return value == null || value.isJsonNull() ? null : value.getAsString();
    }

    private static String describe(Throwable failure) {
        String message = failure.getMessage();
        return failure.getClass().getName() + (message == null ? "" : ": " + message);
    }

    // ---- observation dumps ----

    private static JsonElement dumpBean(SourceBean bean) {
        if (bean == null) return JsonNull.INSTANCE;
        JsonObject out = new JsonObject();
        out.addProperty("key", bean.key);
        out.addProperty("name", bean.name);
        out.addProperty("type", bean.type);
        out.addProperty("playerType", bean.playerType);
        out.addProperty("push", bean.push);
        out.addProperty("api", bean.api);
        return out;
    }

    private static JsonArray dumpList(List list) {
        JsonArray out = new JsonArray();
        if (list == null) return out;
        for (Object item : list) out.add(dumpBean((SourceBean) item));
        return out;
    }

    private static JsonArray strings(List<String> values) {
        JsonArray out = new JsonArray();
        for (String value : values) out.add(value);
        return out;
    }

    private static JsonObject dumpState(ApiConfig cfg, Object searchBefore) {
        JsonObject state = new JsonObject();
        JsonArray keys = new JsonArray();
        for (Object key : cfg.sourceBeanList.keySet()) keys.add((String) key);
        state.add("sources", keys);
        state.addProperty("home", cfg.mHomeSource == null ? (String) null : cfg.mHomeSource.key);
        state.addProperty("homeIsNull", cfg.mHomeSource == null);
        state.addProperty("searchIsNull", cfg.searchSourceBeanList == null);
        state.addProperty("searchSize",
                cfg.searchSourceBeanList == null ? -1 : cfg.searchSourceBeanList.size());
        state.addProperty("searchReplaced", cfg.searchSourceBeanList != searchBefore);
        state.addProperty("sourceViewModelCalls", SourceViewModel.clearRuntimeCacheCalls);
        return state;
    }

    private static JsonObject dumpHawkStore() {
        JsonObject out = new JsonObject();
        for (Object item : Hawk.store.entrySet()) {
            Map.Entry entry = (Map.Entry) item;
            out.addProperty(String.valueOf(entry.getKey()), String.valueOf(entry.getValue()));
        }
        return out;
    }

    private static JsonObject dumpMap(Map<String, Object> map) {
        JsonObject out = new JsonObject();
        for (Map.Entry<String, Object> entry : map.entrySet()) {
            out.addProperty(entry.getKey(),
                    entry.getValue() == null ? (String) null : String.valueOf(entry.getValue()));
        }
        return out;
    }

    private static JsonObject dumpInit(ApiConfig cfg) {
        JsonObject out = new JsonObject();
        out.addProperty("spider", cfg.spider);
        out.addProperty("currentPyKey", cfg.currentPyKey);
        out.addProperty("currentLivePyKey", cfg.currentLivePyKey);
        out.addProperty("currentPlaySourceKey", cfg.currentPlaySourceKey);
        out.addProperty("loadedLiveConfigUrl", cfg.loadedLiveConfigUrl);
        out.addProperty("wallpaper", cfg.wallpaper);
        out.addProperty("logo", cfg.logo);
        out.addProperty("danmaku", cfg.danmaku);
        out.addProperty("userAgent", cfg.userAgent);
        out.addProperty("TempKey", cfg.TempKey);
        out.addProperty("liveSpider", cfg.liveSpider);
        out.addProperty("emptyHomePresent", cfg.emptyHome != null);
        out.addProperty("emptyHomeKey", cfg.emptyHome == null ? (String) null : cfg.emptyHome.key);
        out.addProperty("mainHandlerPresent", cfg.mainHandler != null);
        out.addProperty("configLoadExecutorPresent", cfg.configLoadExecutor != null);
        out.addProperty("jarLoadExecutorPresent", cfg.jarLoadExecutor != null);
        out.addProperty("danmuSearchExecutorPresent", cfg.danmuSearchExecutor != null);
        out.addProperty("warmedSearchSpiderKeysSize", cfg.warmedSearchSpiderKeys.size());
        out.addProperty("liveSiteMapSize", cfg.liveSiteMap.size());
        out.addProperty("liveSettingGroupListSize", cfg.liveSettingGroupList.size());
        out.addProperty("liveChannelGroupListSize", cfg.liveChannelGroupList.size());
        out.addProperty("parseBeanListSize", cfg.parseBeanList.size());
        out.addProperty("sourceBeanListSize", cfg.sourceBeanList.size());
        out.addProperty("searchSourceBeanListSize", cfg.searchSourceBeanList.size());
        out.addProperty("gsonPresent", cfg.gson != null);
        out.addProperty("ijkCodesSize", cfg.ijkCodes == null ? -1 : cfg.ijkCodes.size());
        JsonArray codes = new JsonArray();
        if (cfg.ijkCodes != null) {
            for (Object item : cfg.ijkCodes) {
                IJKCode code = (IJKCode) item;
                JsonObject row = new JsonObject();
                row.addProperty("name", code.getName());
                row.addProperty("selected", code.selected);
                row.addProperty("optionSize", code.getOption() == null ? -1 : code.getOption().size());
                codes.add(row);
            }
        }
        out.add("ijkCodes", codes);
        out.addProperty("adHosts", AdBlocker.hosts.size());
        out.addProperty("adAddCalls", AdBlocker.addCalls);
        out.add("hawkCalls", strings(Hawk.calls));
        out.add("logCalls", strings(LOG.calls));
        return out;
    }

    // ---- assertions ----

    private static void verifyExpectations(JsonObject testCase, JsonObject observation,
                                           List<String> failures) {
        String name = string(testCase, "name");
        if (!testCase.has("expect")) return;
        for (Map.Entry<String, JsonElement> entry
                : testCase.getAsJsonObject("expect").entrySet()) {
            JsonElement actual = path(observation, entry.getKey());
            if (!entry.getValue().equals(actual)) {
                failures.add(name + " " + entry.getKey() + " expected " + entry.getValue()
                        + " but was " + actual);
            }
        }
    }

    private static JsonElement path(JsonObject observation, String dotted) {
        JsonElement current = observation;
        for (String part : dotted.split("\\.")) {
            if (current == null || current.isJsonNull()) return JsonNull.INSTANCE;
            if ("size()".equals(part)) {
                if (current.isJsonArray()) {
                    return new JsonPrimitive(Integer.valueOf(current.getAsJsonArray().size()));
                }
                if (current.isJsonObject()) {
                    return new JsonPrimitive(Integer.valueOf(current.getAsJsonObject().size()));
                }
                return JsonNull.INSTANCE;
            }
            if (current.isJsonArray()) {
                int index;
                try {
                    index = Integer.parseInt(part);
                } catch (NumberFormatException failure) {
                    return JsonNull.INSTANCE;
                }
                JsonArray array = current.getAsJsonArray();
                if (index < 0 || index >= array.size()) return JsonNull.INSTANCE;
                current = array.get(index);
            } else if (current.isJsonObject()) {
                current = current.getAsJsonObject().get(part);
            } else {
                return JsonNull.INSTANCE;
            }
        }
        return current == null ? JsonNull.INSTANCE : current;
    }

    // ---- fixture builders ----

    static JsonObject row(String name, String entry) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        return row;
    }

    static JsonObject source(String key, String name, String api, int type, int playerType,
                             int push) {
        JsonObject spec = new JsonObject();
        spec.addProperty("key", key);
        spec.addProperty("name", name);
        spec.addProperty("api", api);
        spec.addProperty("type", type);
        spec.addProperty("playerType", playerType);
        spec.addProperty("push", push);
        return spec;
    }

    static JsonObject source(String key, String name) {
        return source(key, name, "/spider/" + key, 0, 0, 0);
    }

    static void add(JsonObject row, String field, JsonElement value) {
        JsonArray items = row.has(field) ? row.getAsJsonArray(field) : new JsonArray();
        items.add(value);
        row.add(field, items);
    }

    static JsonArray array(String... values) {
        JsonArray out = new JsonArray();
        for (String value : values) {
            if (value == null) {
                out.add(JsonNull.INSTANCE);
            } else {
                out.add(value);
            }
        }
        return out;
    }

    static JsonArray arrays(String[]... values) {
        JsonArray out = new JsonArray();
        for (String[] row : values) out.add(array(row));
        return out;
    }

    static void expect(JsonObject row, String path, JsonElement value) {
        JsonObject expectations = row.has("expect") ? row.getAsJsonObject("expect")
                : new JsonObject();
        expectations.add(path, value);
        row.add("expect", expectations);
    }

    static void expectText(JsonObject row, String path, String value) {
        expect(row, path, value == null ? JsonNull.INSTANCE : new JsonPrimitive(value));
    }

    static void expectNum(JsonObject row, String path, int value) {
        expect(row, path, new JsonPrimitive(Integer.valueOf(value)));
    }

    static void expectNull(JsonObject row, String path) {
        expect(row, path, JsonNull.INSTANCE);
    }

    static void expectBool(JsonObject row, String path, boolean value) {
        expect(row, path, new JsonPrimitive(Boolean.valueOf(value)));
    }

    // ---- cases ----

    static JsonArray fixtures() {
        JsonArray cases = new JsonArray();

        // get(): singleton creation and the initial field state.
        JsonObject getNew = row("get-singleton", "get");
        expectBool(getNew, "retSame", true);
        expectText(getNew, "init.userAgent", "okhttp/3.15");
        expectNull(getNew, "init.spider");
        expectText(getNew, "init.currentPyKey", "");
        expectNum(getNew, "init.sourceBeanListSize", 0);
        expectNum(getNew, "init.ijkCodesSize", 2);
        expectText(getNew, "init.ijkCodes.0.name", "软解码");
        expectBool(getNew, "init.ijkCodes.0.selected", false);
        expectText(getNew, "init.ijkCodes.1.name", "硬解码");
        expectBool(getNew, "init.ijkCodes.1.selected", true);
        expectNum(getNew, "init.adHosts", 57);
        expectNum(getNew, "init.adAddCalls", 57);
        cases.add(getNew);

        JsonObject getPreset = row("get-preset", "get");
        getPreset.addProperty("preset", true);
        expectBool(getPreset, "retSame", true);
        expectNum(getPreset, "hawkCalls.size()", 0);
        cases.add(getPreset);

        // <init>: field defaults, default config, Hawk and AdBlocker side effects.
        JsonObject initDefaults = row("init-defaults", "init");
        expectText(initDefaults, "init.spider", null);
        expectText(initDefaults, "init.currentPyKey", "");
        expectText(initDefaults, "init.currentLivePyKey", "");
        expectText(initDefaults, "init.currentPlaySourceKey", "");
        expectText(initDefaults, "init.loadedLiveConfigUrl", "");
        expectText(initDefaults, "init.wallpaper", "");
        expectText(initDefaults, "init.logo", "");
        expectText(initDefaults, "init.danmaku", "");
        expectText(initDefaults, "init.TempKey", null);
        expectText(initDefaults, "init.liveSpider", "");
        expectText(initDefaults, "init.userAgent", "okhttp/3.15");
        expectBool(initDefaults, "init.emptyHomePresent", true);
        expectNull(initDefaults, "init.emptyHomeKey");
        expectBool(initDefaults, "init.mainHandlerPresent", true);
        expectBool(initDefaults, "init.configLoadExecutorPresent", true);
        expectBool(initDefaults, "init.jarLoadExecutorPresent", true);
        expectBool(initDefaults, "init.danmuSearchExecutorPresent", true);
        expectBool(initDefaults, "init.gsonPresent", true);
        expectNum(initDefaults, "init.sourceBeanListSize", 0);
        expectNum(initDefaults, "init.liveSiteMapSize", 0);
        expectNum(initDefaults, "init.liveSettingGroupListSize", 0);
        expectNum(initDefaults, "init.liveChannelGroupListSize", 0);
        expectNum(initDefaults, "init.parseBeanListSize", 0);
        expectNum(initDefaults, "init.searchSourceBeanListSize", 0);
        expectNum(initDefaults, "init.warmedSearchSpiderKeysSize", 0);
        expectNum(initDefaults, "init.ijkCodesSize", 2);
        expectNum(initDefaults, "init.adHosts", 57);
        expectText(initDefaults, "init.hawkCalls.0", "put:live_group_list");
        expectText(initDefaults, "init.hawkCalls.1", "get:ijk_codec");
        expectText(initDefaults, "init.logCalls.0", "i:echo-default-config-----------load");
        cases.add(initDefaults);

        JsonObject initIjk = row("init-ijk-selected", "init");
        JsonObject ijkStore = new JsonObject();
        ijkStore.addProperty("ijk_codec", "软解码");
        initIjk.add("hawkStore", ijkStore);
        expectBool(initIjk, "init.ijkCodes.0.selected", true);
        expectBool(initIjk, "init.ijkCodes.1.selected", false);
        cases.add(initIjk);

        JsonObject initIjkUnknown = row("init-ijk-unknown", "init");
        JsonObject unknownStore = new JsonObject();
        unknownStore.addProperty("ijk_codec", "不存在");
        initIjkUnknown.add("hawkStore", unknownStore);
        expectBool(initIjkUnknown, "init.ijkCodes.0.selected", true);
        expectBool(initIjkUnknown, "init.ijkCodes.1.selected", false);
        cases.add(initIjkUnknown);

        JsonObject initAds = row("init-ads-prefilled", "init");
        JsonArray preAds = new JsonArray();
        preAds.add("pre.example");
        initAds.add("adHosts", preAds);
        expectNum(initAds, "init.adHosts", 1);
        expectNum(initAds, "init.adAddCalls", 0);
        cases.add(initAds);

        // getSource: map hit, synthesized push beans, absent key, null key.
        JsonObject srcMissing = row("getSource-missing", "getSource");
        add(srcMissing, "sources", source("k1", "A"));
        add(srcMissing, "sources", source("k2", "B"));
        srcMissing.addProperty("key", "nope");
        expectNull(srcMissing, "ret");
        cases.add(srcMissing);

        JsonObject srcHit = row("getSource-hit", "getSource");
        add(srcHit, "sources", source("k1", "A", "/spider/a", 1, 2, 0));
        srcHit.addProperty("key", "k1");
        expectText(srcHit, "ret.key", "k1");
        expectText(srcHit, "ret.name", "A");
        expectText(srcHit, "ret.api", "/spider/a");
        expectNum(srcHit, "ret.type", 1);
        expectNum(srcHit, "ret.playerType", 2);
        cases.add(srcHit);

        JsonObject srcPush = row("getSource-push-agent", "getSource");
        srcPush.addProperty("key", "push_agent");
        expectText(srcPush, "ret.key", "push_agent");
        expectText(srcPush, "ret.name", "推送");
        expectNum(srcPush, "ret.type", -1);
        expectNum(srcPush, "ret.playerType", -1);
        expectNum(srcPush, "state.sources.size()", 0);
        cases.add(srcPush);

        JsonObject srcFallback = row("getSource-push-fallback", "getSource");
        srcFallback.addProperty("key", "push_fallback");
        expectText(srcFallback, "ret.key", "push_fallback");
        expectText(srcFallback, "ret.name", "直接播放 / 网页嗅探");
        expectNum(srcFallback, "ret.type", -1);
        expectNum(srcFallback, "ret.playerType", -1);
        cases.add(srcFallback);

        JsonObject srcPushPresent = row("getSource-push-agent-present", "getSource");
        add(srcPushPresent, "sources", source("push_agent", "自定义推送"));
        srcPushPresent.addProperty("key", "push_agent");
        expectText(srcPushPresent, "ret.key", "push_agent");
        expectText(srcPushPresent, "ret.name", "自定义推送");
        cases.add(srcPushPresent);

        JsonObject srcNullKey = row("getSource-null-key", "getSource");
        add(srcNullKey, "sources", source("k1", "A"));
        expectNull(srcNullKey, "ret");
        cases.add(srcNullKey);

        // getSourceBeanList / getSwitchSourceBeanList / copySources: order and snapshot.
        JsonObject listOrder = row("getSourceBeanList-order", "getSourceBeanList");
        add(listOrder, "sources", source("k1", "A"));
        add(listOrder, "sources", source("k2", "B"));
        add(listOrder, "sources", source("k3", "C"));
        expectNum(listOrder, "retList.size()", 3);
        expectText(listOrder, "retList.0.key", "k1");
        expectText(listOrder, "retList.1.key", "k2");
        expectText(listOrder, "retList.2.key", "k3");
        expectNum(listOrder, "state.sources.size()", 3);
        cases.add(listOrder);

        JsonObject listEmpty = row("getSourceBeanList-empty", "getSourceBeanList");
        expectNum(listEmpty, "retList.size()", 0);
        cases.add(listEmpty);

        JsonObject switchList = row("getSwitchSourceBeanList-order", "getSwitchSourceBeanList");
        add(switchList, "sources", source("k2", "B"));
        add(switchList, "sources", source("k1", "A"));
        expectText(switchList, "retList.0.key", "k2");
        expectText(switchList, "retList.1.key", "k1");
        expectNum(switchList, "state.sources.size()", 2);
        cases.add(switchList);

        JsonObject copyOrder = row("copySources-order", "copySources");
        add(copyOrder, "sources", source("k1", "A"));
        add(copyOrder, "sources", source("k2", "B"));
        expectNum(copyOrder, "retList.size()", 2);
        expectText(copyOrder, "retList.1.key", "k2");
        expectNum(copyOrder, "state.sources.size()", 2);
        cases.add(copyOrder);

        // getHomeSourceBean: emptyHome fallback versus a configured home.
        JsonObject homeNull = row("getHomeSourceBean-empty", "getHomeSourceBean");
        add(homeNull, "sources", source("k1", "A"));
        expectNull(homeNull, "ret.key");
        expectBool(homeNull, "retIsEmptyHome", true);
        cases.add(homeNull);

        JsonObject homeSet = row("getHomeSourceBean-set", "getHomeSourceBean");
        add(homeSet, "sources", source("k1", "A"));
        add(homeSet, "sources", source("k2", "B"));
        homeSet.addProperty("home", "k2");
        expectText(homeSet, "ret.key", "k2");
        expectText(homeSet, "ret.name", "B");
        expectBool(homeSet, "retIsEmptyHome", false);
        cases.add(homeSet);

        // getPushSourceBean: direct push_agent, first push bean, synthesized fallback.
        JsonObject pushDirect = row("getPushSourceBean-direct", "getPushSourceBean");
        add(pushDirect, "sources", source("k1", "X", "/spider/x", 0, 0, 1));
        add(pushDirect, "sources", source("push_agent", "P", "/spider/p", 0, 0, 0));
        expectText(pushDirect, "ret.key", "push_agent");
        expectText(pushDirect, "ret.name", "P");
        cases.add(pushDirect);

        JsonObject pushFirst = row("getPushSourceBean-first", "getPushSourceBean");
        add(pushFirst, "sources", source("k1", "X", "/spider/x", 0, 0, 1));
        add(pushFirst, "sources", source("k2", "Y", "/spider/y", 0, 0, 1));
        expectText(pushFirst, "ret.key", "k1");
        expectText(pushFirst, "ret.name", "X");
        cases.add(pushFirst);

        JsonObject pushSynth = row("getPushSourceBean-synth", "getPushSourceBean");
        add(pushSynth, "sources", source("k1", "A"));
        expectText(pushSynth, "ret.key", "push_agent");
        expectText(pushSynth, "ret.name", "推送");
        expectNum(pushSynth, "ret.type", -1);
        expectNum(pushSynth, "ret.playerType", -1);
        cases.add(pushSynth);

        JsonObject pushNode = row("getPushSourceBean-nodejs", "getPushSourceBean");
        add(pushNode, "sources", source("nodejs_push", "N", "/spider/n", 0, 0, 0));
        expectText(pushNode, "ret.key", "nodejs_push");
        expectText(pushNode, "ret.name", "N");
        cases.add(pushNode);

        // getPushSourceBeanList: isPush filter and order.
        JsonObject pushList = row("getPushSourceBeanList-filter", "getPushSourceBeanList");
        add(pushList, "sources", source("a", "A", "/spider/a", 0, 0, 1));
        add(pushList, "sources", source("b", "B", "/spider/b", 0, 0, 0));
        add(pushList, "sources", source("push_agent", "P", "/spider/p", 0, 0, 0));
        add(pushList, "sources", source("nodejs_push", "N1", "/spider/n1", 0, 0, 0));
        add(pushList, "sources", source("nodejs_push_agent", "N2", "/spider/n2", 0, 0, 0));
        add(pushList, "sources", source("c", "C", "/spider/c", 0, 0, 0));
        add(pushList, "sources", source("nodejs_other", "N3", "/spider/n3", 0, 0, 0));
        expectNum(pushList, "retList.size()", 4);
        expectText(pushList, "retList.0.key", "a");
        expectText(pushList, "retList.1.key", "push_agent");
        expectText(pushList, "retList.2.key", "nodejs_push");
        expectText(pushList, "retList.3.key", "nodejs_push_agent");
        cases.add(pushList);

        JsonObject pushListEmpty = row("getPushSourceBeanList-empty", "getPushSourceBeanList");
        add(pushListEmpty, "sources", source("b", "B", "/spider/b", 0, 0, 0));
        expectNum(pushListEmpty, "retList.size()", 0);
        cases.add(pushListEmpty);

        // clearAllSources: cache reset, list clear, home clear.
        JsonObject clearAll = row("clearAllSources", "clearAllSources");
        add(clearAll, "sources", source("k1", "A"));
        add(clearAll, "sources", source("k2", "B"));
        clearAll.addProperty("home", "k1");
        clearAll.addProperty("search", true);
        expectNum(clearAll, "state.sources.size()", 0);
        expectBool(clearAll, "state.homeIsNull", true);
        expectNum(clearAll, "state.searchSize", 0);
        expectBool(clearAll, "state.searchReplaced", true);
        expectNum(clearAll, "state.sourceViewModelCalls", 1);
        cases.add(clearAll);

        // removeSource: guards, hit, missing, home clearing.
        JsonObject removeNull = row("removeSource-null", "removeSource");
        add(removeNull, "sources", source("k1", "A"));
        expectBool(removeNull, "retBool", false);
        expectNum(removeNull, "state.sources.size()", 1);
        expectNum(removeNull, "state.sourceViewModelCalls", 0);
        cases.add(removeNull);

        JsonObject removeEmpty = row("removeSource-empty", "removeSource");
        add(removeEmpty, "sources", source("k1", "A"));
        removeEmpty.addProperty("key", "");
        expectBool(removeEmpty, "retBool", false);
        expectNum(removeEmpty, "state.sources.size()", 1);
        cases.add(removeEmpty);

        JsonObject removeMissing = row("removeSource-missing", "removeSource");
        add(removeMissing, "sources", source("k1", "A"));
        removeMissing.addProperty("key", "nope");
        expectBool(removeMissing, "retBool", false);
        expectNum(removeMissing, "state.sources.size()", 1);
        cases.add(removeMissing);

        JsonObject removeHit = row("removeSource-hit", "removeSource");
        add(removeHit, "sources", source("k1", "A"));
        add(removeHit, "sources", source("k2", "B"));
        removeHit.addProperty("home", "k2");
        removeHit.addProperty("key", "k1");
        removeHit.addProperty("search", true);
        expectBool(removeHit, "retBool", true);
        expectNum(removeHit, "state.sources.size()", 1);
        expectText(removeHit, "state.sources.0", "k2");
        expectText(removeHit, "state.home", "k2");
        expectNum(removeHit, "state.searchSize", 0);
        expectBool(removeHit, "state.searchReplaced", true);
        cases.add(removeHit);

        JsonObject removeHome = row("removeSource-home", "removeSource");
        add(removeHome, "sources", source("k1", "A"));
        add(removeHome, "sources", source("k2", "B"));
        removeHome.addProperty("home", "k1");
        removeHome.addProperty("key", "k1");
        expectBool(removeHome, "retBool", true);
        expectBool(removeHome, "state.homeIsNull", true);
        expectText(removeHome, "state.sources.0", "k2");
        cases.add(removeHome);

        // reorderSources: guards, reorder with leftovers, duplicates, unknowns, no-op.
        JsonObject reorderNull = row("reorderSources-null", "reorderSources");
        add(reorderNull, "sources", source("k1", "A"));
        add(reorderNull, "sources", source("k2", "B"));
        expectBool(reorderNull, "retBool", false);
        expectText(reorderNull, "state.sources.0", "k1");
        cases.add(reorderNull);

        JsonObject reorderEmpty = row("reorderSources-empty", "reorderSources");
        add(reorderEmpty, "sources", source("k1", "A"));
        add(reorderEmpty, "sources", source("k2", "B"));
        reorderEmpty.add("order", array());
        expectBool(reorderEmpty, "retBool", false);
        expectNum(reorderEmpty, "state.sources.size()", 2);
        cases.add(reorderEmpty);

        JsonObject reorderSingle = row("reorderSources-single", "reorderSources");
        add(reorderSingle, "sources", source("k1", "A"));
        reorderSingle.add("order", array("k1"));
        expectBool(reorderSingle, "retBool", false);
        cases.add(reorderSingle);

        JsonObject reorderValid = row("reorderSources-valid", "reorderSources");
        add(reorderValid, "sources", source("k1", "A"));
        add(reorderValid, "sources", source("k2", "B"));
        add(reorderValid, "sources", source("k3", "C"));
        reorderValid.add("order", array("k3", "k1"));
        reorderValid.addProperty("search", true);
        expectBool(reorderValid, "retBool", true);
        expectText(reorderValid, "state.sources.0", "k3");
        expectText(reorderValid, "state.sources.1", "k1");
        expectText(reorderValid, "state.sources.2", "k2");
        expectNum(reorderValid, "state.searchSize", 0);
        expectBool(reorderValid, "state.searchReplaced", true);
        cases.add(reorderValid);

        JsonObject reorderSame = row("reorderSources-same", "reorderSources");
        add(reorderSame, "sources", source("k1", "A"));
        add(reorderSame, "sources", source("k2", "B"));
        reorderSame.add("order", array("k1", "k2"));
        reorderSame.addProperty("search", true);
        expectBool(reorderSame, "retBool", false);
        expectBool(reorderSame, "state.searchReplaced", false);
        expectText(reorderSame, "state.sources.0", "k1");
        cases.add(reorderSame);

        JsonObject reorderUnknown = row("reorderSources-unknown", "reorderSources");
        add(reorderUnknown, "sources", source("k1", "A"));
        add(reorderUnknown, "sources", source("k2", "B"));
        reorderUnknown.add("order", array("x", "k2", "k2"));
        expectBool(reorderUnknown, "retBool", true);
        expectText(reorderUnknown, "state.sources.0", "k2");
        expectText(reorderUnknown, "state.sources.1", "k1");
        cases.add(reorderUnknown);

        JsonObject reorderAllUnknown = row("reorderSources-all-unknown", "reorderSources");
        add(reorderAllUnknown, "sources", source("k1", "A"));
        add(reorderAllUnknown, "sources", source("k2", "B"));
        reorderAllUnknown.add("order", array("x"));
        expectBool(reorderAllUnknown, "retBool", false);
        expectText(reorderAllUnknown, "state.sources.0", "k1");
        cases.add(reorderAllUnknown);

        // setSourceBean: home assignment and Hawk/MD5 bookkeeping.
        JsonObject setNoUrl = row("setSourceBean-no-url", "setSourceBean");
        JsonObject setNoUrlBean = source("k9", "Z");
        setNoUrl.add("bean", setNoUrlBean);
        expectText(setNoUrl, "state.home", "k9");
        expectText(setNoUrl, "hawkCalls.0", "put:home_api");
        expectText(setNoUrl, "hawkCalls.1", "get:api_url");
        expectNum(setNoUrl, "hawkCalls.size()", 2);
        expectText(setNoUrl, "hawkStore.home_api", "k9");
        expectNum(setNoUrl, "md5Calls.size()", 0);
        cases.add(setNoUrl);

        JsonObject setUrl = row("setSourceBean-url", "setSourceBean");
        JsonObject setUrlBean = source("k9", "Z");
        setUrl.add("bean", setUrlBean);
        JsonObject setUrlStore = new JsonObject();
        setUrlStore.addProperty("api_url", "http://api.example/x");
        setUrl.add("hawkStore", setUrlStore);
        expectText(setUrl, "state.home", "k9");
        expectText(setUrl, "hawkCalls.0", "put:home_api");
        expectText(setUrl, "hawkCalls.1", "get:api_url");
        expectNum(setUrl, "hawkCalls.size()", 3);
        expectText(setUrl, "md5Calls.0", "md5:http://api.example/x");
        expectNum(setUrl, "md5Calls.size()", 1);
        cases.add(setUrl);

        JsonObject setEmptyKey = row("setSourceBean-empty-key", "setSourceBean");
        JsonObject setEmptyBean = new JsonObject();
        setEmptyBean.addProperty("name", "no-key");
        setEmptyKey.add("bean", setEmptyBean);
        expectNull(setEmptyKey, "state.home");
        expectText(setEmptyKey, "hawkStore.home_api", "");
        expectNum(setEmptyKey, "hawkCalls.size()", 2);
        cases.add(setEmptyKey);

        // getCurrentProxySource: siteKey, currentPlaySourceKey, home fallback.
        JsonObject proxySite = row("proxy-siteKey", "getCurrentProxySource");
        add(proxySite, "sources", source("k1", "A"));
        add(proxySite, "sources", source("k2", "B"));
        JsonObject proxySiteMap = new JsonObject();
        proxySiteMap.addProperty("siteKey", "k2");
        proxySite.add("map", proxySiteMap);
        expectText(proxySite, "ret.key", "k2");
        expectText(proxySite, "map.siteKey", "k2");
        cases.add(proxySite);

        JsonObject proxyFallback = row("proxy-fallback-home", "getCurrentProxySource");
        add(proxyFallback, "sources", source("k1", "A"));
        add(proxyFallback, "sources", source("k2", "B"));
        proxyFallback.addProperty("home", "k2");
        JsonObject proxyFallbackMap = new JsonObject();
        proxyFallbackMap.addProperty("siteKey", "nope");
        proxyFallback.add("map", proxyFallbackMap);
        expectText(proxyFallback, "ret.key", "k2");
        expectText(proxyFallback, "map.siteKey", "nope");
        cases.add(proxyFallback);

        JsonObject proxyPlay = row("proxy-play-key", "getCurrentProxySource");
        add(proxyPlay, "sources", source("k1", "A"));
        add(proxyPlay, "sources", source("k2", "B"));
        proxyPlay.addProperty("play", "k1");
        proxyPlay.add("map", new JsonObject());
        expectText(proxyPlay, "ret.key", "k1");
        expectText(proxyPlay, "map.siteKey", "k1");
        cases.add(proxyPlay);

        JsonObject proxyNoKeys = row("proxy-no-keys", "getCurrentProxySource");
        add(proxyNoKeys, "sources", source("k1", "A"));
        add(proxyNoKeys, "sources", source("k2", "B"));
        proxyNoKeys.addProperty("home", "k2");
        proxyNoKeys.add("map", new JsonObject());
        expectText(proxyNoKeys, "ret.key", "k2");
        expectNull(proxyNoKeys, "map.siteKey");
        cases.add(proxyNoKeys);

        JsonObject proxyPlayMissing = row("proxy-play-missing", "getCurrentProxySource");
        add(proxyPlayMissing, "sources", source("k1", "A"));
        proxyPlayMissing.addProperty("home", "k1");
        proxyPlayMissing.addProperty("play", "gone");
        proxyPlayMissing.add("map", new JsonObject());
        expectText(proxyPlayMissing, "ret.key", "k1");
        expectText(proxyPlayMissing, "map.siteKey", "gone");
        cases.add(proxyPlayMissing);

        JsonObject proxyEmptySite = row("proxy-empty-siteKey", "getCurrentProxySource");
        add(proxyEmptySite, "sources", source("k1", "A"));
        proxyEmptySite.addProperty("play", "k1");
        JsonObject proxyEmptyMap = new JsonObject();
        proxyEmptyMap.addProperty("siteKey", "");
        proxyEmptySite.add("map", proxyEmptyMap);
        expectText(proxyEmptySite, "ret.key", "k1");
        expectText(proxyEmptySite, "map.siteKey", "k1");
        cases.add(proxyEmptySite);

        JsonObject proxyNoHome = row("proxy-no-home", "getCurrentProxySource");
        add(proxyNoHome, "sources", source("k1", "A"));
        proxyNoHome.add("map", new JsonObject());
        expectNull(proxyNoHome, "ret.key");
        expectBool(proxyNoHome, "retIsEmptyHome", true);
        cases.add(proxyNoHome);

        // isNodeJsSource: /spider/ prefix without a scheme.
        JsonObject nodeNull = row("isNodeJsSource-null", "isNodeJsSource");
        expectBool(nodeNull, "retBool", false);
        cases.add(nodeNull);

        JsonObject nodeEmpty = row("isNodeJsSource-empty", "isNodeJsSource");
        JsonObject nodeEmptyBean = new JsonObject();
        nodeEmpty.add("bean", nodeEmptyBean);
        expectBool(nodeEmpty, "retBool", false);
        cases.add(nodeEmpty);

        JsonObject nodeSpider = row("isNodeJsSource-spider", "isNodeJsSource");
        JsonObject nodeSpiderBean = new JsonObject();
        nodeSpiderBean.addProperty("api", "/spider/abc");
        nodeSpider.add("bean", nodeSpiderBean);
        expectBool(nodeSpider, "retBool", true);
        cases.add(nodeSpider);

        JsonObject nodeSpiderExact = row("isNodeJsSource-spider-exact", "isNodeJsSource");
        JsonObject nodeSpiderExactBean = new JsonObject();
        nodeSpiderExactBean.addProperty("api", "/spider/");
        nodeSpiderExact.add("bean", nodeSpiderExactBean);
        expectBool(nodeSpiderExact, "retBool", true);
        cases.add(nodeSpiderExact);

        JsonObject nodeUrl = row("isNodeJsSource-url", "isNodeJsSource");
        JsonObject nodeUrlBean = new JsonObject();
        nodeUrlBean.addProperty("api", "http://x/spider/a");
        nodeUrl.add("bean", nodeUrlBean);
        expectBool(nodeUrl, "retBool", false);
        cases.add(nodeUrl);

        JsonObject nodeUrlSpider = row("isNodeJsSource-url-spider", "isNodeJsSource");
        JsonObject nodeUrlSpiderBean = new JsonObject();
        nodeUrlSpiderBean.addProperty("api", "/spider/http://x");
        nodeUrlSpider.add("bean", nodeUrlSpiderBean);
        expectBool(nodeUrlSpider, "retBool", false);
        cases.add(nodeUrlSpider);

        JsonObject nodePlain = row("isNodeJsSource-plain", "isNodeJsSource");
        JsonObject nodePlainBean = new JsonObject();
        nodePlainBean.addProperty("api", "https://example.com");
        nodePlain.add("bean", nodePlainBean);
        expectBool(nodePlain, "retBool", false);
        cases.add(nodePlain);

        JsonObject nodeSpace = row("isNodeJsSource-leading-space", "isNodeJsSource");
        JsonObject nodeSpaceBean = new JsonObject();
        nodeSpaceBean.addProperty("api", " /spider/a");
        nodeSpace.add("bean", nodeSpaceBean);
        expectBool(nodeSpace, "retBool", false);
        cases.add(nodeSpace);

        return cases;
    }
}
