// B5a harness: replay the host ApiConfig config-text parsing methods against one host JAR.
//
// ApiConfig is loaded from the side JAR passed on the command line, and that origin is
// proven before a single case runs.  The helpers the batch calls (AES, DefaultConfig,
// HistoryHelper, RegexUtils, ControlManager, MediaUriResolver, android.util.Base64) are
// deterministic doubles compiled into the harness class directory, so they shadow the
// core and library JARs there and record every call; the core and library origins are
// proven through the pinned JARs themselves.  Gson comes from the pinned library JAR.
// The fixtures are frozen inside this file, so the reference and the candidate DEX are
// judged by the same contract, and the Python gate additionally requires every
// observation to be byte-identical between the two builds.  Nothing here runs Android,
// a network, a player or any plugin code.
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.player.MediaUriResolver;
import com.github.tvbox.osc.server.ControlManager;
import com.github.tvbox.osc.util.AES;
import com.github.tvbox.osc.util.AdBlocker;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.HistoryHelper;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.util.RegexUtils;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import java.io.Closeable;
import java.io.IOException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class ApiConfigConfigHarness {
    private static final String EXPECTATIONS =
            "{\"FindResult-2423\": {\"aesCalls\": [\"isJson:24232324414141414141414141414141414141\", \"toBytes:242323244141414141" +
            "41414141414141414141\", \"rightPadding::0:16\", \"rightPadding:aaaaaaaaaaaaa:0:16\", \"CBC:4141:0000000000000000:aaa" +
            "aaaaaaaaaa000\"], \"base64Calls\": [], \"regexCalls\": [\"getPattern:[A-Za-z0-9]{8}\\\\*\\\\*\"], \"ret\": \"cbc(00000000000" +
            "00000|aaaaaaaaaaaaa000)4141\"}, \"FindResult-base64\": {\"aesCalls\": [\"isJson:ABCD1234**aGVsbG8=\"], \"base64Calls\":" +
            " [\"decode:aGVsbG8=\"], \"regexCalls\": [\"getPattern:[A-Za-z0-9]{8}\\\\*\\\\*\"], \"ret\": \"hello\"}, \"FindResult-json\": {" +
            "\"aesCalls\": [\"isJson:{\\\"a\\\":1}\"], \"base64Calls\": [], \"regexCalls\": [], \"ret\": \"{\\\"a\\\":1}\"}, \"FindResult-plain-" +
            "no-key\": {\"aesCalls\": [\"isJson:  hello  \"], \"base64Calls\": [], \"regexCalls\": [\"getPattern:[A-Za-z0-9]{8}\\\\*\\\\*" +
            "\"], \"ret\": \"hello\"}, \"FindResult-plain-with-key\": {\"aesCalls\": [\"isJson:hello world\", \"isJson:hello world\", \"E" +
            "CB:hello world:secret\"], \"base64Calls\": [], \"regexCalls\": [\"getPattern:[A-Za-z0-9]{8}\\\\*\\\\*\"], \"ret\": \"ecb(sec" +
            "ret)hello world\"}, \"clanContentFix-both\": {\"controlCalls\": [], \"ret\": \"{\\\"a\\\":\\\"http://h/file/x\\\",\\\"b\\\":\\\"http" +
            "://h/file/y\\\"}\"}, \"clanContentFix-plain\": {\"controlCalls\": [], \"ret\": \"no refs\"}, \"clanToAddress-deep\": {\"cont" +
            "rolCalls\": [], \"ret\": \"http://h/file/x/y/z\"}, \"clanToAddress-host\": {\"controlCalls\": [], \"ret\": \"http://1.2.3." +
            "4:99/file/a/b.json\"}, \"clanToAddress-localhost\": {\"controlCalls\": [\"get\", \"getAddress:true\"], \"ret\": \"http://1" +
            "27.0.0.1:9978/file/a/b.json\"}, \"clearApiLines-empty\": {\"hawkCalls\": [\"put:live_group_list\", \"get:ijk_codec\", \"" +
            "get:api_line_list\"], \"hawkStore\": {\"live_group_list\": \"[]\"}, \"historyCalls\": []}, \"clearApiLines-matched\": {\"h" +
            "awkCalls\": [\"put:live_group_list\", \"get:ijk_codec\", \"get:api_line_list\"], \"hawkStore\": {\"api_line_list\": [\"A\\t" +
            "http://a/api.json\", \"B\\thttp://b/api.json\"], \"live_group_list\": \"[]\"}, \"historyCalls\": [\"getApiLineUrl:A\\thttp" +
            "://a/api.json\"]}, \"clearApiLines-unmatched\": {\"hawkCalls\": [\"put:live_group_list\", \"get:ijk_codec\", \"get:api_l" +
            "ine_list\", \"put:api_line_list\", \"put:api_line_source\"], \"hawkStore\": {\"api_line_list\": [], \"api_line_source\": " +
            "\"\", \"live_group_list\": \"[]\"}, \"historyCalls\": [\"getApiLineUrl:A\\thttp://a/api.json\", \"getApiLineUrl:B\\thttp://" +
            "b/api.json\", \"clearApiLineList\"]}, \"closeQuietly-null\": {\"closeCalls\": []}, \"closeQuietly-ok\": {\"closeCalls\": " +
            "[\"close\"]}, \"closeQuietly-throws\": {\"closeCalls\": []}, \"configUrl-bare\": {\"controlCalls\": [], \"ret\": \"http://x" +
            "/api.json\", \"tempKey\": null}, \"configUrl-clan-local\": {\"controlCalls\": [\"get\", \"getAddress:true\"], \"ret\": \"htt" +
            "p://127.0.0.1:9978/file/x.json\", \"tempKey\": null}, \"configUrl-file\": {\"controlCalls\": [\"get\", \"getAddress:true" +
            "\"], \"ret\": \"http://127.0.0.1:9978/file/y/z.json\", \"tempKey\": null}, \"configUrl-http\": {\"controlCalls\": [], \"re" +
            "t\": \"http://x/api.json\", \"tempKey\": null}, \"configUrl-pk-bare\": {\"controlCalls\": [], \"ret\": \"http://plain/path" +
            "\", \"tempKey\": \"K3\"}, \"configUrl-pk-clan\": {\"controlCalls\": [\"get\", \"getAddress:true\"], \"ret\": \"http://127.0.0." +
            "1:9978/file/x.json\", \"tempKey\": \"K2\"}, \"configUrl-pk-http\": {\"controlCalls\": [], \"ret\": \"http://x/api.json\", \"" +
            "tempKey\": \"KEY1\"}, \"extractQuotedAttr-empty\": {\"ret\": \"\"}, \"extractQuotedAttr-missing\": {\"ret\": \"\"}, \"extractQ" +
            "uotedAttr-name\": {\"ret\": \"X\"}, \"extractQuotedAttr-open\": {\"ret\": \"\"}, \"extractQuotedAttr-url\": {\"ret\": \"Y\"}, \"" +
            "fixContentPath-absolute\": {\"controlCalls\": [], \"resolveCalls\": [\"resolve:http://h/cfg.js:../\", \"resolved:http:" +
            "//\", \"resolve:http://h/cfg.js:./\", \"resolved:http://h/\"], \"ret\": \"a:\\\"http://x\\\"\"}, \"fixContentPath-relative\":" +
            " {\"controlCalls\": [\"get\", \"getAddress:true\"], \"resolveCalls\": [\"resolve:http://127.0.0.1:9978/file//sdcard/cfg" +
            ".js:../\", \"resolved:http://127.0.0.1:9978/file//\", \"resolve:http://127.0.0.1:9978/file//sdcard/cfg.js:./\", \"re" +
            "solved:http://127.0.0.1:9978/file//sdcard/\"], \"ret\": \"a:\\\"http://127.0.0.1:9978/file//x\\\" b:\\\"http://127.0.0.1" +
            ":9978/file//sdcard/y\\\"\"}, \"fixContentPath-untouched\": {\"controlCalls\": [], \"resolveCalls\": [], \"ret\": \"a:./x\"}" +
            ", \"jarLoadWarning-plain\": {\"callbackCalls\": [\"notice:ignored.jar\", \"success\"], \"logCalls\": [\"i:echo-default-co" +
            "nfig-----------load\", \"i:echo---jar ignored: ignored.jar\"]}, \"parseApiCollection-empty\": {\"defaultConfigCalls\"" +
            ": [], \"historyCalls\": [], \"retList\": []}, \"parseApiCollection-invalid\": {\"defaultConfigCalls\": [], \"historyCal" +
            "ls\": [], \"retList\": []}, \"parseApiCollection-mixed\": {\"defaultConfigCalls\": [\"safeJsonString:name\", \"safeJsonS" +
            "tring:url\", \"safeJsonString:name\", \"safeJsonString:url\", \"safeJsonString:api\", \"safeJsonString:name\", \"safeJso" +
            "nString:url\", \"safeJsonString:api\"], \"historyCalls\": [\"buildApiLine:A:http://a\", \"buildApiLine:B:http://b\", \"b" +
            "uildApiLine::http://c\", \"buildApiLine::42\"], \"retList\": [\"A\\thttp://a\", \"B\\thttp://b\", \"http://c\\thttp://c\", \"" +
            "42\\t42\"]}, \"parseApiCollection-notarray\": {\"defaultConfigCalls\": [], \"historyCalls\": [], \"retList\": []}, \"pars" +
            "eApiCollection-null\": {\"defaultConfigCalls\": [], \"historyCalls\": [], \"retList\": []}, \"parseApiCollection-odd\":" +
            " {\"defaultConfigCalls\": [\"safeJsonString:name\", \"safeJsonString:url\", \"safeJsonString:api\", \"safeJsonString:na" +
            "me\", \"safeJsonString:url\"], \"historyCalls\": [\"buildApiLine::  \"], \"retList\": [\"\\t\"]}, \"parseApiCollection-pref" +
            "ix\": {\"defaultConfigCalls\": [\"safeJsonString:name\", \"safeJsonString:url\"], \"historyCalls\": [\"buildApiLine:A:ht" +
            "tp://a\"], \"retList\": [\"A\\thttp://a\"]}, \"parseApiCollection-sites\": {\"defaultConfigCalls\": [], \"historyCalls\": " +
            "[], \"retList\": []}, \"resetConfigData-full\": {\"hawkCalls\": [\"put:live_group_list\"], \"hawkStore\": {\"live_group_l" +
            "ist\": \"[]\"}, \"historyCalls\": [], \"searchListReplaced\": true, \"state\": {\"configLivesIsNull\": true, \"configLives" +
            "Size\": -1, \"currentPlaySourceKey\": \"\", \"liveChannelGroupListSize\": 0, \"logo\": \"\", \"parseBeanListSize\": 0, \"sea" +
            "rchSourceBeanListSize\": 0, \"sourceBeanListSize\": 0}}, \"switchApiCollection-empty\": {\"hawkCalls\": [\"put:live_gr" +
            "oup_list\", \"get:ijk_codec\"], \"hawkStore\": {\"live_group_list\": \"[]\"}, \"historyCalls\": [], \"ret\": false}, \"switc" +
            "hApiCollection-hit\": {\"hawkCalls\": [\"put:live_group_list\", \"get:ijk_codec\", \"get:api_line_list\", \"put:api_line" +
            "_list\", \"put:api_line_source\", \"put:api_url\", \"put:api_history\", \"get:live_api_url\", \"put:live_api_url\", \"put:" +
            "live_api_history\"], \"hawkStore\": {\"api_history\": \"http://old/api.json\", \"api_line_list\": [\"Old\\thttp://old/api" +
            ".json\", \"N\\thttp://new/api.json\"], \"api_line_source\": \"http://old/api.json\", \"api_url\": \"http://new/api.json\"," +
            " \"live_api_history\": \"http://new/api.json\", \"live_api_url\": \"http://new/api.json\", \"live_group_list\": \"[]\"}, \"" +
            "historyCalls\": [\"buildApiLine:N:http://new/api.json\", \"getApiLineUrl:N\\thttp://new/api.json\", \"mergeApiLines:1" +
            ":1\", \"getApiLineUrl:Old\\thttp://old/api.json\", \"getApiLineUrl:N\\thttp://new/api.json\", \"setApiHistory:http://o" +
            "ld/api.json\", \"setLiveApiHistory:http://new/api.json\"], \"ret\": true}, \"switchApiCollection-live-other\": {\"hawk" +
            "Calls\": [\"put:live_group_list\", \"get:ijk_codec\", \"get:api_line_list\", \"put:api_line_list\", \"put:api_line_sourc" +
            "e\", \"put:api_url\", \"put:api_history\", \"get:live_api_url\"], \"hawkStore\": {\"api_history\": \"http://old/api.json\"," +
            " \"api_line_list\": [\"N\\thttp://new/api.json\"], \"api_line_source\": \"http://old/api.json\", \"api_url\": \"http://new" +
            "/api.json\", \"live_api_url\": \"http://other/api.json\", \"live_group_list\": \"[]\"}, \"historyCalls\": [\"buildApiLine:" +
            "N:http://new/api.json\", \"getApiLineUrl:N\\thttp://new/api.json\", \"mergeApiLines:0:1\", \"getApiLineUrl:N\\thttp://" +
            "new/api.json\", \"setApiHistory:http://old/api.json\"], \"ret\": true}, \"switchApiCollection-same\": {\"hawkCalls\": [" +
            "\"put:live_group_list\", \"get:ijk_codec\"], \"hawkStore\": {\"api_line_list\": [\"Old\\thttp://old/api.json\"], \"live_ap" +
            "i_url\": \"http://old/api.json\", \"live_group_list\": \"[]\"}, \"historyCalls\": [\"buildApiLine:N:http://old/api.json\"" +
            ", \"getApiLineUrl:N\\thttp://old/api.json\"], \"ret\": false}, \"trimJsonObject-both\": {\"ret\": \"}{\"}, \"trimJsonObjec" +
            "t-nested\": {\"ret\": \"{\\\"a\\\":{}}\"}, \"trimJsonObject-null\": {\"ret\": \"\"}, \"trimJsonObject-plain\": {\"ret\": \"abc\"}, " +
            "\"trimJsonObject-prefix\": {\"ret\": \"{\\\"a\\\":1}\"}}";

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
    // A core-plugin class the frozen ApiConfig members reference but the cases never
    // call: it proves the dependency JAR is the one on the classpath.
    private static final String[] CORE_CLASSES = {
            "com.github.tvbox.osc.bean.LiveChannelGroup",
    };
    // Doubles compiled into the harness class directory: they must win over the core
    // JAR and the framework stubs, never resolve into a side JAR.
    private static final String[] SHADOWED_CLASSES = {
            "com.github.tvbox.osc.util.AES",
            "com.github.tvbox.osc.util.DefaultConfig",
            "com.github.tvbox.osc.util.HistoryHelper",
            "com.github.tvbox.osc.util.RegexUtils",
            "com.github.tvbox.osc.server.ControlManager",
            "com.github.tvbox.osc.player.MediaUriResolver",
            "android.util.Base64",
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

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && "--emit-fixtures".equals(args[0])) {
            Files.write(Paths.get(args[1]), fixtures().toString().getBytes(StandardCharsets.UTF_8));
            System.exit(0);
        }
        if (args.length < 6) {
            throw new IllegalArgumentException(
                    "usage: ApiConfigConfigHarness <fixtures.json> <observations.json>"
                            + " <source.jar> <library.jar> <core.jar> <origins.json>");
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
        ClassLoader loader = ApiConfigConfigHarness.class.getClassLoader();
        JsonObject origins = new JsonObject();
        for (String name : TARGET_CLASSES) checkOrigin(name, expectedSource, loader, origins);
        for (String name : LIBRARY_CLASSES) checkOrigin(name, expectedLibrary, loader, origins);
        for (String name : CORE_CLASSES) checkOrigin(name, expectedCore, loader, origins);
        Path harnessHome = codeSource(ApiConfigConfigHarness.class.getName(), loader);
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
        AES.reset();
        Base64calls();
        DefaultConfig.reset();
        HistoryHelper.reset();
        RegexUtils.reset();
        ControlManager.reset();
        MediaUriResolver.reset();
        ApiConfig.instance = null;
    }

    private static void Base64calls() {
        android.util.Base64.reset();
    }

    private static void prefill(JsonObject testCase) {
        if (testCase.has("hawkStore") && testCase.get("hawkStore").isJsonObject()) {
            for (Map.Entry<String, JsonElement> entry
                    : testCase.getAsJsonObject("hawkStore").entrySet()) {
                JsonElement value = entry.getValue();
                Object stored;
                if (value.isJsonNull()) {
                    stored = null;
                } else if (value.isJsonArray()) {
                    ArrayList list = new ArrayList();
                    for (JsonElement item : value.getAsJsonArray()) {
                        list.add(item.isJsonNull() ? null : item.getAsString());
                    }
                    stored = list;
                } else if (value.isJsonPrimitive() && value.getAsJsonPrimitive().isBoolean()) {
                    stored = Boolean.valueOf(value.getAsBoolean());
                } else {
                    stored = value.getAsString();
                }
                Hawk.store.put(entry.getKey(), stored);
            }
        }
    }

    private static void hydrate(ApiConfig cfg, JsonObject testCase) {
        if (testCase.has("sourceBeanList") && testCase.get("sourceBeanList").isJsonArray()) {
            for (JsonElement item : testCase.getAsJsonArray("sourceBeanList")) {
                SourceBean bean = new SourceBean();
                bean.setKey(item.getAsString());
                cfg.sourceBeanList.put(bean.getKey(), bean);
            }
        }
        if (testCase.has("parseBeans") && testCase.get("parseBeans").getAsBoolean()) {
            cfg.parseBeanList.add("parse");
        }
        if (testCase.has("liveChannels") && testCase.get("liveChannels").getAsBoolean()) {
            cfg.liveChannelGroupList.add("live");
        }
        if (testCase.has("configLives") && testCase.get("configLives").getAsBoolean()) {
            cfg.configLives = new JsonArray();
            cfg.configLives.add("stale");
        }
    }

    private static void dispatch(JsonObject testCase, JsonObject observation) throws Exception {
        String entry = string(testCase, "entry");
        resetState();
        prefill(testCase);
        if ("trimJsonObject".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.addProperty("ret", cfg.trimJsonObject(nullable(testCase, "text")));
            return;
        }
        if ("extractQuotedAttr".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.addProperty("ret",
                    cfg.extractQuotedAttr(string(testCase, "text"), string(testCase, "attr")));
            return;
        }
        if ("clanToAddress".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.addProperty("ret", cfg.clanToAddress(string(testCase, "url")));
            observation.add("controlCalls", strings(ControlManager.calls));
            return;
        }
        if ("clanContentFix".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.addProperty("ret",
                    cfg.clanContentFix(string(testCase, "url"), string(testCase, "content")));
            observation.add("controlCalls", strings(ControlManager.calls));
            return;
        }
        if ("fixContentPath".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.addProperty("ret",
                    cfg.fixContentPath(string(testCase, "url"), string(testCase, "content")));
            observation.add("resolveCalls", strings(MediaUriResolver.calls));
            observation.add("controlCalls", strings(ControlManager.calls));
            return;
        }
        if ("configUrl".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.addProperty("ret", cfg.configUrl(string(testCase, "url")));
            observation.addProperty("tempKey", cfg.TempKey);
            observation.add("controlCalls", strings(ControlManager.calls));
            return;
        }
        if ("parseApiCollection".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.add("retList",
                    dumpList(cfg.parseApiCollection(nullable(testCase, "text"))));
            observation.add("defaultConfigCalls", strings(DefaultConfig.calls));
            observation.add("historyCalls", strings(HistoryHelper.calls));
            return;
        }
        if ("FindResult".equals(entry)) {
            String content = nullable(testCase, "text");
            String key = testCase.has("key") && !testCase.get("key").isJsonNull()
                    ? testCase.get("key").getAsString() : null;
            observation.addProperty("ret", ApiConfig.FindResult(content, key));
            observation.add("aesCalls", strings(AES.calls));
            observation.add("regexCalls", strings(RegexUtils.calls));
            observation.add("base64Calls", strings(android.util.Base64.calls));
            return;
        }
        if ("switchApiCollectionIfNeeded".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            observation.addProperty("ret",
                    cfg.switchApiCollectionIfNeeded(string(testCase, "currentUrl"),
                            nullable(testCase, "text")));
            observation.add("hawkCalls", strings(Hawk.calls));
            observation.add("historyCalls", strings(HistoryHelper.calls));
            observation.add("hawkStore", dumpHawkStore());
            return;
        }
        if ("clearApiLinesIfUnmatched".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            cfg.clearApiLinesIfUnmatched(string(testCase, "url"));
            observation.add("hawkCalls", strings(Hawk.calls));
            observation.add("historyCalls", strings(HistoryHelper.calls));
            observation.add("hawkStore", dumpHawkStore());
            return;
        }
        if ("resetConfigData".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            hydrate(cfg, testCase);
            cfg.currentPlaySourceKey = "play-key";
            cfg.logo = "logo.png";
            Object previousSearch = cfg.searchSourceBeanList;
            cfg.searchSourceBeanList.add("cached");
            Hawk.calls.clear();
            HistoryHelper.calls.clear();
            cfg.resetConfigData();
            observation.add("state", dumpState(cfg));
            observation.addProperty("searchListReplaced", cfg.searchSourceBeanList != previousSearch);
            observation.add("hawkCalls", strings(Hawk.calls));
            observation.add("historyCalls", strings(HistoryHelper.calls));
            observation.add("hawkStore", dumpHawkStore());
            return;
        }
        if ("closeQuietly".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            String mode = string(testCase, "mode");
            Closeable stream;
            if ("null".equals(mode)) {
                stream = null;
            } else if ("throws".equals(mode)) {
                stream = new Closeable() {
                    public void close() throws IOException {
                        throw new IOException("boom");
                    }
                };
            } else {
                stream = new RecordingCloseable();
            }
            RecordingCloseable.reset();
            cfg.closeQuietly(stream);
            observation.add("closeCalls", strings(RecordingCloseable.calls));
            return;
        }
        if ("jarLoadWarning".equals(entry)) {
            ApiConfig cfg = new ApiConfig();
            RecordingCallback callback = new RecordingCallback();
            cfg.jarLoadWarning(callback, string(testCase, "message"));
            observation.add("logCalls", strings(LOG.calls));
            observation.add("callbackCalls", strings(callback.calls));
            return;
        }
        throw new IllegalArgumentException("Unknown entry: " + entry);
    }

    // ---- doubles for the harness-owned Closeable/Callback plumbing ----

    private static final class RecordingCloseable implements Closeable {
        static final List<String> calls = new ArrayList<String>();

        static void reset() { calls.clear(); }

        public void close() { calls.add("close"); }
    }

    private static final class RecordingCallback
            implements ApiConfig.LoadConfigCallback {
        final List<String> calls = new ArrayList<String>();
        public void notice(String text) { calls.add("notice:" + text); }
        public void success() { calls.add("success"); }
        public void error(String text) { calls.add("error:" + text); }
    }

    // ---- observation helpers ----

    private static JsonObject dumpState(ApiConfig cfg) {
        JsonObject state = new JsonObject();
        state.addProperty("currentPlaySourceKey", cfg.currentPlaySourceKey);
        state.addProperty("logo", cfg.logo);
        state.addProperty("sourceBeanListSize", cfg.sourceBeanList.size());
        state.addProperty("liveChannelGroupListSize", cfg.liveChannelGroupList.size());
        state.addProperty("parseBeanListSize", cfg.parseBeanList.size());
        state.addProperty("searchSourceBeanListSize", cfg.searchSourceBeanList.size());
        state.addProperty("configLivesIsNull", cfg.configLives == null);
        state.addProperty("configLivesSize", cfg.configLives == null ? -1 : cfg.configLives.size());
        return state;
    }

    private static JsonArray dumpList(List list) {
        JsonArray out = new JsonArray();
        if (list == null) return null;
        for (Object item : list) out.add(item == null ? null : String.valueOf(item));
        return out;
    }

    private static JsonObject dumpHawkStore() {
        JsonObject store = new JsonObject();
        for (Object keyObj : Hawk.store.keySet()) {
            String key = (String) keyObj;
            Object value = Hawk.store.get(key);
            if (value == null) {
                store.add(key, null);
            } else if (value instanceof List) {
                JsonArray list = new JsonArray();
                for (Object item : (List) value) {
                    list.add(item == null ? null : String.valueOf(item));
                }
                store.add(key, list);
            } else {
                store.addProperty(key, String.valueOf(value));
            }
        }
        return store;
    }

    private static JsonArray strings(List<String> values) {
        JsonArray out = new JsonArray();
        for (String value : values) out.add(value);
        return out;
    }

    private static String describe(Throwable failure) {
        Throwable root = failure;
        while (root.getCause() != null && root.getCause() != root) root = root.getCause();
        return failure.getClass().getName() + ": " + failure.getMessage()
                + " (root " + root.getClass().getName() + ": " + root.getMessage() + ")";
    }

    private static String string(JsonObject object, String key) {
        if (!object.has(key) || object.get(key).isJsonNull()) return null;
        return object.get(key).getAsString();
    }

    private static String nullable(JsonObject object, String key) {
        return string(object, key);
    }

    // ---- fixtures ----

    static JsonArray fixtures() {
        JsonArray cases = new JsonArray();
        add(cases, "trimJsonObject-null", "trimJsonObject", "text", null);
        add(cases, "trimJsonObject-plain", "trimJsonObject", "text", "  abc  ");
        add(cases, "trimJsonObject-prefix", "trimJsonObject", "text", "xxx{\"a\":1}yyy");
        add(cases, "trimJsonObject-both", "trimJsonObject", "text", "}{");
        add(cases, "trimJsonObject-nested", "trimJsonObject", "text", "{\"a\":{}}");

        add2(cases, "extractQuotedAttr-name", "extractQuotedAttr", "text", "<a name=\"X\" url=\"Y\"/>",
                "attr", "name");
        add2(cases, "extractQuotedAttr-url", "extractQuotedAttr", "text", "<a name=\"X\" url=\"Y\"/>",
                "attr", "url");
        add2(cases, "extractQuotedAttr-missing", "extractQuotedAttr", "text", "<a/>", "attr", "name");
        add2(cases, "extractQuotedAttr-open", "extractQuotedAttr", "text", "<a name=\"X",
                "attr", "name");
        add2(cases, "extractQuotedAttr-empty", "extractQuotedAttr", "text", "<a name=\"  \" />",
                "attr", "name");

        add(cases, "clanToAddress-localhost", "clanToAddress", "url", "clan://localhost/a/b.json");
        add(cases, "clanToAddress-host", "clanToAddress", "url", "clan://1.2.3.4:99/a/b.json");
        add(cases, "clanToAddress-deep", "clanToAddress", "url", "clan://h/x/y/z");

        add2(cases, "clanContentFix-both", "clanContentFix", "url", "http://h/file/api.json",
                "content", "{\"a\":\"file://x\",\"b\":\"clan://localhost/y\"}");
        add2(cases, "clanContentFix-plain", "clanContentFix", "url", "http://h/file/api.json",
                "content", "no refs");

        add2(cases, "fixContentPath-relative", "fixContentPath", "url", "file:///sdcard/cfg.js",
                "content", "a:\"../x\" b:\"./y\"");
        add2(cases, "fixContentPath-absolute", "fixContentPath", "url", "http://h/cfg.js",
                "content", "a:\"../x\"");
        add2(cases, "fixContentPath-untouched", "fixContentPath", "url", "http://h/cfg.js",
                "content", "a:./x");

        add(cases, "configUrl-http", "configUrl", "url", "http://x/api.json");
        add(cases, "configUrl-bare", "configUrl", "url", "x/api.json");
        add(cases, "configUrl-file", "configUrl", "url", "file://y/z.json");
        add(cases, "configUrl-clan-local", "configUrl", "url", "clan://localhost/x.json");
        add(cases, "configUrl-pk-http", "configUrl", "url", "http://x/api.json;pk;KEY1");
        add(cases, "configUrl-pk-clan", "configUrl", "url", "clan://localhost/x.json;pk;K2");
        add(cases, "configUrl-pk-bare", "configUrl", "url", "plain/path;pk;K3");

        add(cases, "parseApiCollection-mixed", "parseApiCollection", "text",
                "{\"urls\":[{\"name\":\"A\",\"url\":\"http://a\"},"
                + "{\"name\":\"B\",\"api\":\"http://b\"},\"http://c\","
                + "{\"name\":\"D\"},\"\",42]}");
        add(cases, "parseApiCollection-prefix", "parseApiCollection", "text",
                "gg{\"urls\":[{\"name\":\"A\",\"url\":\"http://a\"}]}xx");
        add(cases, "parseApiCollection-sites", "parseApiCollection", "text", "{\"sites\":[],\"urls\":[1]}");
        add(cases, "parseApiCollection-notarray", "parseApiCollection", "text", "{\"urls\":\"x\"}");
        add(cases, "parseApiCollection-invalid", "parseApiCollection", "text", "not json");
        add(cases, "parseApiCollection-empty", "parseApiCollection", "text", "");
        add(cases, "parseApiCollection-null", "parseApiCollection", "text", null);
        add(cases, "parseApiCollection-odd", "parseApiCollection", "text",
                "{\"urls\":[{},null,[1],{\"url\":\"  \"}]}");

        add2(cases, "FindResult-json", "FindResult", "text", "{\"a\":1}", "key", null);
        add2(cases, "FindResult-plain-with-key", "FindResult", "text", "hello world", "key", "secret");
        add2(cases, "FindResult-plain-no-key", "FindResult", "text", "  hello  ", "key", null);
        add2(cases, "FindResult-base64", "FindResult", "text", "ABCD1234**aGVsbG8=", "key", null);
        add2(cases, "FindResult-2423", "FindResult", "text",
                "24232324" + repeat("41", 15), "key", null);

        JsonObject switchCase = new JsonObject();
        switchCase.addProperty("name", "switchApiCollection-hit");
        switchCase.addProperty("entry", "switchApiCollectionIfNeeded");
        switchCase.addProperty("currentUrl", "http://old/api.json");
        switchCase.addProperty("text", "{\"urls\":[{\"name\":\"N\",\"url\":\"http://new/api.json\"}]}");
        JsonObject store = new JsonObject();
        JsonArray stored = new JsonArray();
        stored.add("Old\thttp://old/api.json");
        store.add("api_line_list", stored);
        store.addProperty("live_api_url", "http://old/api.json");
        switchCase.add("hawkStore", store);
        cases.add(switchCase);

        JsonObject switchSame = new JsonObject();
        switchSame.addProperty("name", "switchApiCollection-same");
        switchSame.addProperty("entry", "switchApiCollectionIfNeeded");
        switchSame.addProperty("currentUrl", "http://old/api.json");
        switchSame.addProperty("text", "{\"urls\":[{\"name\":\"N\",\"url\":\"http://old/api.json\"}]}");
        switchSame.add("hawkStore", store.deepCopy());
        cases.add(switchSame);

        JsonObject switchEmpty = new JsonObject();
        switchEmpty.addProperty("name", "switchApiCollection-empty");
        switchEmpty.addProperty("entry", "switchApiCollectionIfNeeded");
        switchEmpty.addProperty("currentUrl", "http://old/api.json");
        switchEmpty.addProperty("text", "{}");
        cases.add(switchEmpty);

        JsonObject switchLive = new JsonObject();
        switchLive.addProperty("name", "switchApiCollection-live-other");
        switchLive.addProperty("entry", "switchApiCollectionIfNeeded");
        switchLive.addProperty("currentUrl", "http://old/api.json");
        switchLive.addProperty("text", "{\"urls\":[{\"name\":\"N\",\"url\":\"http://new/api.json\"}]}");
        JsonObject liveStore = new JsonObject();
        liveStore.add("api_line_list", new JsonArray());
        liveStore.addProperty("live_api_url", "http://other/api.json");
        switchLive.add("hawkStore", liveStore);
        cases.add(switchLive);

        JsonObject clearHit = new JsonObject();
        clearHit.addProperty("name", "clearApiLines-matched");
        clearHit.addProperty("entry", "clearApiLinesIfUnmatched");
        clearHit.addProperty("url", "http://a/api.json");
        JsonObject clearStore = new JsonObject();
        JsonArray lines = new JsonArray();
        lines.add("A\thttp://a/api.json");
        lines.add("B\thttp://b/api.json");
        clearStore.add("api_line_list", lines);
        clearHit.add("hawkStore", clearStore);
        cases.add(clearHit);

        JsonObject clearMiss = new JsonObject();
        clearMiss.addProperty("name", "clearApiLines-unmatched");
        clearMiss.addProperty("entry", "clearApiLinesIfUnmatched");
        clearMiss.addProperty("url", "http://z/api.json");
        clearMiss.add("hawkStore", clearStore.deepCopy());
        cases.add(clearMiss);

        JsonObject clearEmpty = new JsonObject();
        clearEmpty.addProperty("name", "clearApiLines-empty");
        clearEmpty.addProperty("entry", "clearApiLinesIfUnmatched");
        clearEmpty.addProperty("url", "http://z/api.json");
        cases.add(clearEmpty);

        JsonObject reset = new JsonObject();
        reset.addProperty("name", "resetConfigData-full");
        reset.addProperty("entry", "resetConfigData");
        JsonArray beans = new JsonArray();
        beans.add("k1");
        beans.add("k2");
        reset.add("sourceBeanList", beans);
        reset.addProperty("parseBeans", true);
        reset.addProperty("liveChannels", true);
        reset.addProperty("configLives", true);
        cases.add(reset);

        add(cases, "closeQuietly-null", "closeQuietly", "mode", "null");
        add(cases, "closeQuietly-ok", "closeQuietly", "mode", "ok");
        add(cases, "closeQuietly-throws", "closeQuietly", "mode", "throws");

        add(cases, "jarLoadWarning-plain", "jarLoadWarning", "message", "ignored.jar");
        JsonObject expected = JsonParser.parseString(EXPECTATIONS).getAsJsonObject();
        for (JsonElement element : cases) {
            JsonObject row = element.getAsJsonObject();
            JsonElement frozen = expected.get(row.get("name").getAsString());
            if (frozen != null) row.add("expect", frozen);
        }
        return cases;
    }

    private static String repeat(String value, int count) {
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < count; i++) out.append(value);
        return out.toString();
    }

    private static void add(JsonArray cases, String name, String entry, String key, String value) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        if (value == null) row.add(key, null);
        else row.addProperty(key, value);
        JsonObject expect = new JsonObject();
        row.add("expect", expect);
        cases.add(row);
    }

    private static void add2(JsonArray cases, String name, String entry, String key, String value,
                             String key2, String value2) {
        JsonObject row = new JsonObject();
        row.addProperty("name", name);
        row.addProperty("entry", entry);
        if (value == null) row.add(key, null);
        else row.addProperty(key, value);
        if (value2 == null) row.add(key2, null);
        else row.addProperty(key2, value2);
        row.add("expect", new JsonObject());
        cases.add(row);
    }

    // ---- expectations ----

    private static void verifyExpectations(JsonObject testCase, JsonObject observation,
                                           List<String> failures) {
        JsonObject expect = testCase.has("expect") && testCase.get("expect").isJsonObject()
                ? testCase.getAsJsonObject("expect") : new JsonObject();
        for (Map.Entry<String, JsonElement> entry : expect.entrySet()) {
            compare(testCase.get("name").getAsString(), entry.getKey(), entry.getValue(),
                    observation, failures);
        }
    }

    private static void compare(String caseName, String path, JsonElement expected,
                                JsonElement actual, List<String> failures) {
        JsonElement observed = read(actual, path);
        boolean matches;
        if (expected == null || observed == null) {
            matches = expected == observed;
        } else {
            matches = canonical(expected).equals(canonical(observed));
        }
        if (!matches) {
            failures.add(caseName + " " + path + " expected " + expected + " but was " + observed);
        }
    }

    /** Key-order-insensitive rendering: Gson keeps insertion order, the contract does not. */
    private static String canonical(JsonElement value) {
        if (value == null || value.isJsonNull()) return "null";
        if (value.isJsonObject()) {
            List<String> keys = new ArrayList<String>();
            for (Map.Entry<String, JsonElement> entry : value.getAsJsonObject().entrySet()) {
                keys.add(entry.getKey());
            }
            java.util.Collections.sort(keys);
            StringBuilder out = new StringBuilder("{");
            for (int i = 0; i < keys.size(); i++) {
                if (i > 0) out.append(',');
                out.append(new com.google.gson.JsonPrimitive(keys.get(i)).toString());
                out.append(':').append(canonical(value.getAsJsonObject().get(keys.get(i))));
            }
            return out.append('}').toString();
        }
        if (value.isJsonArray()) {
            StringBuilder out = new StringBuilder("[");
            boolean first = true;
            for (JsonElement item : value.getAsJsonArray()) {
                if (!first) out.append(',');
                first = false;
                out.append(canonical(item));
            }
            return out.append(']').toString();
        }
        return value.toString();
    }

    private static JsonElement read(JsonElement value, String path) {
        JsonElement current = value;
        for (String part : path.split("\\.")) {
            if (current == null || !current.isJsonObject()) return null;
            current = current.getAsJsonObject().get(part);
        }
        return current;
    }

    private static Map<String, Object> emptyMap() {
        return new LinkedHashMap<String, Object>();
    }
}