import com.github.tvbox.osc.mobile.plugins.manager.PluginDownloader;
import com.github.tvbox.osc.mobile.plugins.manager.PluginDownloadProgress;
import kotlin.Unit;
import kotlin.ResultKt;
import kotlin.coroutines.*;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.*;
import kotlinx.coroutines.*;
import okhttp3.*;
import okio.*;
import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import javax.json.*;

/** Actual DEX targets and HTTP types; only transport and body delivery are programmed. */
public final class DownloaderHarness20 {
    static final String P="com.github.tvbox.osc.mobile.plugins.manager.";
    static final boolean BUILD20=System.getProperty("downloader.variant","reference").equals("candidate");
    static final String[] BASE_TARGETS={P+"PluginDownloader",P+"PluginDownloadProgress",P+"PluginDownloader$download$1",P+"PluginDownloader$download$4$1",P+"PluginDownloader$download$4$2",P+"PluginDownloader$download$5"};
    static final String[] TARGETS=targets();
    static String[] targets(){List<String> names=new ArrayList<>(Arrays.asList(BASE_TARGETS));if(BUILD20)names.addAll(Arrays.asList(P+"PluginDownloaderKt",P+"PluginDownloader$download$4$1$1",P+"PluginDownloader$download$5$1",P+"$$ExternalSynthetic$kp$c5b6eb96555ceb4fac6f8baf295a1fb5"));return names.toArray(new String[0]);}
    static void await(CountDownLatch latch,String name){try{if(!latch.await(4,TimeUnit.SECONDS))throw new AssertionError("Timed out: "+name);}catch(InterruptedException e){Thread.currentThread().interrupt();throw new AssertionError(name,e);}}
    static ExecutorService cancelExecutor()throws Exception{return(ExecutorService)Class.forName(P+"PluginDownloaderKt").getMethod("access$getPluginCancelExecutor$p").invoke(null);}
    static void stopExecutor()throws Exception{if(BUILD20){ExecutorService executor=cancelExecutor();executor.shutdown();if(!executor.awaitTermination(4,TimeUnit.SECONDS)){executor.shutdownNow();throw new AssertionError("Cancellation executor did not terminate");}}}
    static final String[] NAMES={"progress-model","constructors","null-factory","urls-invalid","url-request","directory-file","directory-parent-file","temporary-create-failure","null-url","null-directory","factory-failure","enqueue-failure","success-known","success-unknown","success-negative-length","success-exact-limit","success-zero-read","success-negative-eof","success-sync","http-failure","null-body","empty-known","empty-unknown","known-over-limit","unknown-over-limit","length-short","length-long","html","html-subtype","json-allowed","null-content-type","content-type-failure","content-length-failure","stream-open-failure","read-failure","stream-close-failure","read-and-close-failure","response-close-failure","response-close-error","progress-initial-failure","progress-middle-failure","progress-final-failure","progress-error","write-failure","failure-callback","failure-sync","cancel-before-failure","cancel-before-response","cancel-during-read","cancel-at-final-progress","cancel-after-success","callback-null-arguments","cancel-handler","finished-waiter","invalid-labels"};
    static final String[] EXTRA_NAMES={"callback-signatures","cancel-blocking-rendezvous","cancel-runnable-error","cancel-executor-identity","cancel-finished-timeout"};
    static List<Object> list(Object... a){return Arrays.asList(a);}
    static List<String> typeNames(Class<?>... types){List<String> names=new ArrayList<>();for(Class<?> type:types)names.add(type.getName());return names;}
    static Map<String,Object> map(Object... a){Map<String,Object> r=new LinkedHashMap<>();for(int i=0;i<a.length;i+=2)r.put((String)a[i],a[i+1]);return r;}
    static Object field(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f.get(o);}
    static void set(Object o,String n,Object v)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);f.set(o,v);}
    interface Action{Object run()throws Throwable;}
    static Throwable thrown(Action a){try{a.run();return null;}catch(Throwable e){while(e instanceof InvocationTargetException)e=e.getCause();return e;}}
    static String type(Throwable t){return t==null?null:t.getClass().getName();}
    static Object error(Throwable t){if(t==null)return null;List<Object> s=new ArrayList<>();for(Throwable x:t.getSuppressed())s.add(error(x));return list(type(t),t instanceof NullPointerException?null:t.getMessage(),s);}
    @SuppressWarnings("unchecked") static <T extends Throwable> void raise(Throwable e)throws T{throw(T)e;}
    static JsonValue json(Object x){if(x==null)return JsonValue.NULL;if(x instanceof Boolean)return(Boolean)x?JsonValue.TRUE:JsonValue.FALSE;if(x instanceof String)return Json.createArrayBuilder().add((String)x).build().get(0);if(x instanceof Number)return Json.createArrayBuilder().add(new java.math.BigDecimal(x.toString())).build().get(0);if(x instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?>e:((Map<?,?>)x).entrySet())b.add((String)e.getKey(),json(e.getValue()));return b.build();}if(x instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object a:(Iterable<?>)x)b.add(json(a));return b.build();}throw new AssertionError("Nonportable value "+x.getClass());}

    static final class CheckedLoader extends URLClassLoader {
        final String[] paths;final Map<String,String> origins=new TreeMap<>();
        CheckedLoader(URL[] urls,String[] paths){super(urls,null);this.paths=paths;}
        protected Class<?> loadClass(String n,boolean resolve)throws ClassNotFoundException{
            Class<?> c=super.loadClass(n,resolve);int wanted=-1;
            if(Arrays.asList(TARGETS).contains(n))wanted=0;
            else if(n.startsWith("okhttp3.")||n.startsWith("okio.")||n.contains("$$ExternalSynthetic"))wanted=1;
            else if(n.startsWith("kotlinx.coroutines."))wanted=3;
            else if(n.startsWith("kotlin."))wanted=2;
            else if(n.startsWith("DownloaderHarness20"))wanted=4;
            else if(n.startsWith("javax.json.")||n.startsWith("org.glassfish.json."))wanted=5;
            if(wanted>=0)try{String actual=new File(c.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalPath();if(!actual.equals(paths[wanted]))throw new AssertionError("Wrong CodeSource "+n+" "+actual);origins.put(n,actual);}catch(Exception e){throw new AssertionError(e);}
            return c;
        }
    }
    static final class Completion implements Continuation<Object>{
        final CoroutineContext context;volatile Object result;volatile int resumes;boolean fileAtResume,finishedAtResume;Env env;
        final CountDownLatch resumed=new CountDownLatch(1);
        Completion(CoroutineContext c){context=c;}
        public CoroutineContext getContext(){return context;}
        public void resumeWith(Object value){result=value;resumes++;if(env!=null){env.events.add("resume");fileAtResume=env.temporary!=null&&env.temporary.exists();finishedAtResume=env.finished()!=null&&env.finished().isCompleted();}resumed.countDown();}
        Throwable failure(){return thrown(()->{ResultKt.throwOnFailure(result);return null;});}
    }
    static final class Data extends InputStream {
        final Env e;int position,calls,maxRequested;boolean closed;long lengthAtClose=-1;String fail="";boolean zeroFirst,negativeEnd;
        Data(Env e){this.e=e;}
        public int read(){throw new AssertionError("Expected bulk read");}
        public int read(byte[] bytes,int off,int len)throws IOException{
            calls++;maxRequested=Math.max(maxRequested,len);e.events.add("read");
            if(e.cancelOnRead&&position>0)e.job.cancel(new CancellationException("fixture-cancel"));
            if(fail.equals("read"))throw new IOException("read-failure");
            if(zeroFirst&&calls==1)return 0;
            if(position>=e.bytes.length)return negativeEnd?-2:-1;
            int n=Math.min(Math.min(len,e.chunk),e.bytes.length-position);System.arraycopy(e.bytes,position,bytes,off,n);position+=n;return n;
        }
        public void close()throws IOException{closed=true;lengthAtClose=e.temporary.length();e.events.add("stream-close");if(fail.equals("close")||fail.equals("both"))throw new IOException("stream-close-failure");}
    }
    static final class Body extends ResponseBody {
        final Env e;final BufferedSource source;
        Body(Env e){this.e=e;source=(BufferedSource)java.lang.reflect.Proxy.newProxyInstance(DownloaderHarness20.class.getClassLoader(),new Class<?>[]{BufferedSource.class},(o,m,a)->{
            if(m.getName().equals("inputStream")){if(e.bodyFailure.equals("open"))throw new IllegalStateException("stream-open-failure");return e.data;}
            if(m.getName().equals("close"))return null;
            if(m.getName().equals("toString"))return "ControlledBufferedSource";
            throw new AssertionError("Unexpected body source method "+m.getName());});}
        public MediaType contentType(){if(e.bodyFailure.equals("type"))throw new IllegalStateException("content-type-failure");return e.media==null?null:MediaType.parse(e.media);}
        public long contentLength(){if(e.bodyFailure.equals("length"))throw new IllegalStateException("content-length-failure");return e.length;}
        public BufferedSource source(){return source;}
        public void close(){e.events.add("response-close");e.bodyClosed=true;e.resumesAtBodyClose=e.completion.resumes;e.fileAtBodyClose=e.temporary.exists();if(e.bodyFailure.equals("response"))throw new IllegalStateException("response-close-failure");if(e.bodyFailure.equals("response-error"))throw new AssertionError("response-close-error");}
    }
    static final class FakeCall implements Call {
        final Env e;final Request request;Callback callback;volatile boolean canceled;boolean executed;volatile int cancelCount;volatile Thread cancelThread;
        final CountDownLatch cancelEntered=new CountDownLatch(1),cancelExited=new CountDownLatch(1);
        FakeCall(Env e,Request r){this.e=e;request=r;}
        public Request request(){return request;}
        public Response execute(){throw new AssertionError("Synchronous network execute called");}
        public void enqueue(Callback c){executed=true;callback=c;e.events.add("enqueue");if(e.enqueueFailure)throw new IllegalStateException("enqueue-failure");if(e.sync){if(e.failCallback)c.onFailure(this,new IOException("call-failure"));else c.onResponse(this,e.response());}}
        public void cancel(){cancelThread=Thread.currentThread();canceled=true;cancelCount++;e.events.add("cancel");cancelEntered.countDown();try{if(e.blockCancel)await(e.cancelRelease,"release Call.cancel");if(e.throwCancel)throw new AssertionError("fixture-cancel-failure");}finally{cancelExited.countDown();}}
        void awaitCancel(){await(cancelExited,"Call.cancel finished");}
        public boolean isExecuted(){return executed;}
        public boolean isCanceled(){return canceled;}
        public FakeCall clone(){return new FakeCall(e,request);}
        public Timeout timeout(){return Timeout.NONE;}
    }
    static final class Env {
        final File directory;File temporary;final CompletableJob job=JobKt.Job((Job)null);final Completion completion=new Completion(job);
        final List<String> events=Collections.synchronizedList(new ArrayList<>());final List<Object> progress=new ArrayList<>();final List<Long> lengthsAtProgress=new ArrayList<>();
        final CountDownLatch cancelRelease=new CountDownLatch(1);
        FakeCall call;Request request;PluginDownloader downloader;Data data;Object returned;Throwable initial,callbackThrown;
        byte[] bytes={1,2,3};long length=3,max=20;int chunk=65536,status=200,resumesAtBodyClose=-1;String media="application/octet-stream",bodyFailure="",progressFailure="";
        boolean sync,failCallback,enqueueFailure,factoryFailure,nullBody,bodyClosed,fileAtBodyClose,cancelOnRead,cancelOnFinal,breakOutput,blockCancel,throwCancel;
        Env(File directory){this.directory=directory;completion.env=this;data=new Data(this);}
        Call.Factory factory(){return r->{events.add("newCall");request=r;File[] files=directory.listFiles((dir,n)->n.startsWith("plugin-")&&n.endsWith(".download"));if(files!=null&&files.length==1)temporary=files[0];if(factoryFailure)throw new IllegalStateException("factory-failure");call=new FakeCall(this,r);return call;};}
        CancellableContinuation<?> continuation(){if(call==null||call.callback==null)return null;try{return(CancellableContinuation<?>)field(call.callback,"$continuation");}catch(Exception x){throw new AssertionError(x);}}
        CompletableDeferred<?> finished(){if(call==null||call.callback==null)return null;try{return(CompletableDeferred<?>)field(call.callback,"$finished");}catch(Exception x){throw new AssertionError(x);}}
        Object onProgress(PluginDownloadProgress p){progress.add(list(p.getReceived(),p.getTotal()));lengthsAtProgress.add(temporary.length());events.add(p.getReceived()==0?"progress-initial":data.closed?"progress-final":"progress-middle");
            if(breakOutput&&progress.size()==1){if(!temporary.delete()||!temporary.mkdir())throw new AssertionError("Output failure fixture setup");}
            String phase=p.getReceived()==0?"initial":data.closed?"final":"middle";
            if(phase.equals(progressFailure))DownloaderHarness20.<RuntimeException>raise(new IOException("progress-"+phase+"-failure"));
            if(progressFailure.equals("error")&&p.getReceived()==0)throw new AssertionError("progress-error");
            if(cancelOnFinal&&data.closed)job.cancel(new CancellationException("fixture-cancel"));
            return Unit.INSTANCE;
        }
        void start(String address,File dir){downloader=new PluginDownloader(factory(),max);initial=thrown(()->{returned=downloader.download(address,dir,(Function1<PluginDownloadProgress,Unit>)p->{onProgress(p);return Unit.INSTANCE;},completion);return null;});}
        void start(){start("  http://EXAMPLE.test:80/a?b=c#frag  ",directory);}
        Response response(){return new Response.Builder().request(request).protocol(Protocol.HTTP_1_1).code(status).message("fixture").body(nullBody?null:new Body(this)).build();}
        void respond(){callbackThrown=thrown(()->{call.callback.onResponse(call,response());return null;});}
        void failure(){callbackThrown=thrown(()->{call.callback.onFailure(call,new IOException("call-failure"));return null;});}
        Throwable resultFailure(){return initial!=null?initial:completion.resumes>0?completion.failure():null;}
        int fileCount(){File[] f=directory.listFiles();return f==null?0:f.length;}
    }

    public static final class Scenario {
        static final Map<String,Object> actual=new LinkedHashMap<>(),expected=new LinkedHashMap<>();
        static void check(String key,Object a,Object e){actual.put(key,a);expected.put(key,e);}
        static void result(Env e,String type,String message){check("initial-exception",DownloaderHarness20.type(e.initial),null);check("completion-count",e.completion.resumes,1);Throwable failure=e.resultFailure();check("result-type",DownloaderHarness20.type(failure),type);if(message!=null)check("result-message",failure==null?null:failure.getMessage(),message);}
        static Env env(File root,String name){return new Env(new File(root,name));}
        static void success(Env e,Long total)throws Exception{
            result(e,null,null);check("callback-throw",type(e.callbackThrown),null);check("result-is-temp",e.completion.result==field(e.call.callback,"$temporary"),true);check("file-present",e.temporary.isFile(),true);check("file-bytes",Arrays.equals(Files.readAllBytes(e.temporary.toPath()),e.bytes),true);
            check("finished",e.finished().isCompleted(),true);check("stream-closed",e.data.closed,true);check("body-closed",e.bodyClosed,true);check("resume-before-response-close",e.resumesAtBodyClose,1);check("stream-close-before-resume",e.events.indexOf("stream-close")<e.events.indexOf("resume"),true);
            check("initial-progress",e.progress.get(0),list(0L,total));check("final-progress",e.progress.get(e.progress.size()-1),list((long)e.bytes.length,total));
            boolean ordered=true;long last=-1;for(Object o:e.progress){List<?> p=(List<?>)o;long received=((Number)p.get(0)).longValue();ordered&=received>=last&&received<=e.bytes.length&&Objects.equals(p.get(1),total);last=received;}check("progress-valid",ordered,true);check("read-buffer",e.data.maxRequested,65536);check("file-name",e.temporary.getName().startsWith("plugin-")&&e.temporary.getName().endsWith(".download"),true);
        }
        static void responseCase(String name,File root)throws Exception{
            Env e=env(root,name);String failureType=null,message=null;Long total=3L;boolean success=true;
            if(name.equals("success-unknown")){e.length=-1;total=null;}
            if(name.equals("success-negative-length")){e.length=-2;total=null;}
            if(name.equals("success-exact-limit"))e.max=3;
            if(name.equals("success-zero-read"))e.data.zeroFirst=true;
            if(name.equals("success-negative-eof"))e.data.negativeEnd=true;
            if(name.equals("success-sync"))e.sync=true;
            if(name.equals("http-failure")){e.status=404;message="下载失败（HTTP 404）";}
            if(name.equals("null-body")){e.nullBody=true;message="下载内容为空";}
            if(name.startsWith("empty-")){e.bytes=new byte[0];e.length=name.equals("empty-known")?0:-1;message="下载内容为空";}
            if(name.equals("known-over-limit")){e.max=2;message="插件文件过大";}
            if(name.equals("unknown-over-limit")){e.length=-1;e.max=4;e.bytes=new byte[]{1,2,3,4,5,6};e.chunk=3;message="插件文件过大";}
            if(name.equals("length-short")){e.length=4;message="下载不完整，请重试";}
            if(name.equals("length-long")){e.length=2;message="下载不完整，请重试";}
            if(name.equals("html")||name.equals("html-subtype")){e.media=name.equals("html")?"text/HTML":"application/xhtml+xml";message="链接返回的是网页，请填写插件文件的直接下载链接";}
            if(name.equals("json-allowed"))e.media="application/json";
            if(name.equals("null-content-type"))e.media=null;
            if(name.equals("content-type-failure")){e.bodyFailure="type";failureType="java.lang.IllegalStateException";message="content-type-failure";}
            if(name.equals("content-length-failure")){e.bodyFailure="length";failureType="java.lang.IllegalStateException";message="content-length-failure";}
            if(name.equals("stream-open-failure")){e.bodyFailure="open";failureType="java.lang.IllegalStateException";message="stream-open-failure";}
            if(name.equals("read-failure")){e.data.fail="read";message="read-failure";}
            if(name.equals("stream-close-failure")){e.data.fail="close";message="stream-close-failure";}
            if(name.equals("read-and-close-failure")){e.data.fail="both";e.progressFailure="middle";e.bodyFailure="response";message="progress-middle-failure";}
            if(name.equals("response-close-failure"))e.bodyFailure="response";
            if(name.equals("response-close-error"))e.bodyFailure="response-error";
            if(name.startsWith("progress-")&&name.endsWith("-failure")){e.progressFailure=name.split("-")[1];message="progress-"+e.progressFailure+"-failure";}
            if(name.equals("progress-error"))e.progressFailure="error";
            if(name.equals("write-failure")){e.breakOutput=true;failureType="java.io.FileNotFoundException";}
            success=message==null&&failureType==null&&!name.equals("progress-error");if(!success&&failureType==null)failureType="java.io.IOException";
            e.start();
            if(!e.sync){check("suspended",e.returned==IntrinsicsKt.getCOROUTINE_SUSPENDED(),true);check("before-callback-resumes",e.completion.resumes,0);check("temp-before-callback",e.temporary.isFile(),true);e.respond();}
            else{check("synchronous-return",e.returned==field(e.call.callback,"$temporary"),true);check("no-resume-for-sync",e.completion.resumes,0);e.completion.result=e.returned;e.completion.resumes=1;}
            if(name.equals("progress-error")){
                check("callback-error",type(e.callbackThrown),"java.lang.AssertionError");check("not-auto-resumed",e.completion.resumes,0);check("finally-finished",e.finished().isCompleted(),true);check("finally-deleted",e.temporary.exists(),false);e.job.cancel(new CancellationException("fixture-cancel"));check("cancel-releases-pending",e.completion.resumes,1);return;
            }
            if(success){
                if(e.sync){check("file-bytes",Arrays.equals(Files.readAllBytes(e.temporary.toPath()),e.bytes),true);check("finished",e.finished().isCompleted(),true);check("body-closed",e.bodyClosed,true);}
                else success(e,total);
                check("callback-throw",type(e.callbackThrown),name.equals("response-close-error")?"java.lang.AssertionError":null);
            }else{
                result(e,failureType,message);check("callback-throw",type(e.callbackThrown),null);check("temporary-removed",e.temporary.exists(),false);check("finished",e.finished().isCompleted(),true);
                if(name.equals("known-over-limit"))check("preflight-no-read",e.data.calls,0);
                if(name.equals("unknown-over-limit"))check("reject-chunk-before-write",e.data.lengthAtClose,3L);
                if(name.equals("read-and-close-failure")){Throwable t=e.resultFailure();check("suppressed-types",list(type(t.getSuppressed()[0]),type(t.getSuppressed()[1])),list("java.io.IOException","java.lang.IllegalStateException"));}
                if(name.equals("null-body"))check("null-body-close-suppressed",type(e.resultFailure().getSuppressed()[0]),"java.lang.IllegalStateException");
            }
        }
        static Object synthetic(Call.Factory f,long max,int mask)throws Exception{return PluginDownloader.class.getConstructor(Call.Factory.class,long.class,int.class,kotlin.jvm.internal.DefaultConstructorMarker.class).newInstance(f,max,mask,null);}
        static void basics(String name,File root)throws Exception{
            Env e=env(root,name);
            if(name.equals("progress-model")){for(long n:new long[]{-1,0,Long.MIN_VALUE,Long.MAX_VALUE})for(Long total:new Long[]{null,-1L,0L,9L}){PluginDownloadProgress p=new PluginDownloadProgress(n,total);String k=n+":"+total;check(k+"-values",list(p.getReceived(),p.getTotal()),list(n,total));check(k+"-equal",p.equals(new PluginDownloadProgress(n,total)),true);check(k+"-hash",p.hashCode(),31*Long.hashCode(n)+(total==null?0:total.hashCode()));check(k+"-string",p.toString(),"PluginDownloadProgress(received="+n+", total="+total+")");check(k+"-other",p.equals("other")||p.equals(null)||p.equals(new PluginDownloadProgress(n^1,total)),false);}return;}
            if(name.equals("constructors")){for(int mask=0;mask<4;mask++){Object d=synthetic(e.factory(),-7,mask);check("max-"+mask,field(d,"maxBytes"),(mask&2)!=0?268435456L:-7L);if((mask&1)!=0){OkHttpClient c=(OkHttpClient)field(d,"calls");check("client-"+mask,list(c.connectTimeoutMillis(),c.readTimeoutMillis(),c.followRedirects()),list(15000,30000,true));}}return;}
            if(name.equals("null-factory")){check("exception",type(thrown(()->new PluginDownloader(null,1))),"java.lang.NullPointerException");return;}
            if(name.equals("urls-invalid")){for(String url:new String[]{"","  ","ftp://example.test/a","file:///tmp/a","not a url"}){Env x=env(root,"url"+actual.size());x.start(url,x.directory);check("url-"+actual.size(),list(type(x.initial),x.initial.getMessage(),x.directory.exists()),list("java.lang.IllegalArgumentException","请输入有效的 HTTP 或 HTTPS 下载链接",false));}return;}
            if(name.equals("directory-file")){root.mkdirs();Files.write(e.directory.toPath(),new byte[]{1});e.start();check("error",list(type(e.initial),e.initial.getMessage()),list("java.lang.IllegalStateException","无法创建下载目录"));check("no-network",e.request==null,true);return;}
            if(name.equals("directory-parent-file")){root.mkdirs();File parent=new File(root,"file-parent");Files.write(parent.toPath(),new byte[]{1});e.start("http://example.test/a",new File(parent,"child"));check("error",type(e.initial),"java.lang.IllegalStateException");return;}
            if(name.equals("temporary-create-failure")){File fake=new File(root,"absent"){public boolean isDirectory(){return true;}};e.start("http://example.test/a",fake);check("error",type(e.initial),"java.io.IOException");check("no-network",e.request==null,true);return;}
            if(name.equals("null-url")||name.equals("null-directory")){e.start(name.equals("null-url")?null:"http://example.test/a",name.equals("null-directory")?null:e.directory);check("error",type(e.initial),"java.lang.NullPointerException");check("no-network",e.request==null,true);return;}
            if(name.equals("factory-failure")||name.equals("enqueue-failure")){e.factoryFailure=name.equals("factory-failure");e.enqueueFailure=!e.factoryFailure;e.start();check("error",list(type(e.initial),e.initial.getMessage()),list("java.lang.IllegalStateException",name));check("temp-cleaned",e.temporary.exists(),false);return;}
            if(name.equals("url-request")){e.start();check("request",list(e.request.url().toString(),e.request.method(),e.request.headers().size(),e.request.body()),list("http://example.test/a?b=c#frag","GET",0,null));e.failure();check("cleanup",e.fileCount(),0);return;}
            throw new AssertionError(name);
        }
        static void callbacks(String name,File root)throws Exception{
            Env e=env(root,name);e.start();
            if(name.equals("callback-null-arguments")){check("null-call",type(thrown(()->{e.call.callback.onFailure(null,new IOException());return null;})),"java.lang.NullPointerException");check("null-error",type(thrown(()->{e.call.callback.onFailure(e.call,null);return null;})),"java.lang.NullPointerException");check("null-response",type(thrown(()->{e.call.callback.onResponse(e.call,null);return null;})),"java.lang.NullPointerException");check("no-finish-for-null",e.finished().isCompleted(),false);e.failure();return;}
            if(name.equals("cancel-handler")){Class<?> cls=Class.forName(P+"PluginDownloader$download$4$1");Object h=BUILD20?cls.getConstructor(PluginDownloader.class,Call.class).newInstance(e.downloader,e.call):cls.getConstructor(Call.class).newInstance(e.call);((Function1)h).invoke(null);e.call.awaitCancel();check("cancel-null-cause",e.call.cancelCount,1);check("cancel-thread-is-caller",e.call.cancelThread==Thread.currentThread(),!BUILD20);if(BUILD20){check("cancel-thread-name",e.call.cancelThread.getName(),"plugin-cancel");check("cancel-thread-daemon",e.call.cancelThread.isDaemon(),true);}check("bridge-cast",type(thrown(()->((Function1)h).invoke("wrong"))),"java.lang.ClassCastException");e.failure();return;}
            if(name.startsWith("cancel-")){
                if(name.equals("cancel-during-read")){e.cancelOnRead=true;e.chunk=1;e.respond();}
                else if(name.equals("cancel-at-final-progress")){e.cancelOnFinal=true;e.respond();}
                else if(name.equals("cancel-after-success")){e.respond();e.job.cancel(new CancellationException("fixture-cancel"));success(e,3L);check("completed-call-not-cancelled",e.call.cancelCount,0);return;}
                else{e.job.cancel(new CancellationException("fixture-cancel"));e.call.awaitCancel();check("waits-for-finished",e.completion.resumes,0);check("file-kept-until-callback",e.temporary.exists(),true);check("call-cancelled",e.call.cancelCount,1);if(name.equals("cancel-before-response"))e.respond();else e.failure();}
                e.call.awaitCancel();result(e,"java.util.concurrent.CancellationException","fixture-cancel");check("finished",e.finished().isCompleted(),true);check("file-removed",e.temporary.exists(),false);check("only-one-cancel",e.call.cancelCount,1);check("cancel-thread-is-caller",e.call.cancelThread==Thread.currentThread(),!BUILD20);if(BUILD20){check("cancel-thread-name",e.call.cancelThread.getName(),"plugin-cancel");check("cancel-thread-daemon",e.call.cancelThread.isDaemon(),true);}return;
            }
            e.failure();result(e,"java.io.IOException","call-failure");check("deleted-before-resume",e.completion.fileAtResume,false);check("finished-before-resume",e.completion.finishedAtResume,true);check("no-progress",e.progress.size(),0);check("files",e.fileCount(),0);
        }
        static void coroutines(String name,File root)throws Exception{
            if(name.equals("finished-waiter")){CompletableDeferred<Object> d=CompletableDeferredKt.CompletableDeferred((Job)null);Completion c=new Completion(EmptyCoroutineContext.INSTANCE);Object waiter=Class.forName(P+"PluginDownloader$download$5").getConstructor(CompletableDeferred.class,Continuation.class).newInstance(d,c);Object result=((Function2)waiter).invoke(null,c);check("waiter-suspends",result==IntrinsicsKt.getCOROUTINE_SUSPENDED(),true);check("not-resumed",c.resumes,0);d.complete(Unit.INSTANCE);check("waiter-resumed",c.resumes,1);check("waiter-unit",c.result==Unit.INSTANCE,true);return;}
            Env e=env(root,name);PluginDownloader downloader=new PluginDownloader(e.factory(),20);Completion c=new Completion(EmptyCoroutineContext.INSTANCE);Class<?> cls=Class.forName(P+"PluginDownloader$download$1");Object cont=cls.getConstructor(PluginDownloader.class,Continuation.class).newInstance(downloader,c);set(cont,"label",99);check("download-label",type(thrown(()->cls.getMethod("invokeSuspend",Object.class).invoke(cont,Unit.INSTANCE))),"java.lang.IllegalStateException");CompletableDeferred<Object> d=CompletableDeferredKt.CompletableDeferred((Job)null);Class<?> w=Class.forName(P+"PluginDownloader$download$5");Object waiter=w.getConstructor(CompletableDeferred.class,Continuation.class).newInstance(d,c);set(waiter,"label",99);check("waiter-label",type(thrown(()->w.getMethod("invokeSuspend",Object.class).invoke(waiter,Unit.INSTANCE))),"java.lang.IllegalStateException");
        }
        static Object handler(Env e)throws Exception{Class<?> cls=Class.forName(P+"PluginDownloader$download$4$1");return BUILD20?cls.getConstructor(PluginDownloader.class,Call.class).newInstance(e.downloader,e.call):cls.getConstructor(Call.class).newInstance(e.call);}
        static void executorCases(String name,File root)throws Exception{
            Env e=env(root,name);e.start();
            if(name.equals("cancel-finished-timeout")){
                e.job.cancel(new CancellationException("fixture-cancel"));e.call.awaitCancel();
                if(BUILD20)await(e.completion.resumed,"real coroutine finished-wait timeout");
                check("resumes-before-callback",e.completion.resumes,BUILD20?1:0);check("finished-before-late-callback",e.finished().isCompleted(),false);check("file-before-late-callback",e.temporary.exists(),!BUILD20);
                if(BUILD20)result(e,"java.util.concurrent.CancellationException","fixture-cancel");
                e.failure();result(e,"java.util.concurrent.CancellationException","fixture-cancel");check("finished-after-late-callback",e.finished().isCompleted(),true);check("file-cleaned",e.temporary.exists(),false);check("only-one-resume",e.completion.resumes,1);return;
            }
            if(name.equals("callback-signatures")){
                Class<?> callback=Class.forName(P+"PluginDownloader$download$4$2");
                check("response-callback-constructor",callback.getConstructors().length,1);
                check("response-callback-parameters",typeNames(callback.getConstructors()[0].getParameterTypes()),typeNames(File.class,CompletableDeferred.class,CancellableContinuation.class,PluginDownloader.class,Function1.class));
                Class<?> cancel=Class.forName(P+"PluginDownloader$download$4$1");
                check("cancellation-handler-constructor",cancel.getConstructors().length,1);
                check("cancellation-handler-parameters",typeNames(cancel.getConstructors()[0].getParameterTypes()),BUILD20?typeNames(PluginDownloader.class,Call.class):typeNames(Call.class));
                e.failure();return;
            }
            if(name.equals("cancel-executor-identity")){
                if(BUILD20){ExecutorService first=cancelExecutor();check("executor-cached",first==cancelExecutor(),true);check("executor-open",first.isShutdown(),false);CountDownLatch ran=new CountDownLatch(1);Thread[] thread=new Thread[1];first.execute(()->{thread[0]=Thread.currentThread();ran.countDown();});await(ran,"executor thread factory");check("executor-thread-name",thread[0].getName(),"plugin-cancel");check("executor-thread-daemon",thread[0].isDaemon(),true);check("executor-thread-distinct",thread[0]!=Thread.currentThread(),true);}else check("legacy-no-executor-class",type(thrown(()->Class.forName(P+"PluginDownloaderKt"))),"java.lang.ClassNotFoundException");
                e.failure();return;
            }
            if(name.equals("cancel-runnable-error")){
                e.throwCancel=true;Object h=handler(e);Throwable failure=thrown(()->((Function1)h).invoke(null));e.call.awaitCancel();
                check("handler-error",type(failure),BUILD20?null:"java.lang.AssertionError");check("cancel-exactly-once",e.call.cancelCount,1);
                if(BUILD20){Env direct=env(root,name+"-direct");direct.start();direct.throwCancel=true;Runnable runnable=(Runnable)Class.forName(P+"PluginDownloader$download$4$1$1").getConstructor(PluginDownloader.class,Call.class).newInstance(direct.downloader,direct.call);check("runnable-catches-error",type(thrown(()->{runnable.run();return null;})),null);check("direct-cancel-exactly-once",direct.call.cancelCount,1);direct.failure();CountDownLatch alive=new CountDownLatch(1);cancelExecutor().execute(alive::countDown);await(alive,"executor survives cancellation error");check("executor-survived",alive.getCount(),0L);}
                e.failure();result(e,"java.io.IOException","call-failure");check("temp-cleaned",e.temporary.exists(),false);return;
            }
            if(!name.equals("cancel-blocking-rendezvous"))throw new AssertionError(name);
            e.blockCancel=true;CountDownLatch callerReturned=new CountDownLatch(1);Throwable[] callerFailure=new Throwable[1];
            Thread caller=new Thread(()->{try{e.job.cancel(new CancellationException("fixture-cancel"));}catch(Throwable failure){callerFailure[0]=failure;}finally{callerReturned.countDown();}},"cancellation-caller");caller.setDaemon(true);caller.start();
            try{
                await(e.call.cancelEntered,"Call.cancel entered");if(BUILD20)await(callerReturned,"asynchronous cancellation caller returned");
                check("caller-returned-while-cancel-blocked",callerReturned.getCount()==0,BUILD20);
                check("cancel-remains-blocked",e.call.cancelExited.getCount(),1L);
                check("cancel-runs-on-caller",e.call.cancelThread==caller,!BUILD20);
                if(BUILD20){check("worker-name",e.call.cancelThread.getName(),"plugin-cancel");check("worker-daemon",e.call.cancelThread.isDaemon(),true);}
                check("completion-waits-before-callback",e.completion.resumes,0);check("file-kept-before-callback",e.temporary.exists(),true);check("finished-waits-before-callback",e.finished().isCompleted(),false);
                e.failure();check("finished-after-callback",e.finished().isCompleted(),true);
                check("completion-before-cancel-release",e.completion.resumes,BUILD20?1:0);
                check("cancel-still-blocked-after-callback",e.call.cancelExited.getCount(),1L);
            }finally{e.cancelRelease.countDown();e.call.awaitCancel();await(callerReturned,"cancellation caller finished");}
            check("caller-error",type(callerFailure[0]),null);result(e,"java.util.concurrent.CancellationException","fixture-cancel");check("temp-cleaned",e.temporary.exists(),false);check("cancel-exactly-once",e.call.cancelCount,1);
        }
        public static Map<String,Object> run(String name,String directory)throws Exception{
            File root=new File(directory);root.mkdirs();
            try{
            if(Arrays.asList(EXTRA_NAMES).contains(name))executorCases(name,root);
            else if(name.equals("finished-waiter")||name.equals("invalid-labels"))coroutines(name,root);
            else if(name.startsWith("cancel-")||name.equals("failure-callback")||name.equals("callback-null-arguments"))callbacks(name,root);
            else if(name.equals("failure-sync")){Env e=env(root,name);e.sync=true;e.failCallback=true;e.start();check("direct-failure",list(type(e.initial),e.initial.getMessage()),list("java.io.IOException","call-failure"));check("no-resume",e.completion.resumes,0);check("temp-deleted",e.temporary.exists(),false);}
            else if(name.startsWith("success-")||name.startsWith("http-")||name.equals("null-body")||name.startsWith("empty-")||name.startsWith("known-")||name.startsWith("unknown-")||name.startsWith("length-")||name.startsWith("html")||name.equals("json-allowed")||name.equals("null-content-type")||name.startsWith("content-")||name.startsWith("stream-")||name.startsWith("read-")||name.startsWith("response-")||name.startsWith("progress-")&&!name.equals("progress-model")||name.equals("write-failure"))responseCase(name,root);
            else basics(name,root);
            return map("name",name,"actual",actual,"expected",expected);
            }finally{stopExecutor();}
        }
    }
    public static void main(String[] args)throws Exception{
        String[] entries=System.getProperty("java.class.path").split(File.pathSeparator);URL[] urls=new URL[entries.length];for(int i=0;i<urls.length;i++)urls[i]=new File(entries[i]).toURI().toURL();String[] paths=new String[6];for(int i=0;i<4;i++)paths[i]=new File(args[i+1]).getCanonicalPath();paths[4]=new File(entries[0]).getCanonicalPath();paths[5]=new File(entries[entries.length-1]).getCanonicalPath();List<Object> cases=new ArrayList<>();Map<String,String> origins=new TreeMap<>();
        if(Boolean.getBoolean("downloader.negative-origins")){
            String[] probes={TARGETS[0],"okhttp3.Request","kotlin.Unit","kotlinx.coroutines.Job"};List<Object> rejected=new ArrayList<>();
            for(int i=0;i<probes.length;i++){String[] wrong=paths.clone();wrong[i]=paths[4];try(CheckedLoader loader=new CheckedLoader(urls,wrong)){try{Class.forName(probes[i],false,loader);throw new AssertionError("Origin negative control was accepted");}catch(AssertionError expected){if(expected.getMessage()==null||!expected.getMessage().startsWith("Wrong CodeSource "))throw expected;rejected.add(probes[i]);}}}
            Files.write(Paths.get(args[0]),json(map("rejectedOrigins",rejected)).toString().getBytes(StandardCharsets.UTF_8));return;
        }
        List<String> names=new ArrayList<>(Arrays.asList(NAMES));names.addAll(Arrays.asList(EXTRA_NAMES));
        for(String name:names){String filter=System.getProperty("downloader.case","");if(!filter.isEmpty()&&!filter.equals(name))continue;System.out.println("case "+name);try(CheckedLoader loader=new CheckedLoader(urls,paths)){for(String target:TARGETS)Class.forName(target,false,loader);FutureTask<Object> task=new FutureTask<>(()->{try{return loader.loadClass("DownloaderHarness20$Scenario").getMethod("run",String.class,String.class).invoke(null,name,args[5]);}catch(InvocationTargetException e){throw new AssertionError("Scenario "+name,e.getCause());}});Thread thread=new Thread(task,"downloader-"+name);thread.setDaemon(true);thread.start();cases.add(task.get(15,TimeUnit.SECONDS));origins.putAll(loader.origins);}}
        Files.write(Paths.get(args[0]),json(map("targetOriginsVerified",true,"origins",origins,"cases",cases)).toString().getBytes(StandardCharsets.UTF_8));
    }
}
