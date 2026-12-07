import android.content.Context;
import android.net.Uri;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.Validated;
import com.github.tvbox.osc.mobile.security.NativeIdentity;
import java.io.*;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;
import javax.json.*;
import org.json.JSONArray;
import org.json.JSONObject;

/** Actual DEX execution with controlled Android/JNI boundaries and real JCA/ZIP/files. */
public final class InstallerHarness {
    private static final PluginPackageInstaller installer = PluginPackageInstaller.INSTANCE;
    private static Path fixtures, root;
    private static final String ABI = "arm64-v8a";
    private static final byte[] OLD = "old target fixture".getBytes(StandardCharsets.UTF_8);
    private static ObservedStream lastStream;
    private static Context lastContext;
    private static Path lastDirectory;

    private static Map<String,Object> map(Object... values) {
        Map<String,Object> result = new LinkedHashMap<>();
        for (int i=0;i<values.length;i+=2) result.put((String)values[i],values[i+1]);
        return result;
    }
    private static List<Object> list(Object... values) { return Arrays.asList(values); }
    private static JSONObject metadata(Path file) throws Exception {
        return new JSONObject(new String(member(file,"plugin.json"),StandardCharsets.UTF_8));
    }
    private static byte[] member(Path file,String name) throws Exception {
        try (ZipFile zip=new ZipFile(file.toFile());InputStream input=zip.getInputStream(zip.getEntry(name))) {
            ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buffer=new byte[8192];int n;
            while((n=input.read(buffer))!=-1)out.write(buffer,0,n);
            return out.toByteArray();
        }
    }
    private static List<Integer> bytes(byte[] values) {
        List<Integer> result=new ArrayList<>();for(byte v:values)result.add(v&255);return result;
    }
    private static String normalized(String text) {
        if(text==null)return null;
        return text.replace(root.toString(),"<run>").replace(fixtures.toString(),"<fixtures>")
                .replaceAll("incoming-[0-9]+\\.koreplugin","incoming-<random>.koreplugin");
    }
    private static final class ObservedStream extends InputStream {
        final ByteArrayInputStream input; final String mode; boolean closed;int reads;long padding,emitted;
        ObservedStream(byte[] data,String mode) {
            input=new ByteArrayInputStream(data);this.mode=mode;
            if(mode.startsWith("limit-"))padding=PluginPackageInstaller.MAX_PACKAGE_SIZE+(mode.equals("limit-plus-one")?1:0)-data.length;
        }
        @Override public int read() throws IOException {byte[] one=new byte[1];return read(one,0,1)<0?-1:one[0]&255;}
        @Override public int read(byte[] data,int offset,int count) throws IOException {
            reads++;if(mode.equals("throw"))throw new IOException("fixture read failure");
            if(padding>0){int n=(int)Math.min(padding,count);Arrays.fill(data,offset,offset+n,(byte)0);padding-=n;emitted+=n;return n;}
            int n=input.read(data,offset,count);if(n>0)emitted+=n;return n;
        }
        @Override public void close() throws IOException {closed=true;if(mode.equals("close-error"))throw new IOException("fixture close failure");}
    }
    private static void reset(JSONObject test,Path directory) throws Exception {
        NativeIdentity.calls.clear();NativeIdentity.verified=!Boolean.FALSE.equals(test.opt("verified"));
        NativeIdentity.keyEnabled=!Boolean.FALSE.equals(test.opt("keyEnabled"));
        NativeIdentity.tokenEnabled=!test.optString("token").isEmpty();
        android.os.Process.bit64=!Boolean.FALSE.equals(test.opt("bit64"));
        android.os.Build.SUPPORTED_64_BIT_ABIS=new String[]{ABI};
        android.os.Build.SUPPORTED_32_BIT_ABIS=new String[]{"armeabi-v7a"};
        android.util.Log.failInfo=false;lastStream=null;
        lastDirectory=directory;
        lastContext=new Context(directory.toFile(),fixtures.resolve("host.apk").toString());
    }
    private static Object validated(JSONObject test,Path input) throws Exception {
        String token=test.optString("token");
        if(!token.isEmpty()) {
            JSONObject m=metadata(input);String id=m.getString("pluginId"),abi=m.getJSONArray("abis").getString(0);
            if(!token.equals("miss"))Files.write(input.getParent().resolve("."+id+"-"+abi+".token"),
                    (token.equals("hit")?"1234":"mismatch").getBytes(StandardCharsets.UTF_8));
        }
        Validated value=PluginPackageInstaller.validate(lastContext,input.toFile());
        return map("id",value.getManifest().getString("pluginId"),"version",value.getManifest().getString("pluginVersion"),
                "key",bytes(value.getPayloadKey()),"rawMatches",Arrays.equals(value.getManifestBytes(),member(input,"plugin.json")),
                "signatureMatches",Arrays.equals(value.getSignature(),member(input,"plugin.sig")));
    }
    private static Object installedModel(InstalledPlugin plugin) throws Exception {
        Field file=InstalledPlugin.class.getDeclaredField("file");file.setAccessible(true);
        Field abi=InstalledPlugin.class.getDeclaredField("abi");abi.setAccessible(true);
        return map("id",plugin.getId(),"abi",abi.get(plugin),"version",plugin.getVersion(),"extension",plugin.getExtension(),
                "title",plugin.getTitle(),"description",plugin.getDescription(),"file",((File)file.get(plugin)).getName());
    }
    private static Object install(JSONObject test,Path input) throws Exception {
        String scenario=test.optString("scenario");
        Path plugins=lastDirectory.resolve("plugins");
        Files.createDirectories(plugins);
        if(scenario.equals("replace")||scenario.equals("post-move")||scenario.equals("pair-reject"))
            Files.write(plugins.resolve("alpha-"+ABI+".koreplugin"),OLD);
        if(scenario.equals("peer")||scenario.equals("pair-reject"))
            Files.copy(fixtures.resolve("beta.koreplugin"),plugins.resolve("beta-"+ABI+".koreplugin"));
        if(scenario.equals("invalid-peer"))Files.write(plugins.resolve("broken-"+ABI+".koreplugin"),new byte[]{1,2,3});
        if(scenario.equals("move-failure")) {
            Path target=plugins.resolve("alpha-"+ABI+".koreplugin");Files.createDirectory(target);Files.write(target.resolve("marker"),OLD);
        }
        String stream=test.optString("stream");
        if(stream.equals("open-error"))lastContext.resolver.error=new IOException("fixture open failure");
        else if(!stream.equals("null")) {
            lastStream=new ObservedStream(Files.readAllBytes(input),stream);lastContext.resolver.stream=lastStream;
        }
        android.util.Log.failInfo=scenario.equals("post-move");
        return installedModel(installer.install(lastContext,Uri.parse("fixture:input")));
    }
    private static Object fileState(Path source) throws Exception {
        Path plugins=lastDirectory.resolve("plugins"),target=plugins.resolve("alpha-"+ABI+".koreplugin");
        int incoming=0;
        if(Files.isDirectory(plugins))try(java.util.stream.Stream<Path> paths=Files.list(plugins)) {
            incoming=(int)paths.filter(p->p.getFileName().toString().startsWith("incoming-")).count();
        }
        boolean present=Files.isRegularFile(target);long size=present?Files.size(target):-1;
        boolean sourceMatches=present&&size==Files.size(source)&&Arrays.equals(Files.readAllBytes(target),Files.readAllBytes(source));
        boolean oldMatches=present&&size==OLD.length&&Arrays.equals(Files.readAllBytes(target),OLD);
        Path marker=target.resolve("marker");
        Map<String,Object> state=map("incomingCount",incoming,"targetPresent",present,
                "targetMatchesSource",sourceMatches,"oldTargetPreserved",oldMatches,
                "targetDirectory",Files.isDirectory(target),"markerPreserved",Files.isRegularFile(marker)&&Arrays.equals(Files.readAllBytes(marker),OLD),
                "resolverCalls",lastContext.resolver.calls,"streamClosed",lastStream!=null&&lastStream.closed);
        if(lastStream!=null&&lastStream.mode.startsWith("limit-")) {
            state.put("targetSize",size);state.put("streamBytes",lastStream.emitted);
        }
        return state;
    }
    private static Object installed() throws Exception {
        Path plugins=lastDirectory.resolve("plugins");Files.createDirectories(plugins);
        Files.copy(fixtures.resolve("beta.koreplugin"),plugins.resolve("beta-"+ABI+".koreplugin"));
        Files.copy(fixtures.resolve("valid.koreplugin"),plugins.resolve("alpha-"+ABI+".koreplugin"));
        Files.copy(fixtures.resolve("valid.koreplugin"),plugins.resolve("wrongname.koreplugin"));
        Files.write(plugins.resolve("broken.koreplugin"),new byte[]{1});
        Files.write(plugins.resolve(".alpha-"+ABI+".token"),new byte[]{1});
        Files.createDirectory(plugins.resolve("directory.koreplugin"));
        List<Object> values=new ArrayList<>();
        for(Object value:installer.installedPlugins(lastContext))values.add(installedModel((InstalledPlugin)value));
        return values;
    }
    private static Object uninstall() throws Exception {
        boolean empty=installer.uninstall(lastContext,"alpha");
        Path plugins=lastDirectory.resolve("plugins");Files.createDirectories(plugins);
        for(String name:new String[]{"alpha-"+ABI+".koreplugin","alpha-other.koreplugin","alphabeta-"+ABI+".koreplugin",".alpha-"+ABI+".token"})
            Files.write(plugins.resolve(name),new byte[]{1});
        Files.createDirectory(plugins.resolve("alpha-directory.koreplugin"));
        boolean removed=installer.uninstall(lastContext,"alpha");
        List<String> remaining=new ArrayList<>();
        try(java.util.stream.Stream<Path> paths=Files.list(plugins)){paths.forEach(p->remaining.add(p.getFileName().toString()));}
        Collections.sort(remaining);
        String invalid;
        try {installer.uninstall(lastContext,"../alpha");invalid="accepted";}catch(IllegalArgumentException e){invalid=e.getMessage();}
        return map("empty",empty,"removed",removed,"remaining",remaining,"invalidId",invalid);
    }
    private static void host(Path file,String text) throws Exception {
        byte[] bytes=text.getBytes(StandardCharsets.UTF_8);CRC32 crc=new CRC32();crc.update(bytes);
        try(ZipOutputStream output=new ZipOutputStream(new FileOutputStream(file.toFile()))) {
            ZipEntry entry=new ZipEntry("assets/koreplay/protection.json");entry.setTime(0);entry.setMethod(ZipEntry.STORED);
            entry.setSize(bytes.length);entry.setCrc(crc.getValue());output.putNextEntry(entry);output.write(bytes);output.closeEntry();
        }
    }
    private static Object cache() throws Exception {
        Field field=PluginPackageInstaller.class.getDeclaredField("cachedCatalog");field.setAccessible(true);field.set(null,null);
        Path file=lastDirectory.resolve("host-a.apk");host(file,"{\"marker\":\"A\"}");
        Context context=new Context(lastDirectory.toFile(),file.toString());
        JSONObject first=installer.hostCatalog(context);first.put("mutable",true);
        boolean identity=first==installer.hostCatalog(context),mutation=Boolean.TRUE.equals(installer.hostCatalog(context).opt("mutable"));
        long length=Files.size(file),time=file.toFile().lastModified();host(file,"{\"marker\":\"B\"}");
        if(Files.size(file)!=length||!file.toFile().setLastModified(time))throw new AssertionError("same-stat setup failed");
        boolean stale=installer.hostCatalog(context)==first&&installer.hostCatalog(context).getString("marker").equals("A");
        if(!file.toFile().setLastModified(time+10000))throw new AssertionError("mtime setup failed");
        JSONObject second=installer.hostCatalog(context);
        Path other=lastDirectory.resolve("host-b.apk");Files.copy(file,other);other.toFile().setLastModified(file.toFile().lastModified());
        JSONObject third=installer.hostCatalog(new Context(lastDirectory.toFile(),other.toString()));
        return map("sameIdentity",identity,"mutationVisible",mutation,"sameStampStale",stale,
                "mtimeReload",second!=first&&second.getString("marker").equals("B"),"pathReload",third!=second);
    }
    private static Object models() throws Exception {
        File file=lastDirectory.resolve("model.koreplugin").toFile();
        InstalledPlugin a=new InstalledPlugin("model",ABI,"1",file,true,"Title","Description");
        InstalledPlugin b=new InstalledPlugin("model",ABI,"1",new File(file.toString()),true,"Title","Description");
        InstalledPlugin changed=new InstalledPlugin("model",ABI,"2",file,true,"Title","Description");
        Field privateFile=InstalledPlugin.class.getDeclaredField("file");privateFile.setAccessible(true);
        JSONObject manifest=new JSONObject();byte[] key={1},raw={2},sig={3};
        Validated v=new Validated(manifest,key,raw,sig);v.getPayloadKey()[0]=9;
        String expected="InstalledPlugin(id=model, abi="+ABI+", version=1, file="+file+", extension=true, title=Title, description=Description)";
        return map("equalsAndHash",a.equals(b)&&a.hashCode()==b.hashCode()&&!a.equals(changed)&&!a.equals("other"),
                "privateFile",Modifier.isPrivate(privateFile.getModifiers())&&privateFile.get(a)==file,
                "getters",a.getId().equals("model")&&a.getVersion().equals("1")&&a.getExtension()&&a.getTitle().equals("Title")&&a.getDescription().equals("Description"),
                "toString",a.toString().equals(expected),"validatedIdentity",v.getManifest()==manifest&&v.getPayloadKey()==key&&v.getManifestBytes()==raw&&v.getSignature()==sig&&key[0]==9,
                "shaAndHex",installer.hex(installer.sha("abc".getBytes(StandardCharsets.UTF_8))).equals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
                "maxPackageSize",PluginPackageInstaller.MAX_PACKAGE_SIZE);
    }
    private static Object execute(JSONObject test,Path input) throws Exception {
        switch(test.getString("op")) {
            case "validate":return validated(test,input);
            case "install":return install(test,input);
            case "installed":return installed();
            case "uninstall":return uninstall();
            case "cache":return cache();
            case "models":return models();
            case "payload":
                lastStream=new ObservedStream(test.getString("data").getBytes(StandardCharsets.UTF_8),test.optString("stream"));
                installer.verifyIncomingPayload$app_mobile(lastStream,test.getLong("size"),test.getString("digest"));
                return map("streamClosed",lastStream.closed);
            default:throw new AssertionError("Unknown operation");
        }
    }
    private static JsonValue value(Object object) {
        if(object==null)return JsonValue.NULL;
        if(object instanceof JsonValue)return (JsonValue)object;
        if(object instanceof Boolean)return (Boolean)object?JsonValue.TRUE:JsonValue.FALSE;
        if(object instanceof String)return Json.createArrayBuilder().add((String)object).build().get(0);
        if(object instanceof Number)return Json.createArrayBuilder().add(new java.math.BigDecimal(object.toString())).build().get(0);
        if(object instanceof Map){JsonObjectBuilder builder=Json.createObjectBuilder();for(Map.Entry<?,?> e:((Map<?,?>)object).entrySet())builder.add((String)e.getKey(),value(e.getValue()));return builder.build();}
        if(object instanceof Iterable){JsonArrayBuilder builder=Json.createArrayBuilder();for(Object item:(Iterable<?>)object)builder.add(value(item));return builder.build();}
        throw new AssertionError(object.getClass());
    }
    public static void main(String[] args) throws Exception {
        fixtures=Paths.get(args[0]);root=Paths.get(args[1]);File jar=new File(args[3]).getCanonicalFile();
        Map<String,String> origins=new LinkedHashMap<>();
        for(String name:new String[]{"PluginPackageInstaller","PluginPackageInstaller$Validated","PluginPackageInstaller$InstalledPlugin"}){
            Class<?> type=Class.forName("com.github.tvbox.osc.mobile.plugins."+name);
            File origin=new File(type.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();
            if(!origin.equals(jar))throw new AssertionError("Target class shadowed: "+name);
            origins.put(name,origin.toString());
        }
        JSONArray tests;
        try(JsonReader reader=Json.createReader(new StringReader(new String(Files.readAllBytes(fixtures.resolve("cases.json")),StandardCharsets.UTF_8)))){
            JsonArray parsed=reader.readArray();tests=new JSONArray();for(JsonValue row:parsed)tests.put(new JSONObject(row.toString()));
        }
        List<Object> results=new ArrayList<>();
        for(int i=0;i<tests.length();i++){
            JSONObject test=tests.getJSONObject(i);Path dir=root.resolve(String.format("case-%03d",i));Files.createDirectory(dir);reset(test,dir);
            Path input=dir.resolve("source.koreplugin");Files.copy(fixtures.resolve(test.getString("file")),input);
            try {
                Map<String,Object> result=map("name",test.getString("name"));
                try{Object observation=execute(test,input);result.put("accepted",true);result.put("result",observation);}
                catch(Throwable error){result.put("accepted",false);result.put("exception",error.getClass().getName());
                    result.put("message",error instanceof NullPointerException?null:normalized(error.getMessage()));
                    List<String> suppressed=new ArrayList<>();for(Throwable s:error.getSuppressed())suppressed.add(s.getClass().getName()+":"+normalized(s.getMessage()));result.put("suppressed",suppressed);}
                result.put("nativeCalls",new ArrayList<>(NativeIdentity.calls));
                if(test.getString("op").equals("install"))result.put("fileState",fileState(input));
                if(test.getString("op").equals("payload"))result.put("streamClosed",lastStream.closed);
                results.add(value(result));
            } finally {
                if(test.optString("stream").startsWith("limit-")) {
                    try(DirectoryStream<Path> paths=Files.newDirectoryStream(dir.resolve("plugins"))) {
                        for(Path path:paths)if(Files.isRegularFile(path))Files.delete(path);
                    }
                }
            }
        }
        Files.write(Paths.get(args[2]),value(map("targetOriginsVerified",true,"origins",origins,"cases",results)).toString().getBytes(StandardCharsets.UTF_8));
        System.out.println("INSTALLER_JVM_PASS cases="+results.size());
    }
}
