"""Explicit Android, lifecycle, downloader and installer seams; never manager targets."""
STUBS = {
'android/content/Context.java': '''package android.content;
import java.io.File;
public class Context {public File getCacheDir(){return test.manager.Trace.cache;}}''',
'android/app/Application.java': '''package android.app;
public class Application extends android.content.Context {}''',
'android/net/Uri.java': '''package android.net;
import java.io.File;
public final class Uri {
 private final String text; private Uri(String value){text=value;}
 public static Uri parse(String value){return new Uri(value);}
 public static Uri fromFile(File file){return new Uri("file:"+file.getAbsolutePath());}
 public String toString(){return text;} public String getLastPathSegment(){return text.substring(text.lastIndexOf('/')+1);}
 public boolean equals(Object v){return v instanceof Uri && text.equals(((Uri)v).text);}
 public int hashCode(){return text.hashCode();}
}''',
'androidx/lifecycle/ViewModel.java': '''package androidx.lifecycle; public class ViewModel {}''',
'androidx/lifecycle/AndroidViewModel.java': '''package androidx.lifecycle;
public class AndroidViewModel extends ViewModel {
 public final android.app.Application application;
 public AndroidViewModel(android.app.Application a){application=a;}
}''',
'androidx/lifecycle/ViewModelKt.java': '''package androidx.lifecycle;
import kotlinx.coroutines.*;import test.manager.Trace;
public final class ViewModelKt {
 public static CoroutineScope getViewModelScope(ViewModel vm){return Trace.scope;}
}''',
'okhttp3/Call.java': '''package okhttp3; public interface Call {interface Factory {}}''',
'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java': '''package com.github.tvbox.osc.mobile.bootstrap;
import java.util.*;import test.manager.Trace;
public final class CapabilityBootstrap {
 public static Map<String,String> pluginFailures(){Trace.bootstrapCalls++;Trace.raise(Trace.bootstrapError);return Trace.bootstrapFailures;}
}''',
'com/koreplay/plugins/open/OpenPluginCatalog.java': '''package com.koreplay.plugins.open;
import java.util.*;import test.manager.Trace;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
public final class OpenPluginCatalog {
 public static final Map<String,String> titles=new LinkedHashMap<>();
 public static void remember(List<InstalledPlugin> list){Trace.remembered.add(Trace.ids(list));Trace.raise(Trace.rememberError);for(InstalledPlugin p:list)titles.put(p.getId(),p.getTitle());}
 public static String title(String id){Trace.titleCalls.add(id);Trace.raise(Trace.titleError);return titles.getOrDefault(id,"Title-"+id);}
 public static Map<String,String> failures(Map<String,String> map){Trace.failureInputs.add(new LinkedHashMap<>(map));Trace.raise(Trace.catalogError);return Trace.catalogFailures==null?map:Trace.catalogFailures;}
}''',
'com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java': '''package com.github.tvbox.osc.mobile.plugins;
import java.util.*;import java.io.*;import android.content.Context;import android.net.Uri;import test.manager.Trace;
public final class PluginPackageInstaller {
 public static final PluginPackageInstaller INSTANCE=new PluginPackageInstaller();
 public List<InstalledPlugin> installedPlugins(Context c){return (List<InstalledPlugin>)Trace.request("list",c,null);}
 public InstalledPlugin install(Context c,Uri uri){return (InstalledPlugin)Trace.request("install",c,uri);}
 public boolean uninstall(Context c,String id){return (Boolean)Trace.request("remove",c,id);}
 // Compile-only declaration: its class file is deleted before JVM execution; the full issued model supplies runtime code.
 public static final class InstalledPlugin {
  public InstalledPlugin(String id,String abi,String version,File file,boolean extension,String title,String description){}
  public String getId(){return null;}public String getTitle(){return null;}
 }
}''',
'com/github/tvbox/osc/mobile/plugins/manager/PluginDownloader.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import java.io.*;import kotlin.coroutines.*;import kotlin.jvm.functions.Function1;import kotlin.jvm.internal.DefaultConstructorMarker;
import kotlinx.coroutines.CancellableContinuationImpl;import kotlin.coroutines.intrinsics.IntrinsicsKt;import test.manager.Trace;
public final class PluginDownloader {
 public PluginDownloader(okhttp3.Call.Factory f,long size,int mask,DefaultConstructorMarker marker){Trace.downloaderMask=mask;Trace.downloaderFactory=f;Trace.downloaderSize=size;}
 public Object download(String address,File directory,Function1 callback,Continuation continuation){
  Trace.address=address;Trace.directory=directory;Trace.progress=callback;Trace.downloadContinuation=continuation;
  if(Trace.downloadImmediate){Trace.raise(Trace.downloadError);if(Trace.cancelBeforeFileReturn)((kotlinx.coroutines.Job)continuation.getContext().get(kotlinx.coroutines.Job.Key)).cancel(null);return Trace.downloadFile;}
  Trace.downloadPending=new CancellableContinuationImpl(IntrinsicsKt.intercepted(continuation),1);
  Trace.downloadPending.initCancellability();return Trace.downloadPending.getResult();
 }
}''',
 'test/manager/Trace.java': '''package test.manager;
import java.io.*;import java.util.*;import java.util.concurrent.*;
import kotlin.*;import kotlin.coroutines.*;import kotlin.jvm.functions.*;import kotlinx.coroutines.*;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
public final class Trace {
 public static final Thread main=Thread.currentThread();
 public static final BlockingQueue<Runnable> queue=new LinkedBlockingQueue<>();
 public static final List<String> unhandled=new ArrayList<>();
 public static final CoroutineDispatcher dispatcher=new CoroutineDispatcher(){public void dispatch(CoroutineContext c,Runnable r){queue.add(r);}};
 public static final CoroutineExceptionHandler errors=new Errors();
 public static final CompletableJob parent=SupervisorKt.SupervisorJob((Job)null);
 public static final CoroutineScope scope=CoroutineScopeKt.CoroutineScope(parent.plus(dispatcher).plus(errors));
 public static final BlockingQueue<Request> requests=new LinkedBlockingQueue<>();
 public static final List<Request> allRequests=new ArrayList<>();
 public static final List<List<String>> remembered=new ArrayList<>();
 public static final List<String> titleCalls=new ArrayList<>();
 public static final List<Map<String,String>> failureInputs=new ArrayList<>();
 public static Map<String,String> bootstrapFailures=new LinkedHashMap<>(),catalogFailures;
 public static Throwable bootstrapError,catalogError,rememberError,titleError,downloadError;
 public static int bootstrapCalls,downloaderMask; public static Object downloaderFactory;public static long downloaderSize;
 public static File cache,downloadFile,directory;public static String address;
 public static Function1 progress; public static Continuation downloadContinuation;
 public static CancellableContinuationImpl downloadPending;
 public static boolean downloadImmediate,requestImmediate,cancelBeforeFileReturn;
 public static Object immediate;
 public static final Map<String,Object> immediateValues=new LinkedHashMap<>();
 public static final class Errors extends AbstractCoroutineContextElement implements CoroutineExceptionHandler {
  Errors(){super(CoroutineExceptionHandler.Key);}
  public void handleException(CoroutineContext c,Throwable t){unhandled.add(t.getClass().getName());}
 }
 public static final class Request {
  public final String kind,arg;public final Object context;public final boolean onMain;
  public final CountDownLatch ready=new CountDownLatch(1),returned=new CountDownLatch(1);
  public Object result;public Throwable error;
  Request(String k,Object c,Object a){kind=k;context=c;arg=a==null?null:a.toString();onMain=Thread.currentThread()==main;}
  public void finish(Object value,Throwable failure){result=value;error=failure;ready.countDown();}
 }
 public static Object request(String kind,Object context,Object arg){
  Request r=new Request(kind,context,arg);synchronized(allRequests){allRequests.add(r);}
  if(requestImmediate){Object value=immediateValues.containsKey(kind)?immediateValues.get(kind):immediate;raise(value instanceof Throwable?(Throwable)value:null);return value;}
  requests.add(r);
  try {if(!r.ready.await(10,TimeUnit.SECONDS))throw new AssertionError("Unreleased fixture request: "+kind);raise(r.error);return r.result;}
  catch(InterruptedException e){throw new AssertionError(e);}finally{r.returned.countDown();}
 }
 public static Request take(String kind)throws Exception {Request r=requests.poll(10,TimeUnit.SECONDS);if(r==null||!r.kind.equals(kind))throw new AssertionError("Expected fixture request "+kind);return r;}
 public static void step()throws Exception{Runnable r=queue.poll(10,TimeUnit.SECONDS);if(r==null)throw new AssertionError("Expected coroutine dispatch");r.run();}
 public static List<String> ids(List<InstalledPlugin> ps){List<String> ids=new ArrayList<>();for(InstalledPlugin p:ps)ids.add(p.getId());return ids;}
 public static void raise(Throwable t){if(t!=null)Trace.<RuntimeException>unchecked(t);}
 private static <T extends Throwable>void unchecked(Throwable t)throws T{throw(T)t;}
 public static void close(){for(Request r:allRequests)r.ready.countDown();parent.cancel(null);}
}''',
}
