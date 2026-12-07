"""Explicit JVM boundaries for actual Bootstrap DEX; never production replacements."""
STUBS = {
'android/content/pm/ApplicationInfo.java': '''package android.content.pm;
public final class ApplicationInfo {public String sourceDir,nativeLibraryDir;}''',
'android/content/Context.java': '''package android.content;
import java.io.*;import android.content.pm.ApplicationInfo;import android.content.res.AssetManager;
public class Context {
 public File root;public String apk,packageName="com.koreplay.ownapp";
 public ClassLoader loader=new dalvik.system.BaseDexClassLoader();public AssetManager manager=new AssetManager();
 public Context(File root,String apk){this.root=root;this.apk=apk;}
 public File getNoBackupFilesDir(){return root;}public File getCodeCacheDir(){File f=new File(root,"code-cache");f.mkdirs();return f;}
 public String getPackageName(){return packageName;}public ClassLoader getClassLoader(){return loader;}
 public AssetManager getAssets(){return manager;}
 public ApplicationInfo getApplicationInfo(){ApplicationInfo a=new ApplicationInfo();a.sourceDir=apk;a.nativeLibraryDir=root.toString();return a;}
}''',
'android/content/res/AssetManager.java': '''package android.content.res;
import java.util.*;import java.io.*;import test.bootstrap.Trace;
public class AssetManager {
 public final List<String> mounted=new ArrayList<>();
 public int addAssetPath(String path){String name=new File(path).getName();mounted.add(name);
  Trace.events.add("asset:"+name);if(name.contains("throw"))throw new IllegalStateException("fixture asset");return name.contains("zero")?0:1;}
}''',
'android/os/SystemClock.java': '''package android.os;
public final class SystemClock {public static long clock;public static long elapsedRealtime(){clock+=7;return clock;}}''',
'android/os/Build.java': '''package android.os;
public final class Build {public static String[] SUPPORTED_64_BIT_ABIS={"arm64-v8a"},SUPPORTED_32_BIT_ABIS={"armeabi-v7a"},SUPPORTED_ABIS={"arm64-v8a"};}''',
'android/os/Process.java': '''package android.os;
import test.bootstrap.Trace;
public final class Process {public static boolean bit64=true;public static int killed;
 public static boolean is64Bit(){return bit64;}public static int myPid(){return 1234;}
 public static void killProcess(int pid){killed=pid;Trace.events.add("kill:"+pid);}}''',
'android/os/Looper.java': '''package android.os;
public final class Looper {public static final Looper MAIN=new Looper(),OTHER=new Looper();public static boolean main=true;
 public static final MessageQueue QUEUE=new MessageQueue();public static Looper myLooper(){return main?MAIN:OTHER;}
 public static Looper getMainLooper(){return MAIN;}public static MessageQueue myQueue(){return QUEUE;}}''',
'android/os/MessageQueue.java': '''package android.os;
import java.util.*;
public final class MessageQueue {public interface IdleHandler{boolean queueIdle();}public final List<IdleHandler> handlers=new ArrayList<>();
 public void addIdleHandler(IdleHandler handler){handlers.add(handler);}}''',
'android/os/Handler.java': '''package android.os;
import java.util.*;
public class Handler {public static final List<Runnable> pending=new ArrayList<>();public static final List<Long> delays=new ArrayList<>();
 public Handler(Looper looper){}public boolean postDelayed(Runnable action,long delay){pending.add(action);delays.add(delay);return true;}}''',
'android/util/Base64.java': '''package android.util;
public final class Base64 {public static byte[] decode(String text,int flags){return java.util.Base64.getMimeDecoder().decode(text);}}''',
'android/util/Log.java': '''package android.util;
import test.bootstrap.Trace;
public final class Log {
 private static int add(String level,String text,Throwable error){Trace.logs.add(level+":"+text+(error==null?"":":"+error.getClass().getName()));Trace.raise(Trace.logError);return 0;}
 public static int i(String tag,String text){return add("i",text,null);}public static int w(String tag,String text){return add("w",text,null);}
 public static int w(String tag,String text,Throwable error){return add("w",text,error);}public static int e(String tag,String text){return add("e",text,null);}
 public static int e(String tag,String text,Throwable error){return add("e",text,error);}
}''',
'dalvik/system/DexFile.java': '''package dalvik.system;public class DexFile {}''',
'dalvik/system/BaseDexClassLoader.java': '''package dalvik.system;
public class BaseDexClassLoader extends ClassLoader {public Object pathList;public BaseDexClassLoader(){super(null);pathList=new Paths();}
 public static class Paths {public Object[] dexElements={"old"};public java.io.File[] nativeLibraryDirectories={};public NativeLibraryElement[] nativeLibraryPathElements={};
  public void addDexPath(String path,java.io.File optimized){dexElements=new Object[]{"old",path};}}
 public static class NativeLibraryElement {public final java.io.File file;public NativeLibraryElement(java.io.File file){this.file=file;}}
}''',
'dalvik/system/DexClassLoader.java': '''package dalvik.system;
public class DexClassLoader extends BaseDexClassLoader {public DexClassLoader(String dex,String optimized,String library,ClassLoader parent){super();((Paths)pathList).dexElements=new Object[]{dex};}}''',
'com/github/tvbox/osc/mobile/security/NativeIdentity.java': '''package com.github.tvbox.osc.mobile.security;
import android.content.Context;import java.io.*;import java.nio.file.*;import java.util.*;import test.bootstrap.Trace;
public final class NativeIdentity {
 public static final NativeIdentity INSTANCE=new NativeIdentity();public static boolean verified=true;public static byte[] key=new byte[32],token=new byte[32];
 public static Throwable verifyError,tokenError,decryptError;public static byte[] decrypted;public static String decryptResult="fixture";
 public static Context lastContext;public static String lastId,lastAbi,lastPlain,lastAad,lastOutput;public static byte[] lastIv,lastPayload,lastManifest,lastSignature;
 public boolean verify(Context context){Trace.events.add("verify");Trace.raise(verifyError);return verified;}
 public byte[] keyId(Context context){Trace.events.add("keyId");return key;}
 public byte[] pluginToken(Context context,String id,String abi,String digest){Trace.events.add("token:"+id+":"+abi+":"+digest);Trace.raise(tokenError);return token;}
 public byte[] pluginKey(Context context,String id,String abi,String digest,byte[] manifest,byte[] signature){Trace.events.add("pluginKey:"+id+":"+abi);return key;}
 public String decryptPayloadToFile(Context context,String id,String abi,String digest,byte[] iv,byte[] payload,String aad,String target,byte[] manifest,byte[] signature)throws IOException{
  Trace.events.add("decrypt:"+id+":"+abi);lastContext=context;lastId=id;lastAbi=abi;lastPlain=digest;lastIv=iv.clone();lastPayload=payload.clone();lastAad=aad;lastOutput=target;lastManifest=manifest.clone();lastSignature=signature.clone();
   Trace.raise(decryptError);if(decrypted!=null)Files.write(Paths.get(target),decrypted);return decryptResult;}
}''',
'com/koreplay/plugins/open/OpenPluginLoader.java': '''package com.koreplay.plugins.open;
import java.util.*;import android.content.Context;import test.bootstrap.Trace;
public final class OpenPluginLoader {
 public static void prune(Map values,Map failures){Trace.events.add("prune");}
 public static void scan(Context context,String abi,Map a,Map b,Map c,Map d,Map e,Set f,Map g){Trace.events.add("scan:"+abi);}
}''',
'com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import org.json.JSONObject;import test.bootstrap.Trace;
public final class PluginCompatibility {public static void checkPair(JSONObject a,JSONObject b){Trace.events.add("checkPair");}}''',
'com/github/tvbox/osc/mobile/bootstrap/OptionalFfmpegPreloader.java': '''package com.github.tvbox.osc.mobile.bootstrap;
import java.util.function.*;import test.bootstrap.Trace;
public final class OptionalFfmpegPreloader {public static void load(Function a,Consumer b,BiConsumer c){Trace.events.add("preload");}}''',
 'test/bootstrap/Trace.java': '''package test.bootstrap;
import java.util.*;
public final class Trace {public static final List<String> events=new ArrayList<>(),logs=new ArrayList<>();public static Throwable logError;
 public static void raise(Throwable error){if(error!=null)Trace.<RuntimeException>unchecked(error);}
 @SuppressWarnings("unchecked")private static <T extends Throwable>void unchecked(Throwable error)throws T{throw(T)error;}}
''',
}
