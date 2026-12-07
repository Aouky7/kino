import android.content.Context;
import android.os.Build;
import com.github.tvbox.osc.mobile.extension.MobileExtensions;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.Validated;
import com.github.tvbox.osc.mobile.plugins.manager.PluginGroup;
import com.github.tvbox.osc.mobile.plugins.manager.PluginManagerState;
import com.github.tvbox.osc.mobile.plugins.manager.PluginSpec;
import com.koreplay.plugins.open.OpenPlayers;
import com.koreplay.plugins.open.OpenPluginCatalog;
import com.koreplay.plugins.open.OpenPluginLoader;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import javax.json.*;
import org.json.JSONArray;
import org.json.JSONObject;

/** Exercises actual converted DEX; all platform and installer controls are explicit boundaries. */
public final class PluginSystemHarness {
    private static final List<Object> cases = new ArrayList<>();
    private static Path root;
    private static int serial;
    private static final String ABI = "arm64-v8a";
    private static final String INSTALLER_ERROR = "java.lang.IllegalArgumentException";

    private static Map<String,Object> map(Object... items) {
        Map<String,Object> result = new LinkedHashMap<>();
        for (int i = 0; i < items.length; i += 2) result.put((String)items[i], items[i+1]);
        return result;
    }
    private static List<Object> list(Object... items) { return Arrays.asList(items); }
    private static void record(String name, Object actual, Object expected) {
        cases.add(map("name", name, "actual", value(actual), "expected", value(expected)));
    }
    private static JSONObject object(String text) throws Exception { return new JSONObject(text); }
    private static JSONObject plugin(String id) throws Exception {
        return object("{\"pluginId\":\"" + id + "\",\"abis\":[\"" + ABI + "\"],\"files\":[]}");
    }
    private static JSONArray array(Object... values) {
        JSONArray result = new JSONArray();
        for (Object value : values) result.put(value);
        return result;
    }
    private static Path fresh() throws Exception {
        Path path = root.resolve("fixture-" + (++serial));
        Files.createDirectory(path);
        return path;
    }
    private static void resetLoader() {
        PluginPackageInstaller.packages.clear();
        PluginPackageInstaller.errors.clear();
        PluginPackageInstaller.calls.clear();
        android.os.Process.bit64 = true;
        Build.SUPPORTED_64_BIT_ABIS = new String[]{ABI};
        Build.SUPPORTED_32_BIT_ABIS = new String[]{"armeabi-v7a"};
    }
    private static File register(Path dir, String fileId, JSONObject manifest, String abi) throws Exception {
        Path file = dir.resolve("plugins/" + fileId + "-" + abi + ".koreplugin");
        Files.createDirectories(file.getParent());
        Files.write(file, new byte[]{1});
        PluginPackageInstaller.packages.put(file.getFileName().toString(), new Validated(manifest,
                new byte[]{1,2}, new byte[]{3,4}, new byte[]{5,6}));
        return file.toFile();
    }
    private static void reject(Path dir, String id, Throwable error) throws Exception {
        File file = register(dir, id, plugin(id), ABI);
        PluginPackageInstaller.errors.put(file.getName(), error);
    }
    private static JSONObject member(String path, String hash, long size) throws Exception {
        return new JSONObject().put("path", path).put("sha256", hash).put("size", size);
    }
    private static Map<String,Object> scan(Path path) {
        Map<String,JSONObject> manifests = new LinkedHashMap<>();
        Map<String,byte[]> keys = new LinkedHashMap<>(), raw = new LinkedHashMap<>(), signatures = new LinkedHashMap<>();
        Map<String,File> files = new LinkedHashMap<>();
        Set<String> extensions = new TreeSet<>();
        Map<String,String> failures = new TreeMap<>();
        OpenPluginLoader.scan(new Context(path.toFile()), ABI, manifests, keys, raw, signatures, files, extensions, failures);
        boolean values = manifests.keySet().equals(keys.keySet()) && manifests.keySet().equals(raw.keySet())
                && manifests.keySet().equals(signatures.keySet()) && manifests.keySet().equals(files.keySet());
        for (String id : manifests.keySet()) {
            Validated expected = PluginPackageInstaller.packages.get(id + "-" + ABI + ".koreplugin");
            values &= expected != null && manifests.get(id) == expected.getManifest()
                    && keys.get(id) == expected.getPayloadKey() && raw.get(id) == expected.getManifestBytes()
                    && signatures.get(id) == expected.getSignature()
                    && files.get(id).equals(path.resolve("plugins/" + id + "-" + ABI + ".koreplugin").toFile());
        }
        return map("ids", new ArrayList<>(manifests.keySet()), "extensions", new ArrayList<>(extensions),
                "failures", failures, "calls", new ArrayList<>(PluginPackageInstaller.calls), "forwardedIdentity", values);
    }
    private static Map<String,Object> scanned(List<?> ids, List<?> extensions, Map<?,?> failures, List<?> calls) {
        return map("ids", ids, "extensions", extensions, "failures", failures, "calls", calls, "forwardedIdentity", true);
    }
    private interface Action { void run() throws Exception; }
    private static Object outcome(Action action) {
        try { action.run(); return "accepted"; }
        catch (Exception | LinkageError error) { return map("exception", error.getClass().getName(), "message", error.getMessage()); }
    }
    private static Object error(String message) { return map("exception", INSTALLER_ERROR, "message", message); }

    private static void loaderApi() throws Exception {
        JSONObject system = object("{\"categoryApis\":{\"ui\":1,\"runtime\":1,\"player\":1,\"extension\":1},\"extensionApi\":1,\"apis\":{\"legacy\":1}}");
        for (String category : new String[]{"ui","runtime","player","extension"}) {
            JSONObject value = plugin("alpha").put("category", category).put("compatibility", object("{\"pluginApi\":1}"));
            OpenPlayers.registrations = 0;
            record("api-category-" + category, list(outcome(() -> OpenPluginLoader.checkApi(value, system)), OpenPlayers.registrations),
                    list("accepted", category.equals("player") ? 1 : 0));
        }
        JSONObject valid = plugin("alpha").put("category","runtime").put("compatibility",object("{\"pluginApi\":1}"));
        Object[][] changes = {
            {"invalid-id", "pluginId", "Alpha", "插件编号无效"},
            {"nonstring-category", "category", 7, "不支持的插件分类"},
            {"unknown-category", "category", "game", "不支持的插件分类"},
            {"fractional-order", "displayOrder", 1.5, "displayOrder 必须为整数"},
            {"overflow-order", "displayOrder", 2147483648L, "displayOrder 超出范围"},
            {"requires-not-array", "requires", "alpha", "插件依赖清单无效"},
            {"requires-invalid-id", "requires", array("BAD"), "插件依赖编号无效"},
        };
        for (Object[] change : changes) {
            Object previous = valid.opt((String)change[1]);
            valid.put((String)change[1], change[2]);
            record("api-" + change[0], outcome(() -> OpenPluginLoader.checkApi(valid, system)), error((String)change[3]));
            if (previous == null) valid.remove((String)change[1]); else valid.put((String)change[1], previous);
        }
        valid.put("displayOrder", Integer.MIN_VALUE).put("requires", array("host","alpha"));
        record("api-valid-order-and-requires", outcome(() -> OpenPluginLoader.checkApi(valid, system)), "accepted");
        valid.put("compatibility",object("{\"pluginApi\":2}"));
        record("api-version-mismatch",outcome(() -> OpenPluginLoader.checkApi(valid, system)), error("此插件分类接口版本不受本体支持"));
        JSONObject legacy = plugin("legacy").put("compatibility",object("{\"pluginApi\":1}"));
        record("api-legacy-host-map",outcome(() -> OpenPluginLoader.checkApi(legacy, system)),"accepted");
        legacy.put("kind","extension");
        record("api-legacy-extension",outcome(() -> OpenPluginLoader.checkApi(legacy, system)),"accepted");
        legacy.put("pluginId","has-hyphen");
        record("api-extension-entry-id",outcome(() -> OpenPluginLoader.checkApi(legacy, system)),error("扩展入口编号无效"));
        JSONObject player = plugin("mpv").put("category","runtime").put("compatibility",object("{\"pluginApi\":1}"))
                .put("registrationError",true);
        record("api-builtin-player-delegation",outcome(() -> OpenPluginLoader.checkApi(player, system)),error("fixture registration rejected"));
    }

    private static void loaderDiscovery() throws Exception {
        resetLoader();
        record("scan-no-directory",scan(fresh()),scanned(list(),list(),map(),list()));
        resetLoader();
        Path mixed = fresh();
        register(mixed,"zeta",plugin("zeta").put("kind","extension"),ABI);
        register(mixed,"alpha",plugin("alpha").put("category","extension"),ABI);
        register(mixed,"UPPER",plugin("UPPER"),ABI);
        register(mixed,"wrongabi",plugin("wrongabi"),"armeabi-v7a");
        Files.createDirectory(mixed.resolve("plugins/directory-" + ABI + ".koreplugin"));
        reject(mixed,"broken",new IllegalArgumentException("fixture validation failed"));
        reject(mixed,"linkage",new NoClassDefFoundError());
        record("scan-filter-sort-isolate-and-forward",scan(mixed),scanned(list("alpha","zeta"),list("zeta"),
                map("broken","fixture validation failed","linkage","NoClassDefFoundError"),
                list("alpha-"+ABI+".koreplugin","broken-"+ABI+".koreplugin","linkage-"+ABI+".koreplugin","zeta-"+ABI+".koreplugin")));
        resetLoader();
        Path mismatch = fresh();
        register(mismatch,"identity",plugin("different"),ABI);
        register(mismatch,"manyabis",plugin("manyabis").put("abis",array(ABI,"armeabi-v7a")),ABI);
        register(mismatch,"badabi",plugin("badabi").put("abis",array("armeabi-v7a")),ABI);
        record("scan-identity-and-abi-binding",scan(mismatch),scanned(list(),list(),map("identity","已安装插件身份不匹配",
                "manyabis","已安装插件身份不匹配","badabi","已安装插件身份不匹配"),
                list("badabi-"+ABI+".koreplugin","identity-"+ABI+".koreplugin","manyabis-"+ABI+".koreplugin")));
        for (boolean conflict : new boolean[]{false,true}) {
            resetLoader(); Path nativeRoot = fresh();
            for (String id : new String[]{"alpha","beta","gamma"}) {
                String hash = conflict && id.equals("beta") ? "different" : "same";
                register(nativeRoot,id,plugin(id).put("files",array(member("lib/"+ABI+"/shared.so",hash,10))),ABI);
            }
            record("scan-native-" + (conflict ? "all-conflicting-owners" : "identical-shared"),scan(nativeRoot),
                    scanned(conflict ? list() : list("alpha","beta","gamma"),list(),
                            conflict ? map("alpha","原生库内容冲突：shared.so","beta","原生库内容冲突：shared.so","gamma","原生库内容冲突：shared.so") : map(),
                            list("alpha-"+ABI+".koreplugin","beta-"+ABI+".koreplugin","gamma-"+ABI+".koreplugin")));
        }
        resetLoader(); Path malformed = fresh();
        register(malformed,"broken",plugin("broken").put("files",array(new JSONObject())),ABI);
        register(malformed,"unrelated",plugin("unrelated").put("files",array(member("lib/other/shared.so","different",12))),ABI);
        record("scan-member-error-isolated",scan(malformed),scanned(list("unrelated"),list(),map("broken","path"),
                list("broken-"+ABI+".koreplugin","unrelated-"+ABI+".koreplugin")));
        resetLoader(); Path sizes = fresh();
        register(sizes,"alpha",plugin("alpha").put("files",array(member("lib/"+ABI+"/shared.so","same",10))),ABI);
        register(sizes,"beta",plugin("beta").put("files",array(member("lib/"+ABI+"/shared.so","same",11))),ABI);
        record("scan-native-size-is-content",scan(sizes),scanned(list(),list(),map("alpha","原生库内容冲突：shared.so",
                "beta","原生库内容冲突：shared.so"),list("alpha-"+ABI+".koreplugin","beta-"+ABI+".koreplugin")));
        resetLoader(); Path installed = fresh();
        register(installed,"alpha",plugin("alpha"),ABI);
        register(installed,"beta",plugin("beta").put("abis",array("armeabi-v7a")),"armeabi-v7a");
        record("installed-64bit",new ArrayList<>(OpenPluginLoader.installedManifests(new Context(installed.toFile())).keySet()),list("alpha"));
        android.os.Process.bit64 = false;
        record("installed-32bit",new ArrayList<>(OpenPluginLoader.installedManifests(new Context(installed.toFile())).keySet()),list("beta"));
        Build.SUPPORTED_32_BIT_ABIS = new String[0];
        PluginPackageInstaller.calls.clear();
        record("installed-empty-abi",list(OpenPluginLoader.installedManifests(new Context(installed.toFile())).size(),
                PluginPackageInstaller.calls.size()),list(0,0));
    }

    private static void loaderPrune() throws Exception {
        Map<String,JSONObject> manifests = new LinkedHashMap<>();
        manifests.put("second",plugin("second").put("requires",array("first")));
        manifests.put("first",plugin("first").put("requires",array("absent")));
        manifests.put("optional",plugin("optional").put("compatibility",object("{\"imports\":{\"absent\":\"ignored\"}}")));
        manifests.put("hostonly",plugin("hostonly").put("requires",array("host")));
        Map<String,String> errors = new TreeMap<>();
        OpenPluginLoader.prune(manifests,errors);
        record("prune-fixed-point-and-optional-imports",map("ids",new ArrayList<>(manifests.keySet()),"failures",errors),
                map("ids",list("optional","hostonly"),"failures",map("first","需要先安装 absent 插件","second","需要先安装 first 插件")));
        manifests.clear(); errors.clear();
        manifests.put("a",plugin("a").put("requires",array("b")));
        manifests.put("b",plugin("b").put("requires",array("a")));
        manifests.put("self",plugin("self").put("requires",array("self")));
        manifests.put("wrongtype",plugin("wrongtype").put("requires","ignored by prune"));
        OpenPluginLoader.prune(manifests,errors);
        record("prune-present-cycle-self-and-nonarray",map("ids",new ArrayList<>(manifests.keySet()),"failures",errors),
                map("ids",list("a","b","self","wrongtype"),"failures",map()));
    }

    private static InstalledPlugin model(String id, String version, boolean extension, String title, String description, File file) {
        return new InstalledPlugin(id,ABI,version,file,extension,title,description);
    }
    private static File archive(Path dir, String filename, String metadata) throws Exception {
        File file = dir.resolve(filename + ".koreplugin").toFile();
        try (ZipOutputStream out = new ZipOutputStream(new FileOutputStream(file))) {
            ZipEntry entry = new ZipEntry(metadata == null ? "other" : "plugin.json");
            byte[] bytes = (metadata == null ? "missing" : metadata).getBytes(StandardCharsets.UTF_8);
            CRC32 crc = new CRC32(); crc.update(bytes);
            entry.setMethod(ZipEntry.STORED); entry.setSize(bytes.length); entry.setCrc(crc.getValue());
            entry.setTime(0);
            out.putNextEntry(entry);
            out.write(bytes);
            out.closeEntry();
        }
        return file;
    }
    private static InstalledPlugin catalogPlugin(Path dir, String id, String metadata) throws Exception {
        return model(id,"1",false,id,"fallback",archive(dir,id,metadata));
    }
    private static PluginManagerState state(List<InstalledPlugin> installed, Map<String,String> errors, boolean loading) {
        return new PluginManagerState(installed,errors,loading);
    }
    private static Object groupRows(List<PluginGroup> groups) {
        List<Object> result = new ArrayList<>();
        for (PluginGroup group : groups) {
            List<Object> items = new ArrayList<>();
            for (PluginSpec spec : group.getPlugins()) items.add(list(spec.getId(),spec.getDescription(),spec.getIcon().label));
            result.add(list(group.getTitle(),group.getHint(),items));
        }
        return result;
    }
    private static Object specIds(List<PluginSpec> specs) {
        List<String> ids = new ArrayList<>();
        for (PluginSpec spec : specs) ids.add(spec.getId());
        return ids;
    }
    private static boolean immutable(List<?> value) {
        try { value.clear(); return false; } catch (UnsupportedOperationException expected) { return true; }
    }
    private static void catalog() throws Exception {
        Path dir = fresh();
        List<InstalledPlugin> installed = Arrays.asList(
            catalogPlugin(dir,"mpv","{\"pluginId\":\"mpv\",\"category\":\"player\",\"displayOrder\":30,\"title\":\"MPV\",\"description\":\"third\"}"),
            catalogPlugin(dir,"ui","{\"pluginId\":\"ui\",\"category\":\"ui\",\"description\":\"home\"}"),
            catalogPlugin(dir,"java","{\"pluginId\":\"java\"}"),
            catalogPlugin(dir,"rt","{\"pluginId\":\"rt\",\"category\":\"runtime\",\"displayOrder\":20,\"title\":\"Runtime\",\"description\":\"node\"}"),
            catalogPlugin(dir,"media3","{\"pluginId\":\"media3\",\"category\":\"player\",\"displayOrder\":10}"),
            model("oldext","1",true,"Old","old fallback",archive(dir,"oldext","{\"pluginId\":\"oldext\",\"kind\":\"extension\"}")),
            catalogPlugin(dir,"unknown","{\"pluginId\":\"unknown\",\"category\":\"game\",\"displayOrder\":1}"));
        Map<String,String> failures = new LinkedHashMap<>();
        failures.put("badfactory","failed"); failures.put("mpv","stale failure");
        PluginManagerState state = state(installed,failures,false);
        List<PluginGroup> groups = OpenPluginCatalog.groups(state);
        record("catalog-group-rank-order-fallback-and-dedup",groupRows(groups),list(
            list("界面","界面插件独立安装",list(list("ui","home","Dashboard"))),
            list("运行环境","按数据源需要安装",list(list("java","fallback","Terminal"),list("rt","node","Terminal"))),
            list("播放引擎","按需安装播放引擎",list(list("media3","fallback","PlayCircle"),list("mpv","third","PlayCircle"))),
            list("扩展功能","安装并重新打开应用后生效",list(list("oldext","old fallback","Extension"))),
            list("其他插件","未分类或加载失败的插件",list(list("unknown","fallback","Extension"),list("badfactory","加载失败的插件","Extension")))));
        record("catalog-spec-order",specIds(OpenPluginCatalog.specs(state)),list("ui","java","rt","media3","mpv","oldext","unknown","badfactory"));
        record("catalog-title-memory",list(OpenPluginCatalog.title("rt"),OpenPluginCatalog.title("java"),OpenPluginCatalog.title("unseen")),list("Runtime","Java","unseen"));
        record("catalog-snapshot-reuse",list(groups == OpenPluginCatalog.groups(state),OpenPluginCatalog.specs(state) == OpenPluginCatalog.specs(state)),list(true,true));
        record("catalog-unmodifiable-collections",list(immutable(groups),immutable(groups.get(0).getPlugins()),immutable(OpenPluginCatalog.specs(state))),list(true,true,true));
        PluginManagerState empty = state(new ArrayList<>(),new LinkedHashMap<>(),false);
        record("catalog-empty",list(OpenPluginCatalog.groups(empty).size(),OpenPluginCatalog.specs(empty).size(),OpenPluginCatalog.needsUi(empty)),list(0,0,true));
        InstalledPlugin addon = catalogPlugin(dir,"addon","{\"pluginId\":\"addon\",\"category\":\"ui\"}");
        record("catalog-needs-root-ui",list(OpenPluginCatalog.needsUi(state),OpenPluginCatalog.needsUi(state(Arrays.asList(addon),new HashMap<>(),false)),
                OpenPluginCatalog.needsUi(state(new ArrayList<>(),new HashMap<>(),true)),
                OpenPluginCatalog.needsUi(state(installed,Collections.singletonMap("ui","broken"),false))),list(false,true,false,true));
        record("catalog-progress-clamps",list(OpenPluginCatalog.progress(0,0),OpenPluginCatalog.progress(5,-1),
                OpenPluginCatalog.progress(-1,4),OpenPluginCatalog.progress(8,4),OpenPluginCatalog.progress(1,4)),list(0,0,0,1,0.25));
        File corrupt = dir.resolve("corrupt.koreplugin").toFile();
        Files.write(corrupt.toPath(),new byte[]{1,2,3});
        InstalledPlugin broken = model("corrupt","1",false,"Fallback title","Fallback description",corrupt);
        record("catalog-corrupt-visible",list(OpenPluginCatalog.category(broken),OpenPluginCatalog.order(broken),OpenPluginCatalog.title("corrupt")),list("other",1000,"Fallback title"));
        InstalledPlugin wrongId = model("python","1",false,"python","fallback",archive(dir,"wrongid","{\"pluginId\":\"other\",\"category\":\"ui\",\"title\":\"wrong\"}"));
        record("catalog-identity-fallback",list(OpenPluginCatalog.category(wrongId),OpenPluginCatalog.order(wrongId),OpenPluginCatalog.title("python")),list("runtime",20,"python"));
        InstalledPlugin noFile = model("node","1",false," "," ",null);
        record("catalog-null-file-fallback",list(OpenPluginCatalog.category(noFile),OpenPluginCatalog.order(noFile),OpenPluginCatalog.title("node")),list("runtime",30,"node"));
        InstalledPlugin missing = model("ijk","1",false,"ijk","fallback",archive(dir,"missing",null));
        record("catalog-missing-metadata-fallback",list(OpenPluginCatalog.category(missing),OpenPluginCatalog.order(missing)),list("player",20));
        Object[][] orders = {{"integer",-20,-20},{"integral-double",2.0,2},{"fraction",2.5,1000},{"string","2",1000},{"overflow",2147483648L,1000}};
        for (Object[] row : orders) {
            String id = "order" + row[0];
            String text = json(map("pluginId",id,"category","runtime","displayOrder",row[1]));
            InstalledPlugin value = catalogPlugin(dir,id,text);
            record("catalog-order-" + row[0],OpenPluginCatalog.order(value),row[2]);
        }
        catalogCache(dir);
        MobileExtensions.INSTANCE.failures.clear(); OpenPlayers.failures.clear();
        MobileExtensions.INSTANCE.failures.put("extension","extension error");
        OpenPlayers.failures.put("player","underlying detail");
        Map<String,String> combined = OpenPluginCatalog.failures(Collections.singletonMap("existing","existing error"));
        record("catalog-merge-failures",new TreeMap<>(combined),map("existing","existing error","extension","extension error","player","播放器工厂加载失败"));
        OpenPlayers.failures.clear();
        record("catalog-player-recovery",new TreeMap<>(OpenPluginCatalog.failures(combined)),map("existing","existing error","extension","extension error"));
        OpenPlayers.failures.put("player","again"); OpenPluginCatalog.failures(combined); OpenPlayers.failures.clear();
        combined.put("player","new unrelated error");
        record("catalog-recovery-preserves-other-error",new TreeMap<>(OpenPluginCatalog.failures(combined)),
                map("existing","existing error","extension","extension error","player","new unrelated error"));
    }

    private static void catalogCache(Path dir) throws Exception {
        File file = archive(dir,"cache","{\"pluginId\":\"cache\",\"category\":\"runtime\",\"title\":\"First\"}");
        InstalledPlugin original = model("cache","1",false,"fallback","fallback",file);
        OpenPluginCatalog.remember(Arrays.asList(original));
        long length = file.length(), modified = file.lastModified();
        archive(dir,"cache","{\"pluginId\":\"cache\",\"category\":\"runtime\",\"title\":\"Other\"}");
        if (file.length() != length || !file.setLastModified(modified)) throw new AssertionError("same-stamp fixture setup failed");
        record("catalog-same-stat-cache-hit",list(OpenPluginCatalog.title("cache"),OpenPluginCatalog.category(original),OpenPluginCatalog.title("cache")),list("First","runtime","First"));
        OpenPluginCatalog.remember(Arrays.asList(original));
        record("catalog-remember-invalidates-same-stat",OpenPluginCatalog.title("cache"),"Other");
        archive(dir,"cache","{\"pluginId\":\"cache\",\"category\":\"player\",\"title\":\"Version changed\"}");
        record("catalog-file-change-invalidates",OpenPluginCatalog.category(original),"player");
        length = file.length(); modified = file.lastModified();
        archive(dir,"cache","{\"pluginId\":\"cache\",\"category\":\"player\",\"title\":\"Version updated\"}");
        if (file.length() != length || !file.setLastModified(modified)) throw new AssertionError("version fixture setup failed");
        InstalledPlugin newVersion = model("cache","2",false,"fallback","fallback",file);
        record("catalog-version-invalidates-same-stat",list(OpenPluginCatalog.category(newVersion),OpenPluginCatalog.title("cache")),list("player","Version updated"));
        List<InstalledPlugin> values = new ArrayList<>(Arrays.asList(newVersion));
        Map<String,String> errors = new LinkedHashMap<>();
        PluginManagerState same = state(values,errors,false);
        List<PluginGroup> first = OpenPluginCatalog.groups(same);
        OpenPluginCatalog.remember(values);
        record("catalog-remember-invalidates-snapshot",first != OpenPluginCatalog.groups(same),true);
        PluginManagerState changed = state(new ArrayList<>(values),errors,false);
        List<PluginGroup> second = OpenPluginCatalog.groups(same);
        record("catalog-new-list-invalidates-snapshot",second != OpenPluginCatalog.groups(changed),true);
    }

    private static JsonValue value(Object object) {
        if (object instanceof JsonValue) return (JsonValue)object;
        if (object == null) return JsonValue.NULL;
        if (object instanceof Boolean) return (Boolean)object ? JsonValue.TRUE : JsonValue.FALSE;
        if (object instanceof String) return Json.createArrayBuilder().add((String)object).build().get(0);
        if (object instanceof Number) return Json.createArrayBuilder().add(new java.math.BigDecimal(object.toString())).build().get(0);
        if (object instanceof Map) {
            JsonObjectBuilder builder = Json.createObjectBuilder();
            for (Object item : ((Map<?,?>)object).entrySet()) {
                Map.Entry<?,?> entry = (Map.Entry<?,?>)item;
                builder.add((String)entry.getKey(),value(entry.getValue()));
            }
            return builder.build();
        }
        if (object instanceof Iterable) {
            JsonArrayBuilder builder = Json.createArrayBuilder();
            for (Object item : (Iterable<?>)object) builder.add(value(item));
            return builder.build();
        }
        throw new AssertionError("unsupported observation: " + object.getClass());
    }
    private static String json(Object object) { return value(object).toString(); }
    public static void main(String[] args) throws Exception {
        root = Paths.get(args[0]);
        File jar = new File(args[2]).getCanonicalFile();
        Map<String,String> origins = new LinkedHashMap<>();
        for (String name : new String[]{"OpenPluginLoader","OpenPluginCatalog","OpenPluginCatalog$1","OpenPluginCatalog$Cached","OpenPluginCatalog$Entry"}) {
            Class<?> type = Class.forName("com.koreplay.plugins.open." + name);
            File origin = new File(type.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();
            if (!jar.equals(origin)) throw new AssertionError("target class shadowed: " + name + " at " + origin);
            origins.put(name,origin.toString());
        }
        loaderApi(); loaderDiscovery(); loaderPrune(); catalog();
        Files.write(Paths.get(args[1]),json(map("targetOriginsVerified",true,"origins",origins,"cases",cases)).getBytes(StandardCharsets.UTF_8));
        System.out.println("PLUGIN_SYSTEM_JVM_PASS cases=" + cases.size());
    }
}
