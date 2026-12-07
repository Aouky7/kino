import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.zip.*;
import javax.json.*;
import org.json.JSONObject;
import org.json.JSONArray;
import android.content.Context;
import com.github.tvbox.osc.mobile.security.NativeIdentity;
import test.bootstrap.Trace;

/** Executes actual converted DEX; platform/native implementations remain named fixtures. */
public final class BootstrapHarness {
    private static final String OWNER="com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap";
    private static final String[] SUFFIXES={"","$CountingStream","$Entry","$PackWriter","$Staged"};
    private static final String[] HELPERS={"0c7d9850bd04538cfa9cb4fa17a771ac","39a33da5001c7f1dd415e38bef3aaa4f",
        "4b62fd5d966245a9f59c5875ae2768ac","65ed3ef2413b9148d116cd62e6764946","a03ed2522adbe7ffacee9efd8480b2a5",
        "a5a8d27ac5607ae2f1fa55d59b19112c","ab4609ad870c9a1a3537f9fc4f3a0317","ebb615b5756e1e3591c267039ac2dd98",
        "fe8636a158f98ff779230f7c9d67ab02"};
    private static List<Object> list(Object... v){return Arrays.asList(v);}
    private static Map<String,Object> map(Object... v){Map<String,Object> r=new LinkedHashMap<>();for(int i=0;i<v.length;i+=2)r.put((String)v[i],v[i+1]);return r;}
    private static Object copy(Object v){if(v instanceof File)return ((File)v).getName();if(v instanceof Map){Map<String,Object> r=new LinkedHashMap<>();for(Map.Entry<?,?> e:((Map<?,?>)v).entrySet())r.put((String)e.getKey(),copy(e.getValue()));return r;}
        if(v instanceof Iterable){List<Object> r=new ArrayList<>();for(Object x:(Iterable<?>)v)r.add(copy(x));return r;}return v;}
    private interface Action{Object call()throws Throwable;}
    private static Object outcome(Action a){try{a.call();return "ok";}catch(Throwable e){List<String> r=new ArrayList<>();for(int i=0;e!=null&&i<8;i++,e=e.getCause())r.add(e.getClass().getName());return r;}}
    private static List<Object> err(String... names){List<Object> r=new ArrayList<>();for(String n:names)r.add(n.contains(".")?n:"java.lang."+n);return r;}
    private static byte[] bytes(String s){return s.getBytes(StandardCharsets.UTF_8);}
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte v:b)s.append(String.format(Locale.ROOT,"%02x",v&255));return s.toString();}
    private static String digest(byte[] b)throws Exception{return hex(MessageDigest.getInstance("SHA-256").digest(b));}
    private static boolean zero(byte[] b){for(byte x:b)if(x!=0)return false;return true;}
    private static byte[] filled(int n){byte[] b=new byte[n];Arrays.fill(b,(byte)0x5a);return b;}
    private static JsonValue json(Object v){if(v==null)return JsonValue.NULL;if(v instanceof Boolean)return(Boolean)v?JsonValue.TRUE:JsonValue.FALSE;
        if(v instanceof String)return Json.createArrayBuilder().add((String)v).build().get(0);
        if(v instanceof Number)return Json.createArrayBuilder().add(new java.math.BigDecimal(v.toString())).build().get(0);
        if(v instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?> e:((Map<?,?>)v).entrySet())b.add((String)e.getKey(),json(e.getValue()));return b.build();}
        if(v instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object x:(Iterable<?>)v)b.add(json(x));return b.build();}throw new AssertionError(v.getClass());}
    private static List<String> names(){List<String> r=new ArrayList<>(Arrays.asList(
        "models","count-writes","count-failed-byte","count-failed-slice","count-close-flush",
        "pack-empty","pack-content","pack-duplicate","pack-open-failure","hash-stream","hash-read-failure","read-file","read-zip","read-zip-missing",
        "atomic-success","atomic-read-failure","atomic-rename-failure","fresh-directory","fresh-blocked","meta-line",
        "native-new","native-existing-hit","native-existing-replace","native-bad-hash","native-unlisted","native-duplicate","native-bad-name",
        "parse-empty","parse-mixed","parse-duplicates","verify-good","verify-bad-first","verify-bad-second","verify-native-deferred","verify-missing",
        "stamp-good","stamp-null","stamp-short","stamp-throws","load-good","load-trim","load-meta-limit","load-meta-over","load-stamp-limit","load-stamp-over",
        "load-missing","load-wrong-stamp","load-bad-meta","load-bad-hash","load-native-deferred","load-exception","load-fatal",
        "commit-good","commit-no-token","commit-invalid-meta","append-order","append-empty","append-type-error","append-missing","elements-declared","elements-inherited",
        "add-path-good","add-path-missing","add-path-inherited","add-path-throws","path-list","native-elements-modern","native-elements-legacy",
        "state-copies","library-lookup","resource-classification","dex-classification","dex-comparator","filter-apk","same-files-order","same-files-first-duplicate","same-files-second-duplicate","same-files-mismatch",
        "reject-runtime","reject-linkage","reject-assertion","reject-vmerror","reject-threaddeath","warning-callback","drop-delegation",
        "mount-empty","mount-mixed","mount-all-zero","mount-once","mount-consumed-error","deferred-good","deferred-bad","deferred-missing","schedule-empty","schedule-idle","worker-thread",
        "install-already","install-verify-false","install-verify-error","install-key-null","install-key-short","install-missing-manifest","install-bad-cert","install-bad-signature","install-package","install-key-mismatch"));
        for(String s:new String[]{"no-equals","empty-kind","colon-count","number","overflow","negative","path","digest","kind","missing","size"})r.add("parse-bad-"+s);
        r.addAll(Arrays.asList("guard-found","guard-cached","guard-missing","decrypt-good","decrypt-size","decrypt-guard","decrypt-null","decrypt-hash","decrypt-io","build-mixed","build-empty","build-native-bad","stage-hit","stage-miss","stage-digest"));return r;}
    private static Map<String,String> origins(String[] names,String expected)throws Exception{Map<String,String> r=new LinkedHashMap<>();File p=new File(expected).getCanonicalFile();
        for(String n:names){Class<?> c=Class.forName(n,false,BootstrapHarness.class.getClassLoader());File f=new File(c.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();
            if(!p.equals(f))throw new AssertionError("Shadowed "+n+" at "+f);r.put(n,f.toString());}return r;}

    public static class ArraysHolder {public String[] values={"old1","old2"};}
    public static final class InheritedArrays extends ArraysHolder {}
    public static class AddPath {public String received;public File optimized;
        private void addDexPath(String path,File f){received=path;optimized=f;}}
    public static class InheritedPath extends AddPath {}
    public static final class ThrowPath {private void addDexPath(String path,File f){throw new IllegalStateException("fixture invoke");}}
    public static final class NativeLibraryElement {public final File file;private NativeLibraryElement(File f){file=f;}}
    public static final class LegacyElement {public final File file;public final boolean directory;public final Object zip,dex;
        private LegacyElement(File f,boolean d,File z,dalvik.system.DexFile x){file=f;directory=d;zip=z;dex=x;}}
    public static final class ModernPaths {public NativeLibraryElement[] nativeLibraryPathElements={};}
    public static final class LegacyPaths {public LegacyElement[] nativeLibraryPathElements={};}
    public static final class Sink extends OutputStream {final ByteArrayOutputStream data=new ByteArrayOutputStream();int one,slices,flushes,closes;boolean fail;
        public void write(int b)throws IOException{if(fail)throw new IOException("fixture write");one++;data.write(b);}
        public void write(byte[] b,int o,int n)throws IOException{if(fail)throw new IOException("fixture write");slices++;data.write(b,o,n);}
        public void flush(){flushes++;}public void close(){closes++;}}
    public static final class Source extends ByteArrayInputStream {boolean closed,fail;int reads;Source(byte[] b){super(b);}
        public synchronized int read(byte[] b,int o,int n){reads++;if(fail)Trace.raise(new IOException("fixture read"));return super.read(b,o,n);}
        public void close(){closed=true;}}

    /** Each invocation runs in its own class loader and file root. */
    public static final class Scenario {
        static final Map<String,Object> actual=new LinkedHashMap<>(),expected=new LinkedHashMap<>();
        static final Set<String> direct=new LinkedHashSet<>();static Class<?> owner;static File root,fixtures;static Context context;
        static void check(String name,Object a,Object e){actual.put(name,copy(a));expected.put(name,copy(e));}
        static Object call(String name,Object... args)throws Throwable{direct.add(name);Method found=null;for(Method m:owner.getDeclaredMethods())if(m.getName().equals(name)&&m.getParameterCount()==args.length){if(found!=null)throw new AssertionError("ambiguous "+name);found=m;}
            if(found==null)throw new NoSuchMethodException(name);found.setAccessible(true);try{return found.invoke(null,args);}catch(InvocationTargetException e){throw e.getCause();}}
        static String lambda(String part){for(Method m:owner.getDeclaredMethods())if(m.getName().startsWith("$r8$lambda$"+part))return m.getName();throw new AssertionError(part);}
        static Field field(Class<?> c,String n)throws Exception{Field f=c.getDeclaredField(n);f.setAccessible(true);return f;}
        static Object get(Object o,String n)throws Exception{return field(o.getClass(),n).get(o);}
        static Object state(String n)throws Exception{return field(owner,n).get(null);}
        static void state(String n,Object v)throws Exception{field(owner,n).set(null,v);}
        static Object make(String suffix,Object... args)throws Throwable{Class<?> c=Class.forName(OWNER+"$"+suffix);for(Constructor<?> k:c.getDeclaredConstructors())if(k.getParameterCount()==args.length){k.setAccessible(true);try{return k.newInstance(args);}catch(InvocationTargetException e){throw e.getCause();}}throw new AssertionError(suffix);}
        static Object invoke(Object target,String name,Object... args)throws Throwable{for(Method m:target.getClass().getDeclaredMethods())if(m.getName().equals(name)&&m.getParameterCount()==args.length){m.setAccessible(true);try{return m.invoke(target,args);}catch(InvocationTargetException e){throw e.getCause();}}throw new NoSuchMethodException(name);}
        static File file(String name,String text)throws Exception{File f=new File(root,name);f.getParentFile().mkdirs();Files.write(f.toPath(),bytes(text));return f;}
        static File dir(String name){File f=new File(root,name);if(!f.mkdirs()&&!f.isDirectory())throw new AssertionError(f);return f;}
        static String content(File f)throws Exception{return new String(Files.readAllBytes(f.toPath()),StandardCharsets.UTF_8);}
        static String line(String kind,File f)throws Exception{return kind+"="+f.getName()+":"+f.length()+":"+digest(Files.readAllBytes(f.toPath()))+"\n";}
        static List<String> filenames(Iterable<?> values){List<String> r=new ArrayList<>();for(Object x:values)r.add(((File)x).getName());return r;}
        static Object staged(Object s)throws Exception{if(s==null)return null;return map("code",filenames((List<?>)get(s,"code")),"natives",get(s,"natives"),"assets",get(s,"assets")==null?null:((File)get(s,"assets")).getName(),
            "entries",((List<?>)get(s,"entries")).size(),"deferred",((List<?>)get(s,"deferred")).size(),"cached",get(s,"cached"),"hashedBytes",get(s,"hashedBytes"),"checkMillis",get(s,"checkMillis"));}
        static Object summary(List<?> code,List<?> natives,Object assets,int count,int deferred,boolean cached,long hashed,long millis){return map("code",code,"natives",natives,"assets",assets,"entries",count,"deferred",deferred,"cached",cached,"hashedBytes",hashed,"checkMillis",millis);}
        static Object parse(File cache,String meta,File natives)throws Throwable{return call("parseCache",cache,meta,natives);}
        @SuppressWarnings("unchecked")static List<Object> entries(Object s)throws Exception{return(List<Object>)get(s,"entries");}
        static Object entry(String kind,File f,File parent,String hash)throws Throwable{return make("Entry",kind,f,parent,f.length(),hash);}
        static void zip(File target,Map<String,byte[]> values)throws Exception{try(ZipOutputStream z=new ZipOutputStream(new FileOutputStream(target))){for(Map.Entry<String,byte[]> e:values.entrySet()){ZipEntry entry=new ZipEntry(e.getKey());entry.setTime(1262304000000L);z.putNextEntry(entry);z.write(e.getValue());z.closeEntry();}}}
        static File host(String name,byte[] manifest,byte[] sig)throws Exception{Map<String,byte[]> values=new LinkedHashMap<>();if(manifest!=null)values.put("assets/koreplay/protection.json",manifest);if(sig!=null)values.put("assets/koreplay/protection.sig",sig);File f=new File(root,name);zip(f,values);return f;}
        static byte[] unhex(String s){byte[] r=new byte[s.length()/2];for(int i=0;i<r.length;i++)r[i]=(byte)Integer.parseInt(s.substring(2*i,2*i+2),16);return r;}
        static Object zipContents(File f)throws Exception{List<Object> r=new ArrayList<>();try(ZipFile z=new ZipFile(f)){Enumeration<? extends ZipEntry> all=z.entries();while(all.hasMoreElements()){ZipEntry e=all.nextElement();byte[] b=read(z.getInputStream(e));r.add(list(e.getName(),e.getMethod(),new String(b,StandardCharsets.UTF_8),e.getTime()==1262304000000L,e.getCrc()==crc(b)));}}return r;}
        static void runCase(String name)throws Throwable{
            if(name.startsWith("guard-")){File apk=new File(root,"guard.apk");Map<String,byte[]> values=new LinkedHashMap<>();if(!name.endsWith("missing"))values.put("lib/arm64-v8a/libmobile_guard.so",bytes("guard"));zip(apk,values);context.apk=apk.toString();
                if(name.endsWith("missing"))check("failure",outcome(()->call("guardDigest",context,"arm64-v8a")),err("SecurityException"));else{check("digest",call("guardDigest",context,"arm64-v8a"),digest(bytes("guard")));check("cached",state("cachedGuardDigest"),digest(bytes("guard")));if(name.endsWith("cached")){apk.delete();check("cachedAcrossAbi",call("guardDigest",context,"different-abi"),digest(bytes("guard")));}}return;}
            if(name.startsWith("decrypt-")||name.startsWith("build-")||name.startsWith("stage-")){
                boolean decrypt=name.startsWith("decrypt-"),hit=name.equals("stage-hit"),badDigest=name.equals("stage-digest"),mixed=name.equals("build-mixed")||name.equals("build-native-bad")||name.equals("stage-miss");
                File cacheRoot=dir("caches"),cache=new File(cacheRoot,"alpha"),nativeRoot=dir("native"),staging=dir("decrypt-work");byte[] encrypted=bytes("encrypted-fixture"),iv=bytes("0123456789abcdef"),rawManifest=bytes("manifest-fixture"),rawSignature=bytes("signature-fixture");
                Map<String,byte[]> values=new LinkedHashMap<>();if(mixed){values.put("classes10.dex",bytes("dex10"));values.put("assets/banner.txt",bytes("asset"));values.put("classes2.dex",bytes("dex2"));values.put("lib/armeabi-v7a/libskip.so",bytes("skip"));values.put("res/raw/x",bytes("resource"));values.put("classes.dex",bytes("dex1"));values.put("META-INF/services/x",bytes("service"));values.put("classesExtra",bytes("extra"));values.put("resources.arsc",bytes("table"));values.put("AndroidManifest.xml",bytes("manifest"));values.put("lib/arm64-v8a/liba.so",bytes("native"));values.put("empty/",new byte[0]);}
                File plain=new File(root,"plain.zip");zip(plain,values);byte[] plainBytes=Files.readAllBytes(plain.toPath());String plainHash=digest(plainBytes),guardHash=digest(bytes("guard"));
                File archive=new File(root,"plugin.kpg");Map<String,byte[]> outer=new LinkedHashMap<>();outer.put("payload.kpg",encrypted);zip(archive,outer);if(!archive.setLastModified(1262304000000L))throw new AssertionError("fixture mtime");
                JSONObject payload=new JSONObject().put("size",encrypted.length).put("plainSha256",badDigest?plainHash.toUpperCase(Locale.ROOT):plainHash).put("iv",Base64.getEncoder().encodeToString(iv));
                JSONArray files=new JSONArray();if(mixed)files.put(new JSONObject().put("path","lib/arm64-v8a/liba.so").put("sha256",digest(bytes(name.equals("build-native-bad")?"wrong":"native"))));
                JSONObject manifest=new JSONObject().put("payload",payload).put("guardSha256",guardHash).put("files",files);state("cachedGuardDigest",guardHash);NativeIdentity.decrypted=plainBytes;NativeIdentity.token=filled(32);
                if(name.equals("decrypt-size"))payload.put("size",encrypted.length+1);if(name.equals("decrypt-guard"))manifest.put("guardSha256","wrong");if(name.equals("decrypt-null"))NativeIdentity.decryptResult=null;if(name.equals("decrypt-hash"))NativeIdentity.decrypted=bytes("wrong");if(name.equals("decrypt-io"))NativeIdentity.decryptError=new IOException("fixture decrypt");
                String identity="identity";if(name.startsWith("stage-"))identity="alpha|arm64-v8a|"+payload.getString("plainSha256")+"|"+digest(rawManifest)+"|"+archive.length()+":"+archive.lastModified()+"|host|fixture-key";
                if(hit){cache.mkdir();file("caches/alpha/meta","");file("caches/alpha/stamp",hex(filled(32)));}
                final String fingerprint=identity;final Object[] result={null};Object status=outcome(()->{if(decrypt)result[0]=call("decrypt",context,archive,payload,manifest,"alpha","arm64-v8a","host",rawManifest,rawSignature,staging);
                    else if(name.startsWith("stage-"))result[0]=call(lambda("rLug"),manifest,"alpha","arm64-v8a",rawManifest,archive,"host","fixture-key",context,cache,nativeRoot,cacheRoot,rawSignature);
                    else result[0]=call("buildPluginCache",context,cacheRoot,cache,nativeRoot,"alpha","arm64-v8a","host",fingerprint,archive,payload,manifest,rawManifest,rawSignature);return null;});
                boolean failure=badDigest||name.equals("build-native-bad")||decrypt&&!name.equals("decrypt-good");check("status",status,failure?name.equals("decrypt-io")?err("java.io.IOException"):err("SecurityException"):"ok");
                boolean delegated=!hit&&!badDigest&&!name.equals("decrypt-size")&&!name.equals("decrypt-guard");check("decryptDelegated",NativeIdentity.lastContext!=null,delegated);
                if(delegated){check("nativeContext",NativeIdentity.lastContext==context,true);check("nativeStrings",list(NativeIdentity.lastId,NativeIdentity.lastAbi,NativeIdentity.lastPlain,NativeIdentity.lastAad),list("alpha","arm64-v8a",plainHash,context.packageName+"|plugin-v2|alpha|arm64-v8a|"+(name.startsWith("stage-")?"fixture-key":"host")+"|"+guardHash));
                    check("nativeByteArrays",list(hex(NativeIdentity.lastIv),hex(NativeIdentity.lastPayload),hex(NativeIdentity.lastManifest),hex(NativeIdentity.lastSignature)),list(hex(iv),hex(encrypted),hex(rawManifest),hex(rawSignature)));
                    File output=new File(NativeIdentity.lastOutput);check("nativeOutput",output.equals(new File(decrypt?staging:new File(cacheRoot,"alpha.tmp"),"alpha-arm64-v8a.part")),true);
                    if(decrypt){check("outputExists",output.exists(),!name.equals("decrypt-hash")&&!name.equals("decrypt-io"));if(name.equals("decrypt-good"))check("returnedFile",result[0].equals(output),true);}}
                if(decrypt)return;if(badDigest){check("nativeCalls",Trace.events,list());return;}if(name.equals("build-native-bad")){check("cachePublished",cache.exists(),false);return;}
                Object wanted=summary(mixed?list("code.zip"):list(),mixed?list("liba.so"):list(),mixed?"assets.zip":null,mixed?3:0,0,hit,0,hit?7:0);check("stage",staged(result[0]),wanted);
                check("temporaryGone",new File(cacheRoot,"alpha.tmp").exists(),false);check("plainPartGone",new File(cache,"alpha-arm64-v8a.part").exists(),false);
                File code=new File(cache,"code.zip"),assets=new File(cache,"assets.zip");check("packFiles",list(code.exists(),assets.exists()),list(mixed,mixed));String meta="";
                if(mixed){check("codeContents",zipContents(code),list(list("classes.dex",0,"dex1",true,true),list("classes2.dex",0,"dex2",true,true),list("classes10.dex",0,"dex10",true,true),list("META-INF/services/x",8,"service",true,true),list("classesExtra",8,"extra",true,true)));
                    check("assetContents",zipContents(assets),list(list("assets/banner.txt",8,"asset",true,true),list("lib/armeabi-v7a/libskip.so",8,"skip",true,true),list("res/raw/x",8,"resource",true,true),list("META-INF/services/x",8,"service",true,true),list("resources.arsc",8,"table",true,true),list("AndroidManifest.xml",8,"manifest",true,true)));
                    File lib=new File(nativeRoot,"liba.so");check("nativeContent",content(lib),"native");meta=line("code",code)+line("assets",assets)+line("native",lib);}
                check("meta",content(new File(cache,"meta")),meta);check("stamp",content(new File(cache,"stamp")),hex(filled(32)));check("tokenWiped",zero(NativeIdentity.token),true);
                String token="token:alpha:cache|arm64-v8a:"+digest(bytes("kp-cache-3\n"+identity+"\n"+meta));check("boundaryCalls",Trace.events,hit?list(token):list("decrypt:alpha:arm64-v8a",token));return;
            }
            if(name.equals("models")){
                Constructor<?> k=owner.getDeclaredConstructor();k.setAccessible(true);check("privateRootConstructor",k.newInstance().getClass()==owner,true);direct.add("<init>");
                Object a=make("Staged"),b=make("Staged",new Object[]{null});check("defaults",staged(a),summary(list(),list(),null,0,0,false,0,0));
                check("independentCollections",get(a,"code")!=get(b,"code")&&get(a,"entries")!=get(b,"entries")&&get(a,"natives")!=get(b,"natives"),true);
                File f=file("x","abc");Object e=entry("code",f,root,"hash");check("entryFields",list(get(e,"kind"),get(e,"file")==f,get(e,"owner")==root,get(e,"size"),get(e,"sha256")),list("code",true,true,3,"hash"));return;
            }
            if(name.startsWith("count-")){
                Sink sink=new Sink();Object c=make("CountingStream",sink);OutputStream stream=(OutputStream)c;
                if(name.equals("count-writes")){stream.write(65);stream.write(new byte[]{66,67,68},1,2);stream.write(new byte[0],0,0);check("content",sink.data.toString("UTF-8"),"ACD");check("count",get(c,"count"),3);check("delegateCalls",list(sink.one,sink.slices),list(1,2));}
                else if(name.equals("count-close-flush")){stream.flush();stream.close();check("forwarded",sink.flushes>0&&sink.closes==1,true);check("count",get(c,"count"),0);}
                else{sink.fail=true;check("failure",outcome(()->{if(name.endsWith("byte"))stream.write(1);else stream.write(new byte[4],0,4);return null;}),err("java.io.IOException"));check("count",get(c,"count"),0);}return;
            }
            if(name.startsWith("pack-")){
                File target=new File(root,"pack.zip");Object writer=make("PackWriter",target);
                if(name.equals("pack-empty")){invoke(writer,"close");check("commit",invoke(writer,"commit"),false);check("created",target.exists(),false);return;}
                if(name.equals("pack-open-failure")){Object bad=make("PackWriter",new File(root,"missing/p.zip"));check("failure",outcome(()->invoke(bad,"stored","x",bytes("abc"))),err("java.io.FileNotFoundException"));check("entries",get(bad,"entries"),0);return;}
                invoke(writer,"stored","classes.dex",bytes("abc"));
                if(name.equals("pack-duplicate")){check("failure",outcome(()->invoke(writer,"stored","classes.dex",bytes("again"))),err("java.util.zip.ZipException"));check("entries",get(writer,"entries"),1);invoke(writer,"close");return;}
                invoke(writer,"stored","中.txt",bytes("中文"));invoke(writer,"deflated","META-INF/x",bytes("compressed"));check("commit",invoke(writer,"commit"),true);
                check("entryCount",get(writer,"entries"),3);check("counterMatches",get(get(writer,"counter"),"count"),target.length());
                byte[] data=Files.readAllBytes(target.toPath());ByteBuffer b=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);int offset=0;List<Object> aligned=new ArrayList<>();
                for(int i=0;i<2;i++){check("header"+i,b.getInt(offset),0x04034b50);int n=b.getShort(offset+26)&65535,e=b.getShort(offset+28)&65535;int start=offset+30+n+e;
                    aligned.add(start%4==0);check("extraId"+i,b.getShort(offset+30+n)&65535,0xd935);offset=start+b.getInt(offset+18);}
                check("storedAligned",aligned,list(true,true));
                try(ZipFile z=new ZipFile(target)){List<Object> values=new ArrayList<>();Enumeration<? extends ZipEntry> all=z.entries();while(all.hasMoreElements()){ZipEntry e=all.nextElement();byte[] raw=read(z.getInputStream(e));values.add(list(e.getName(),e.getMethod(),new String(raw,StandardCharsets.UTF_8),e.getTime()==1262304000000L,e.getCrc()==crc(raw)));}
                    check("entries",values,list(list("classes.dex",0,"abc",true,true),list("中.txt",0,"中文",true,true),list("META-INF/x",8,"compressed",true,true)));}
                invoke(writer,"close");return;
            }
            if(name.equals("hash-stream")||name.equals("hash-read-failure")){
                Source input=new Source(bytes("abc"));input.fail=name.endsWith("failure");if(input.fail)check("failure",outcome(()->call("digest",input)),err("java.io.IOException"));else{
                    check("digest",call("digest",input),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");check("sha",hex((byte[])call("sha",bytes("abc"))),digest(bytes("abc")));check("hex",call("hex",new byte[]{0,15,-1,-128}),"000fff80");}
                check("inputClosed",input.closed,false);return;
            }
            if(name.equals("read-file")){File f=file("read.txt","abc");check("read",hex((byte[])call("readFile",f)),"616263");check("hash",call("hash",f),digest(bytes("abc")));return;}
            if(name.startsWith("read-zip")){File f=host("read.zip",bytes("{}"),bytes("sig"));try(ZipFile z=new ZipFile(f)){
                if(name.endsWith("missing"))check("failure",outcome(()->call("read",z,"missing")),err("java.io.IOException"));else check("read",hex((byte[])call("read",z,"assets/koreplay/protection.sig")),"736967");}return;}
            if(name.startsWith("atomic-")){File target=file("target","old");Source in=new Source(bytes("new"));if(name.endsWith("read-failure"))in.fail=true;
                if(name.endsWith("rename-failure")){target.delete();target.mkdir();file("target/child","old");}
                Object result=outcome(()->call("atomicWrite",target,in));check("status",result,name.endsWith("success")?"ok":name.endsWith("read-failure")?err("java.io.IOException"):err("java.io.IOException"));
                if(!target.isDirectory())check("content",content(target),name.endsWith("success")?"new":"old");
                check("tempFiles",Arrays.stream(root.list()).filter(x->x.startsWith("install-")).count(),0);check("inputClosed",in.closed,false);return;}
            if(name.equals("fresh-directory")){file("x.tmp/old/nested","x");File f=(File)call("freshDirectory",root,"x");check("path",f.getName(),"x.tmp");check("empty",f.list().length,0);call("deleteTree",f);check("deleted",f.exists(),false);call("deleteTree",f);return;}
            if(name.equals("fresh-blocked")){File f=file("blocked","x");check("failure",outcome(()->call("freshDirectory",f,"x")),err("java.io.IOException"));return;}
            if(name.equals("meta-line")){File f=file("file+_.zip","abc");check("line",call("metaLine","code",f,"digest"),"code=file+_.zip:3:digest\n");check("writeBitsCleared",(Files.getPosixFilePermissions(f.toPath()).toString().contains("WRITE")),false);return;}
            if(name.startsWith("native-" )&&!name.startsWith("native-elements")){
                File nativeRoot=dir("native");Set<String> seen=new LinkedHashSet<>();Map<String,String> hashes=new LinkedHashMap<>();String path="lib/arm64-v8a/liba.so";hashes.put(path,digest(bytes("new")));Source input=new Source(bytes("new"));
                if(name.equals("native-existing-hit"))Files.write(new File(nativeRoot,"liba.so").toPath(),bytes("new"));
                if(name.equals("native-existing-replace"))Files.write(new File(nativeRoot,"liba.so").toPath(),bytes("old"));
                if(name.equals("native-bad-hash"))hashes.put(path,digest(bytes("bad")));
                if(name.equals("native-unlisted"))hashes.clear();if(name.equals("native-duplicate"))seen.add("liba.so");if(name.equals("native-bad-name"))path="lib/arm64-v8a/not.so";
                final String p=path;boolean ok=name.equals("native-new")||name.startsWith("native-existing");check("status",outcome(()->call("installNative",nativeRoot,seen,hashes,p,input)),ok?"ok":err("SecurityException"));
                check("inputClosed",input.closed,false);if(ok){check("content",content(new File(nativeRoot,"liba.so")),"new");check("inputRead",input.reads>0,!name.endsWith("hit"));}return;
            }
            if(name.startsWith("parse-")){
                File cache=dir("cache"),nativeRoot=dir("native");File code=file("cache/code.zip","abc"),assets=file("cache/assets.zip","res"),lib=file("native/liba.so","lib");String meta="";
                if(name.equals("parse-mixed"))meta=line("code",code)+line("assets",assets)+line("native",lib);
                if(name.equals("parse-duplicates"))meta=line("code",code)+line("code",code)+line("native",lib)+line("native",lib)+line("assets",assets)+line("assets",code);
                if(name.startsWith("parse-bad-")){String hash=digest(bytes("abc")),kind=name.substring(10);meta="code=code.zip:3:"+hash+"\n";
                    switch(kind){case"no-equals":meta="abc";break;case"empty-kind":meta="=code.zip:3:"+hash;break;case"colon-count":meta="code=code.zip:3";break;
                    case"number":meta="code=code.zip:x:"+hash;break;case"overflow":meta="code=code.zip:999999999999999999999:"+hash;break;case"negative":meta="code=code.zip:-3:"+hash;break;
                    case"path":meta="code=../code.zip:3:"+hash;break;case"digest":meta="code=code.zip:3:"+hash.toUpperCase(Locale.ROOT);break;case"kind":meta="other=code.zip:3:"+hash;break;
                    case"missing":meta="code=missing.zip:3:"+hash;break;case"size":meta="code=code.zip:4:"+hash;break;default:throw new AssertionError(kind);}}
                Object s=parse(cache,meta,nativeRoot);if(name.startsWith("parse-bad-")){check("stage",s,null);return;}
                Object wanted=name.equals("parse-empty")?summary(list(),list(),null,0,0,false,0,0):name.equals("parse-mixed")?summary(list("code.zip"),list("liba.so"),"assets.zip",3,0,false,0,0):summary(list("code.zip","code.zip"),list("liba.so"),"code.zip",6,0,false,0,0);
                check("stage",staged(s),wanted);if(!entries(s).isEmpty())check("owner",get(entries(s).get(entries(s).size()-1),"owner"),cache);return;
            }
            if(name.startsWith("verify-")){Object s=make("Staged");File good=file("good","abc"),bad=file("bad","bad"),nativeFile=file("liba.so","bad");
                if(name.equals("verify-good"))entries(s).add(entry("code",good,root,digest(bytes("abc"))));
                if(name.equals("verify-bad-first"))entries(s).add(entry("code",bad,root,digest(bytes("abc"))));
                if(name.equals("verify-bad-second")){entries(s).add(entry("code",good,root,digest(bytes("abc"))));entries(s).add(entry("assets",bad,root,digest(bytes("abc"))));}
                if(name.equals("verify-native-deferred"))entries(s).add(entry("native",nativeFile,root,digest(bytes("abc"))));
                if(name.equals("verify-missing")){entries(s).add(entry("code",good,root,"x"));good.delete();check("failure",outcome(()->call("verifyEntries",s,"alpha")),err("java.io.FileNotFoundException"));return;}
                boolean valid=name.equals("verify-good")||name.equals("verify-native-deferred");check("valid",call("verifyEntries",s,"alpha"),valid);
                check("bytes",get(s,"hashedBytes"),name.equals("verify-good")||name.equals("verify-bad-second")?3:0);check("deferred",((List<?>)get(s,"deferred")).size(),name.endsWith("deferred")?1:0);
                check("millis",get(s,"checkMillis"),valid?7:0);return;
            }
            if(name.startsWith("stamp-")){NativeIdentity.token=name.endsWith("null")?null:filled(name.endsWith("short")?31:32);byte[] original=NativeIdentity.token;
                if(name.endsWith("throws"))NativeIdentity.tokenError=new IOException("fixture token");
                if(name.endsWith("throws"))check("failure",outcome(()->call("cacheStamp",context,"alpha","arm64-v8a","identity","meta")),err("java.io.IOException"));else check("stamp",call("cacheStamp",context,"alpha","arm64-v8a","identity","meta"),name.endsWith("good")?hex(filled(32)):null);
                check("arguments",Trace.events,list("token:alpha:cache|arm64-v8a:"+digest(bytes("kp-cache-3\nidentity\nmeta"))));if(original!=null)check("wiped",zero(original),name.endsWith("good"));return;
            }
            if(name.startsWith("load-")){File cache=dir("cache"),nativeRoot=dir("native");File code=file("cache/code.zip","abc");String meta=line("code",code);String stamp=hex(filled(32));
                if(name.equals("load-meta-limit")||name.equals("load-meta-over"))meta=new String(new char[name.endsWith("over")?65537:65536]).replace('\0','\n');
                if(name.equals("load-trim"))stamp=" \n"+stamp+"\t\n";
                if(name.equals("load-stamp-limit")||name.equals("load-stamp-over"))stamp=stamp+new String(new char[(name.endsWith("over")?257:256)-64]).replace('\0',' ');
                if(name.equals("load-wrong-stamp"))stamp="bad";if(name.equals("load-bad-meta"))meta="bad";if(name.equals("load-bad-hash"))meta="code=code.zip:3:"+digest(bytes("bad"))+"\n";
                if(name.equals("load-native-deferred")){File f=file("native/liba.so","bad");meta="native=liba.so:3:"+digest(bytes("new"))+"\n";}
                file("cache/meta",meta);if(!name.equals("load-missing"))file("cache/stamp",stamp);NativeIdentity.token=filled(32);
                if(name.equals("load-exception"))NativeIdentity.tokenError=new IOException("fixture token");if(name.equals("load-fatal"))NativeIdentity.tokenError=new InternalError("fixture token");
                if(name.equals("load-fatal")){check("failure",outcome(()->call("loadCache",context,cache,"alpha","arm64-v8a","identity",nativeRoot)),err("InternalError"));return;}
                Object s=call("loadCache",context,cache,"alpha","arm64-v8a","identity",nativeRoot);boolean good=Arrays.asList("load-good","load-trim","load-meta-limit","load-stamp-limit","load-native-deferred").contains(name);
                check("accepted",s!=null,good);if(good){check("cached",get(s,"cached"),true);check("bytes",get(s,"hashedBytes"),name.equals("load-meta-limit")||name.endsWith("deferred")?0:3);check("deferred",((List<?>)get(s,"deferred")).size(),name.endsWith("deferred")?1:0);}
                if(name.equals("load-exception"))check("caughtLogged",Trace.logs,list("w:cache unreadable cache:java.io.IOException"));return;
            }
            if(name.startsWith("commit-")){File staging=dir("staging"),cache=dir("cache"),nativeRoot=dir("native");file("cache/old","old");File code=file("staging/code.zip","abc");String meta=name.endsWith("invalid-meta")?"bad":line("code",code);NativeIdentity.token=name.endsWith("no-token")?null:filled(32);
                if(name.endsWith("invalid-meta"))check("failure",outcome(()->call("commitCache",context,staging,cache,"alpha","arm64-v8a","identity",meta,nativeRoot)),err("java.io.IOException"));else{
                    Object s=call("commitCache",context,staging,cache,"alpha","arm64-v8a","identity",meta,nativeRoot);check("stage",staged(s),summary(list("code.zip"),list(),null,1,0,false,0,0));check("meta",content(new File(cache,"meta")),meta);check("stampExists",new File(cache,"stamp").isFile(),!name.endsWith("no-token"));}
                check("oldRemoved",new File(cache,"old").exists(),false);check("stagingGone",staging.exists(),false);return;
            }
            if(name.startsWith("append-")){ArraysHolder holder=new ArraysHolder();String[] original=holder.values;Object added=name.equals("append-type-error")?new Integer[]{1}:name.equals("append-empty")?new String[0]:new String[]{"new1","new2"};
                Object status=outcome(()->call("append",holder,added,name.endsWith("missing")?"missing":"values"));check("status",status,name.endsWith("missing")?err("NoSuchFieldException"):name.equals("append-type-error")?err("ArrayStoreException"):"ok");
                check("values",Arrays.asList(holder.values),name.equals("append-order")?list("old1","old2","new1","new2"):list("old1","old2"));check("oldArrayRetained",Arrays.asList(original),list("old1","old2"));check("component",holder.values.getClass().getComponentType().getName(),"java.lang.String");return;}
            if(name.startsWith("elements-")){if(name.endsWith("inherited"))check("failure",outcome(()->call("elementsOf",new InheritedArrays(),"values")),err("NoSuchFieldException"));else{ArraysHolder h=new ArraysHolder();check("identity",call("elementsOf",h,"values")==h.values,true);}return;}
            if(name.startsWith("add-path-")){Object target=name.endsWith("missing")?new Object():name.endsWith("inherited")?new InheritedPath():name.endsWith("throws")?new ThrowPath():new AddPath();
                if(name.endsWith("throws"))check("failure",outcome(()->call("addDexPath",target,"code.zip")),err("java.lang.reflect.InvocationTargetException","IllegalStateException"));else{check("added",call("addDexPath",target,"code.zip"),name.endsWith("good"));if(target instanceof AddPath&&name.endsWith("good"))check("arguments",list(((AddPath)target).received,((AddPath)target).optimized),list("code.zip",null));}return;}
            if(name.equals("path-list")){dalvik.system.BaseDexClassLoader loader=new dalvik.system.BaseDexClassLoader();check("identity",call("pathList",loader)==loader.pathList,true);return;}
            if(name.startsWith("native-elements-")){boolean modern=name.endsWith("modern");Object p=modern?new ModernPaths():new LegacyPaths();Object array=call("nativeElements",p,root);check("count",Array.getLength(array),1);Object e=Array.get(array,0);check("file",get(e,"file"),root);if(!modern)check("arguments",list(get(e,"directory"),get(e,"zip"),get(e,"dex")),list(true,null,null));return;}
            if(name.equals("state-copies")){Set caps=(Set)state("installedCapabilities"),ids=(Set)state("extensionIds");Map failures=(Map)state("pluginFailures"),warnings=(Map)state("nativeLoadWarnings");caps.add("host");ids.add("alpha");failures.put("x","failed");warnings.put("n","warn");
                check("has",call("hasCapability","host"),true);check("absent",call("hasCapability","missing"),false);
                for(String n:new String[]{"installedCapabilities","extensionIds"}){Set copy=(Set)call(n);copy.clear();check(n,call(n),n.equals("extensionIds")?list("alpha"):list("host"));}
                for(String n:new String[]{"pluginFailures","nativeLoadWarnings"}){Map copy=(Map)call(n);copy.clear();check(n,call(n),n.equals("pluginFailures")?map("x","failed"):map("n","warn"));}return;}
            if(name.equals("library-lookup")){check("before",call("libraryPath","alpha"),null);state("libraries",root);check("missing",call("libraryPath","alpha"),null);File f=file("libalpha.so","native");check("found",new File((String)call("libraryPath","alpha")).equals(f),true);return;}
            if(name.equals("resource-classification")){for(String s:new String[]{"assets/x","lib/x","res/x","resources.arsc","AndroidManifest.xml"})check(s,call("javaResource",s),false);for(String s:new String[]{"META-INF/x","foo.class","Assets/x","resources.arscx"})check(s,call("javaResource",s),true);return;}
            if(name.equals("dex-classification")){for(String s:new String[]{"classes.dex","classes0.dex","classes02.dex","classes9.dex"})check(s,call("dexEntry",s),true);for(String s:new String[]{"sub/classes.dex","classes-1.dex","classesA.dex"})check(s,call("dexEntry",s),false);check("indexDefault",call("dexIndex","classes.dex"),1);check("indexZero",call("dexIndex","classes0.dex"),0);check("indexLeading",call("dexIndex","classes02.dex"),2);check("overflow",outcome(()->call("dexIndex","classes999999999999.dex")),err("NumberFormatException"));return;}
            if(name.equals("dex-comparator")){String fn=lambda("KvFP");check("dexFirst",call(fn,new ZipEntry("classes.dex"),new ZipEntry("meta")),-1);check("resourceLast",call(fn,new ZipEntry("meta"),new ZipEntry("classes.dex")),1);check("numeric",call(fn,new ZipEntry("classes2.dex"),new ZipEntry("classes10.dex")),-1);check("resourceEqual",call(fn,new ZipEntry("z"),new ZipEntry("a")),0);return;}
            if(name.equals("filter-apk")){String fn=lambda("9Zww");check("apk",call(fn,root,"code.apk"),true);check("assets",call(fn,root,"code-assets.apk"),false);check("upper",call(fn,root,"code.APK"),false);return;}
            if(name.startsWith("same-files-")){JSONObject a=new JSONObject().put("path","a").put("size",1).put("sha256","one"),b=new JSONObject().put("path","b").put("size",2).put("sha256","two");JSONArray first=new JSONArray().put(a).put(b),second=new JSONArray().put(b).put(a);
                if(name.endsWith("first-duplicate"))first=new JSONArray().put(a).put(a);if(name.endsWith("second-duplicate"))second=new JSONArray().put(a).put(a);if(name.endsWith("mismatch"))second=new JSONArray().put(a);
                check("same",call("sameFiles",first,second),name.endsWith("order")||name.endsWith("second-duplicate"));return;}
            if(name.startsWith("reject-")){Throwable e=name.endsWith("runtime")?new IllegalStateException("broken"):name.endsWith("linkage")?new UnsatisfiedLinkError():name.endsWith("assertion")?new AssertionError("broken"):name.endsWith("threaddeath")?new ThreadDeath():new InternalError("broken");boolean accepted=e instanceof Exception||e instanceof LinkageError;
                check("rejected",call("rejectOptionalPlayer","arbitrary-id",e),accepted);check("failures",call("pluginFailures"),accepted?map("arbitrary-id","arbitrary-id 准备失败："+e.getClass().getSimpleName()+(e.getMessage()==null?"":"："+e.getMessage())):map());return;}
            if(name.equals("warning-callback")){call(lambda("gY9"),"liba",new UnsatisfiedLinkError("fixture"));check("warnings",call("nativeLoadWarnings"),map("liba","java.lang.UnsatisfiedLinkError: fixture"));return;}
            if(name.equals("drop-delegation")){Map<String,Object> m=new LinkedHashMap<>();m.put("alpha","value");call("dropMissingExtensions",m,new LinkedHashSet<>(list("missing")));check("events",Trace.events,list("prune"));check("mapUntouchedByFixture",m,map("alpha","value"));return;}
            if(name.startsWith("mount-")){List<File> pending=new ArrayList<>();if(!name.equals("mount-empty"))for(String n:name.equals("mount-all-zero")?new String[]{"zero.apk"}:new String[]{"one.apk","zero.apk","throw.apk","last.apk"})pending.add(new File(root,n));state("pendingAssetPacks",pending);
                if(name.equals("mount-consumed-error"))context=new Context(root,"missing"){public android.content.res.AssetManager getAssets(){throw new IllegalStateException("fixture assets");}};
                check("status",outcome(()->call("mountAssets",context)),name.endsWith("error")?err("IllegalStateException"):"ok");
                check("pendingConsumed",((List<?>)state("pendingAssetPacks")).size(),0);
                if(!name.endsWith("error")){int count=name.equals("mount-empty")||name.equals("mount-all-zero")?0:2;check("count",call("mountedAssetPackCount"),count);check("identity",call("assets")==context.manager,!name.equals("mount-empty"));
                    if(name.equals("mount-once")){state("pendingAssetPacks",new ArrayList<>(Arrays.asList(new File(root,"extra.apk"))));call("mountAssets",context);check("retainedPending",((List<?>)state("pendingAssetPacks")).size(),1);check("countStill",call("mountedAssetPackCount"),2);}}return;}
            if(name.startsWith("deferred-")){File own=dir("owner"),lib=file("liba.so","abc");file("owner/meta","meta");Object e=entry("native",lib,own,name.endsWith("bad")?digest(bytes("bad")):digest(bytes("abc")));if(name.endsWith("missing"))lib.delete();call(lambda("vXlj"),new ArrayList<>(Arrays.asList(e)));boolean good=name.endsWith("good");check("killed",android.os.Process.killed,good?0:1234);check("ownerExists",own.exists(),good);check("fileExists",lib.exists(),good);return;}
            if(name.equals("schedule-empty")||name.equals("schedule-idle")){List<Object> list=new ArrayList<>();if(name.endsWith("idle")){File f=file("liba.so","abc");list.add(entry("native",f,root,digest(bytes("abc"))));}call("scheduleDeferredChecks",list);list.clear();check("idleHandlers",android.os.Looper.QUEUE.handlers.size(),name.endsWith("idle")?1:0);
                if(name.endsWith("idle")){check("idleReturns",android.os.Looper.QUEUE.handlers.get(0).queueIdle(),false);check("delays",android.os.Handler.delays,list(2000));check("notKilled",android.os.Process.killed,0);}return;}
            if(name.equals("worker-thread")){CountDownLatch latch=new CountDownLatch(1);String[] n={""};int[] priority={0};call(lambda("iVuk"),(Runnable)()->{n[0]=Thread.currentThread().getName();priority[0]=Thread.currentThread().getPriority();latch.countDown();});check("finished",latch.await(5,TimeUnit.SECONDS),true);check("thread",list(n[0],priority[0]),list("capability-verify",1));return;}
            if(name.startsWith("install-")){
                NativeIdentity.key=filled(32);if(name.equals("install-already"))state("installed",true);if(name.equals("install-verify-false"))NativeIdentity.verified=false;
                if(name.equals("install-verify-error"))NativeIdentity.verifyError=new InternalError("fixture verify");if(name.equals("install-key-null"))NativeIdentity.key=null;if(name.equals("install-key-short"))NativeIdentity.key=filled(31);
                context.apk=new File(fixtures,"signed-host.apk").toString();if(name.equals("install-missing-manifest"))context.apk=host("empty.apk",null,null).toString();
                if(name.equals("install-bad-cert"))context.apk=host("badcert.apk",bytes("{\"signingCertificate\":\"YWJj\"}"),bytes("bad")).toString();
                if(name.equals("install-bad-signature")){byte[] manifest;try(ZipFile z=new ZipFile(context.apk)){manifest=read(z.getInputStream(z.getEntry("assets/koreplay/protection.json")));}context.apk=host("badsig.apk",manifest,new byte[384]).toString();}
                if(name.equals("install-package")){context.packageName="wrong.package";NativeIdentity.key=unhex(new String(Files.readAllBytes(new File(fixtures,"key-id.txt").toPath()),StandardCharsets.UTF_8));}
                Object wanted=name.equals("install-already")?"ok":name.equals("install-verify-error")?err("InternalError"):name.equals("install-missing-manifest")?err("java.io.IOException"):err("SecurityException");check("status",outcome(()->call("install",context)),wanted);
                List<Object> calls=name.equals("install-already")?list():name.equals("install-verify-false")||name.equals("install-verify-error")?list("verify"):list("verify","keyId");check("nativeCalls",Trace.events,calls);
                check("installed",state("installed"),name.equals("install-already"));check("capabilities",call("installedCapabilities"),name.equals("install-key-mismatch")?list("host"):list());
                if(NativeIdentity.key!=null)check("keyWiped",zero(NativeIdentity.key),!name.equals("install-already")&&!name.equals("install-verify-false")&&!name.equals("install-verify-error")&&!name.equals("install-key-short"));return;
            }
            throw new AssertionError("Unknown case "+name);
        }
        static byte[] read(InputStream in)throws Exception{try(InputStream s=in;ByteArrayOutputStream b=new ByteArrayOutputStream()){byte[] data=new byte[8192];int n;while((n=s.read(data))!=-1)b.write(data,0,n);return b.toByteArray();}}
        static long crc(byte[] b){CRC32 c=new CRC32();c.update(b);return c.getValue();}
        public static Map<String,Object> run(String name,String rootName,String fixtureName)throws Throwable{
            root=new File(rootName);if(!root.mkdirs())throw new AssertionError(root);fixtures=new File(fixtureName);context=new Context(root,new File(fixtures,"signed-host.apk").toString());owner=Class.forName(OWNER);direct.add("<clinit>");
            try{runCase(name);}catch(Throwable e){throw new AssertionError("case "+name,e);}
            return map("case",map("name",name,"actual",actual,"expected",expected),"directMethods",direct);
        }
    }
    public static void main(String[] args)throws Exception{
        List<Object> cases=new ArrayList<>();Set<String> direct=new TreeSet<>();Map<String,String> targets=null,common=null;
        URL[] urls;
        String[] cp=System.getProperty("java.class.path").split(java.util.regex.Pattern.quote(File.pathSeparator));urls=new URL[cp.length];for(int i=0;i<cp.length;i++)urls[i]=new File(cp[i]).toURI().toURL();
        for(String name:names())try(URLClassLoader loader=new URLClassLoader(urls,null)){
            Class<?> own=Class.forName("BootstrapHarness",true,loader);String[] tn=new String[SUFFIXES.length];for(int i=0;i<tn.length;i++)tn[i]=OWNER+SUFFIXES[i];
            List<String> cn=new ArrayList<>();for(String h:HELPERS)cn.add("com.github.tvbox.osc.mobile.bootstrap.$$ExternalSynthetic$kp$"+h);cn.add(OWNER+"-IA");cn.add("okhttp3.$$ExternalSynthetic$kp$1b807f214c1ef1a7cd968b6762c096d2");
            Method o=own.getDeclaredMethod("origins",String[].class,String.class);o.setAccessible(true);Map<String,String> ot=(Map<String,String>)o.invoke(null,tn,args[1]),oc=(Map<String,String>)o.invoke(null,cn.toArray(new String[0]),args[2]);if(targets==null){targets=ot;common=oc;}
            Class<?> scenario=Class.forName("BootstrapHarness$Scenario",true,loader);Map<String,Object> result;
            try{result=(Map<String,Object>)scenario.getMethod("run",String.class,String.class,String.class).invoke(null,name,new File(args[4],name).toString(),args[3]);}
            catch(InvocationTargetException error){error.getCause().printStackTrace();throw new AssertionError("Scenario failed "+name,error.getCause());}
            cases.add(result.get("case"));direct.addAll((Collection<String>)result.get("directMethods"));
        }
        Files.write(Paths.get(args[0]),json(map("cases",cases,"directMethods",direct,"origins",targets,"commonOrigins",common,"targetOriginsVerified",true)).toString().getBytes(StandardCharsets.UTF_8));
    }
}
