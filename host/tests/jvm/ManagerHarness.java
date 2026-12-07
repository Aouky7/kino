import android.app.Application;
import android.net.Uri;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
import com.github.tvbox.osc.mobile.plugins.manager.*;
import com.koreplay.plugins.open.OpenPluginCatalog;
import test.manager.Trace;
import kotlin.*;
import kotlin.coroutines.*;
import kotlin.coroutines.intrinsics.IntrinsicsKt;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.*;
import kotlinx.coroutines.flow.*;
import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;

/** Every Scenario executes the complete actual input DEX in its own parentless loader. */
public final class ManagerHarness {
    static final String P="com.github.tvbox.osc.mobile.plugins.manager.";
    static final String[] SUFFIX={"download$1","install$1","installAll$2","installAll$2$installed$1","installPackage$1","installPackage$installed$1","perform$2","refresh$1","refreshInstalled$1","refreshInstalled$installed$1","remove$1","remove$1$removed$1"};
    static final String[] COMMON={"com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller$InstalledPlugin",P+"PluginOperation",P+"PluginDownloadProgress",P+"$$ExternalSynthetic$kp$d63479d191aaa0bce7afd4885be9136d",P+"$$ExternalSynthetic$kp$5fe12945d17a9525e3afdb75227552d1","okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf"};
    static String[] targets(){List<String> a=new ArrayList<>(Arrays.asList(P+"PluginManagerState",P+"PluginManagerViewModel",P+"PluginManagerViewModelKt"));for(String s:SUFFIX)a.add(P+"PluginManagerViewModel$"+s);return a.toArray(new String[0]);}
    static final String[] NAMES={"state-masks","state-values","state-null-inputs","helper-errors","helper-catalog","vm-init","vm-dismiss","vm-null-inputs","refresh-success","refresh-failure","refresh-cancel","refresh-error","refresh-stale-success","refresh-stale-failure","refresh-catalog-failure","refresh-remember-failure","refresh-immediate","install-success","install-failure","install-refresh-failure","install-immediate","remove-success","remove-false","remove-failure","bulk-empty","bulk-single-distinct","bulk-success","bulk-all-fail","bulk-retry","bulk-cascade","bulk-partial","bulk-duplicate-id","bulk-cancel","bulk-error","perform-sync","perform-resume","perform-exception","perform-resume-exception","perform-cancel","perform-resume-cancel","perform-error","perform-resume-error","perform-busy","cancel-gate","download-success","download-install-failure","download-refresh-failure","download-failure","download-cancel","download-cancel-after-return","download-immediate","download-late-progress","invalid-labels"};
    static List<Object> list(Object... a){return Arrays.asList(a);}
    static Map<String,Object> map(Object... a){Map<String,Object> r=new LinkedHashMap<>();for(int i=0;i<a.length;i+=2)r.put((String)a[i],a[i+1]);return r;}
    static Object snap(Object v){if(v instanceof Map){Map<String,Object> r=new LinkedHashMap<>();for(Map.Entry<?,?> e:((Map<?,?>)v).entrySet())r.put((String)e.getKey(),snap(e.getValue()));return r;}if(v instanceof Iterable){List<Object> r=new ArrayList<>();for(Object x:(Iterable<?>)v)r.add(snap(x));return r;}return v;}
    interface Action{Object run()throws Throwable;}
    static Object outcome(Action a){try{a.run();return "ok";}catch(Throwable e){while(e instanceof InvocationTargetException)e=e.getCause();return e.getClass().getName();}}
    static Map<String,String> origins(String[] names,String expected)throws Exception{Map<String,String> r=new LinkedHashMap<>();File p=new File(expected).getCanonicalFile();for(String n:names){Class<?> c=Class.forName(n,false,ManagerHarness.class.getClassLoader());File at=new File(c.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();if(!p.equals(at))throw new AssertionError("Wrong CodeSource: "+n+" "+at);r.put(n,at.toString());}return r;}
    static JsonValue json(Object x){if(x==null)return JsonValue.NULL;if(x instanceof Boolean)return (Boolean)x?JsonValue.TRUE:JsonValue.FALSE;if(x instanceof String)return Json.createArrayBuilder().add((String)x).build().get(0);if(x instanceof Number)return Json.createArrayBuilder().add(new java.math.BigDecimal(x.toString())).build().get(0);if(x instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?>e:((Map<?,?>)x).entrySet())b.add((String)e.getKey(),json(e.getValue()));return b.build();}if(x instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object i:(Iterable<?>)x)b.add(json(i));return b.build();}throw new AssertionError("Nonportable observation "+x.getClass());}
    static final class Completion implements Continuation<Object>{final CoroutineContext context;Object result;boolean resumed;Completion(CoroutineContext c){context=c;}public CoroutineContext getContext(){return context;}public void resumeWith(Object r){result=r;resumed=true;}}

    public static final class Scenario {
        static final Map<String,Object> actual=new LinkedHashMap<>(),expected=new LinkedHashMap<>();
        static PluginManagerViewModel vm;static Application app;static Continuation<Object> work;
        static void check(String k,Object a,Object e){actual.put(k,snap(a));expected.put(k,snap(e));}
        static InstalledPlugin plugin(String id){return new InstalledPlugin(id,"test-abi","1",new File("/synthetic/"+id),false,"Title-"+id,"");}
        static List<InstalledPlugin> plugins(String... ids){List<InstalledPlugin> r=new ArrayList<>();for(String id:ids)r.add(plugin(id));return r;}
        static Map<String,String> failures(String... kv){Map<String,String> r=new LinkedHashMap<>();for(int i=0;i<kv.length;i+=2)r.put(kv[i],kv[i+1]);return r;}
        static PluginManagerState state(List<InstalledPlugin> ps,boolean loading,PluginOperation op,PluginDownloadProgress p,String message,boolean error,boolean restart,Map<String,String> f){return new PluginManagerState(ps,loading,op,p,message,error,restart,f);}
        static PluginManagerState current(){return (PluginManagerState)vm.getState().getValue();}
        static MutableStateFlow mutable()throws Exception{return (MutableStateFlow)field(vm,"mutableState");}
        static Object field(Object o,String n)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);return f.get(o);}
        static void set(Object o,String n,Object v)throws Exception{Field f=o.getClass().getDeclaredField(n);f.setAccessible(true);f.set(o,v);}
        static Job job()throws Exception{return(Job)field(vm,"operationJob");}
        static Object progress(PluginDownloadProgress p){return p==null?null:list(p.getReceived(),p.getTotal());}
        static Map<String,Object> view(PluginManagerState s){return wanted(Trace.ids(s.getInstalled()),s.getLoading(),s.getOperation().name(),progress(s.getProgress()),s.getMessage(),s.getError(),s.getRestartRequired(),s.getFailures());}
        static Map<String,Object> wanted(Object ids,boolean loading,String op,Object p,Object msg,boolean error,boolean restart,Object f){return map("installed",ids,"loading",loading,"operation",op,"progress",p,"message",msg,"error",error,"restart",restart,"failures",f,"busy",!op.equals("IDLE"));}
        static Object idle(Object msg,boolean error,boolean restart,Object f){return wanted(list(),false,"IDLE",null,msg,error,restart,f);}
        static void stateCheck(String k,Object e){check(k,view(current()),e);}
        static void create(){app=new Application();vm=new PluginManagerViewModel(app);}
        static Trace.Request enter(String kind)throws Exception{Trace.step();Trace.Request r=Trace.take(kind);check("io-"+actual.size(),r.onMain,false);check("context-"+actual.size(),r.context==app,true);return r;}
        static void reply(Trace.Request r,Object value,Throwable error)throws Exception{r.finish(value,error);Trace.step();}
        static void init()throws Exception{create();Trace.Request r=enter("list");reply(r,plugins(),null);Trace.remembered.clear();Trace.failureInputs.clear();}
        static void seed()throws Exception{mutable().setValue(state(plugins(),false,PluginOperation.IDLE,new PluginDownloadProgress(77L,100L),"old",true,false,failures("alpha","old-failure","omega","keep")));}
        static void finishList()throws Exception{Trace.Request r=Trace.take("list");reply(r,plugins(),null);}
        static String installedMessage(String id){return "Title-"+id+"已安装，重新打开应用后生效";}
        static Object resumeFailure(Throwable t){return ResultKt.createFailure(t);}
        static Object syntheticState(Object[] values,int mask)throws Exception{Constructor<?> c=PluginManagerState.class.getDeclaredConstructor(List.class,boolean.class,PluginOperation.class,PluginDownloadProgress.class,String.class,boolean.class,boolean.class,Map.class,int.class,kotlin.jvm.internal.DefaultConstructorMarker.class);return c.newInstance(values[0],values[1],values[2],values[3],values[4],values[5],values[6],values[7],mask,null);}
        static PluginManagerState copy(PluginManagerState source,Object[] v,int mask)throws Exception{Method m=PluginManagerState.class.getDeclaredMethod("copy$default",PluginManagerState.class,List.class,boolean.class,PluginOperation.class,PluginDownloadProgress.class,String.class,boolean.class,boolean.class,Map.class,int.class,Object.class);return(PluginManagerState)m.invoke(null,source,v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],mask,null);}
        static void states(String name)throws Exception{
            Object[] supplied={plugins("alpha"),false,PluginOperation.INSTALLING,new PluginDownloadProgress(7L,9L),"new",true,true,failures("supplied","x")};
            Object[] defaults={plugins(),true,PluginOperation.IDLE,null,null,false,false,failures("boot","b")};
            Trace.bootstrapFailures=failures("boot","b");
            if(name.equals("state-masks")){
                PluginManagerState base=state(plugins("base"),true,PluginOperation.REMOVING,new PluginDownloadProgress(1L,null),"base",false,false,failures("base","f"));
                Object[] baseValues={plugins("base"),true,PluginOperation.REMOVING,new PluginDownloadProgress(1L,null),"base",false,false,failures("base","f")};
                for(int mask=0;mask<256;mask++){
                    Object[] d=supplied.clone(),c=supplied.clone();for(int i=0;i<8;i++)if((mask&(1<<i))!=0){d[i]=defaults[i];c[i]=baseValues[i];}
                    PluginManagerState ds=(PluginManagerState)syntheticState(supplied,mask),cs=copy(base,supplied,mask);
                    check("ctor-"+mask,view(ds),wanted(Trace.ids((List<InstalledPlugin>)d[0]),(Boolean)d[1],((PluginOperation)d[2]).name(),progress((PluginDownloadProgress)d[3]),d[4],(Boolean)d[5],(Boolean)d[6],d[7]));
                    check("copy-"+mask,view(cs),wanted(Trace.ids((List<InstalledPlugin>)c[0]),(Boolean)c[1],((PluginOperation)c[2]).name(),progress((PluginDownloadProgress)c[3]),c[4],(Boolean)c[5],(Boolean)c[6],c[7]));
                }
                check("bootstrap-dynamic-count",Trace.bootstrapCalls,128);
            }else if(name.equals("state-values")){
                List<InstalledPlugin> ps=plugins();Map<String,String> f=failures();PluginManagerState s=state(ps,true,PluginOperation.IDLE,null,null,false,false,f);
                check("list-reference",s.getInstalled()==ps,true);check("map-reference",s.getFailures()==f,true);ps.add(plugin("mutated"));f.put("dynamic","yes");check("mutations",view(s),wanted(list("mutated"),true,"IDLE",null,null,false,false,failures("dynamic","yes")));
                PluginManagerState same=s.copy(ps,true,PluginOperation.IDLE,null,null,false,false,f);check("copy-new",s!=same,true);check("equals-symmetric",s.equals(same)&&same.equals(s)&&s.equals(s),true);check("equals-null-other",!s.equals(null)&&!s.equals("x"),true);check("hash-equal",s.hashCode()==same.hashCode(),true);
                for(PluginOperation op:PluginOperation.values()){PluginManagerState x=state(plugins(),false,op,null,null,false,false,failures());check("busy-"+op,x.getBusy(),op!=PluginOperation.IDLE);}
                for(int i=0;i<8;i++){Object[] v={plugins("other"),false,PluginOperation.DOWNLOADING,new PluginDownloadProgress(3L,4L),"other",true,true,failures("other","y")};PluginManagerState x=copy(s,v,255^(1<<i));check("unequal-field-"+i,s.equals(x),false);}
                PluginManagerState empty=state(plugins(),false,PluginOperation.IDLE,null,"note",true,true,failures("a","b"));int h=plugins().hashCode();h=31*h+1237;h=31*h+PluginOperation.IDLE.hashCode();h=31*h;h=31*h+"note".hashCode();h=31*h+1231;h=31*h+1231;h=31*h+failures("a","b").hashCode();check("hash-formula",empty.hashCode()==h,true);
                check("text",empty.toString(),"PluginManagerState(installed=[], loading=false, operation=IDLE, progress=null, message=note, error=true, restartRequired=true, failures={a=b})");
            }else{
                for(int i:new int[]{0,2,7}){Object[] v=supplied.clone();v[i]=null;check("null-ctor-"+i,outcome(()->syntheticState(v,0)),"java.lang.NullPointerException");PluginManagerState base=(PluginManagerState)syntheticState(supplied,0);check("null-copy-"+i,outcome(()->copy(base,v,0)),"java.lang.NullPointerException");}
                Trace.bootstrapFailures=null;check("bootstrap-null",outcome(()->syntheticState(supplied,128)),"java.lang.NullPointerException");Trace.bootstrapError=new IllegalArgumentException("boot");check("bootstrap-error",outcome(()->syntheticState(supplied,128)),"java.lang.IllegalArgumentException");
            }
        }
        static void helpers(String name)throws Exception{
            if(name.equals("helper-errors")){
                Exception[] errors={new UnknownHostException("ignored"),new java.net.SocketTimeoutException("ignored"),new javax.net.ssl.SSLHandshakeException("ignored"),new java.util.zip.ZipException("ignored"),new IOException("exact"),new Exception(),new Exception(""),new IllegalArgumentException("custom")};
                String[] messages={"无法连接下载地址，请检查链接和网络","下载超时，请重试","下载地址的证书校验失败","文件不是有效的插件包，请检查文件或下载链接","exact","操作失败，请重试","","custom"};
                for(int i=0;i<errors.length;i++)check("message-"+i,PluginManagerViewModelKt.installFailure(errors[i]),messages[i]);
                check("null",outcome(()->PluginManagerViewModelKt.installFailure(null)),"java.lang.NullPointerException");
            }else{check("title",PluginManagerViewModelKt.pluginTitle("alpha"),"Title-alpha");PluginManagerViewModelKt.rememberTitles(plugins("alpha","beta"));check("remember",Trace.remembered,list(list("alpha","beta")));check("title-calls",Trace.titleCalls,list("alpha"));}
        }
        static void refresh(String name)throws Exception{
            init();
            if(name.equals("refresh-immediate")){Trace.requestImmediate=true;Trace.immediateValues.put("list",plugins("alpha"));Completion c=new Completion(Dispatchers.getIO());check("return",vm.refreshInstalled(c)==Unit.INSTANCE,true);check("continuation-not-called",c.resumed,false);check("installed",Trace.ids(current().getInstalled()),list("alpha"));return;}
            vm.refresh();Trace.Request first=enter("list");
            if(name.startsWith("refresh-stale")){
                vm.refresh();Trace.Request newer=enter("list");reply(newer,plugins("new"),null);reply(first,plugins("old"),name.endsWith("failure")?new IOException("old"):null);
                check("installed",Trace.ids(current().getInstalled()),list("new"));check("remember-order",Trace.remembered,name.endsWith("failure")?list(list("new")):list(list("new"),list("old")));
                check("message",current().getMessage(),name.endsWith("failure")?"无法读取已安装插件，请重试":null);check("error",current().getError(),name.endsWith("failure"));return;
            }
            Throwable error=null;
            if(name.equals("refresh-failure"))error=new IOException("io");if(name.equals("refresh-cancel"))error=new java.util.concurrent.CancellationException("cancel");if(name.equals("refresh-error"))error=new AssertionError("fatal");
            if(name.equals("refresh-catalog-failure"))Trace.catalogError=new IllegalArgumentException("catalog");if(name.equals("refresh-remember-failure"))Trace.rememberError=new IllegalArgumentException("remember");
            Trace.catalogFailures=failures("catalog","f");reply(first,plugins("alpha"),error);
            boolean failed=name.equals("refresh-failure")||name.equals("refresh-catalog-failure")||name.equals("refresh-remember-failure");
            if(name.equals("refresh-success"))stateCheck("state",wanted(list("alpha"),false,"IDLE",null,null,false,false,failures("catalog","f")));
            else stateCheck("state",idle(failed?"无法读取已安装插件，请重试":null,failed,false,failures()));
            check("unhandled",Trace.unhandled,name.equals("refresh-error")?list("java.lang.AssertionError"):list());
        }
        static void perform(String name)throws Exception{
            init();seed();boolean suspended=name.contains("resume")||name.equals("perform-busy")||name.equals("cancel-gate");
            Throwable failure=name.endsWith("exception")?new IOException("work-failed"):name.endsWith("cancel")?new java.util.concurrent.CancellationException("cancel"):name.endsWith("error")?new AssertionError("fatal"):null;
            int[] calls={0};vm.perform(PluginOperation.INSTALLING,(Function1<Continuation<Object>,Object>)(c)->{calls[0]++;work=c;if(suspended)return IntrinsicsKt.getCOROUTINE_SUSPENDED();Trace.raise(failure);return Unit.INSTANCE;});
            stateCheck("start",wanted(list(),false,"INSTALLING",null,null,false,false,failures("alpha","old-failure","omega","keep")));
            Trace.step();
            if(suspended){check("suspended",job().isCompleted(),false);stateCheck("suspended-state",wanted(list(),false,"INSTALLING",null,null,false,false,failures("alpha","old-failure","omega","keep")));
                if(name.equals("perform-busy")){vm.install(Uri.parse("fixture:/ignored"));vm.remove("ignored");vm.download("ignored");check("busy-one-work",calls[0],1);check("busy-no-extra-launch",Trace.queue.size(),0);}
                if(name.equals("cancel-gate")){vm.cancelDownload();check("install-not-cancelled",job().isCancelled(),false);}
                work.resumeWith(failure==null?Unit.INSTANCE:resumeFailure(failure));
            }
            boolean cancel=failure instanceof java.util.concurrent.CancellationException,err=failure instanceof IOException;
            stateCheck("end",idle(cancel?"已取消下载":err?"work-failed":null,err,false,failures("alpha","old-failure","omega","keep")));
            check("done",job().isCompleted(),true);check("cancelled",job().isCancelled(),cancel||failure instanceof Error);check("unhandled",Trace.unhandled,failure instanceof Error?list("java.lang.AssertionError"):list());
        }
        static void install(String name)throws Exception{
            init();seed();Uri uri=Uri.parse("fixture:/alpha");
            if(name.equals("install-immediate")){Trace.requestImmediate=true;Trace.immediateValues.put("install",plugin("alpha"));Trace.immediateValues.put("list",plugins("alpha"));Completion c=new Completion(Dispatchers.getIO());check("return",vm.installPackage(uri,c)==Unit.INSTANCE,true);check("not-resumed",c.resumed,false);check("state",view(current()),wanted(list("alpha"),false,"IDLE",list(77L,100L),installedMessage("alpha"),true,true,failures("omega","keep")));return;}
            vm.install(uri);Trace.Request r=enter("install");check("uri",r.arg,"fixture:/alpha");reply(r,plugin("alpha"),name.equals("install-failure")?new java.util.zip.ZipException("bad"):null);
            if(name.equals("install-failure")){stateCheck("state",idle("文件不是有效的插件包，请检查文件或下载链接",true,false,failures("alpha","old-failure","omega","keep")));return;}
            stateCheck("installed-before-refresh",wanted(list(),false,"INSTALLING",null,installedMessage("alpha"),false,true,failures("omega","keep")));
            Trace.Request l=Trace.take("list");reply(l,plugins("alpha"),name.equals("install-refresh-failure")?new IOException("list"):null);
            stateCheck("state",wanted(name.equals("install-refresh-failure")?list():list("alpha"),false,"IDLE",null,name.equals("install-refresh-failure")?"无法读取已安装插件，请重试":installedMessage("alpha"),name.equals("install-refresh-failure"),true,failures("omega","keep")));
            check("remember",Trace.remembered,name.equals("install-refresh-failure")?list(list("alpha")):list(list("alpha"),list("alpha")));
        }
        static void remove(String name)throws Exception{
            init();seed();vm.remove("alpha");Trace.Request r=enter("remove");check("id",r.arg,"alpha");reply(r,!name.equals("remove-false"),name.equals("remove-failure")?new IOException("remove-failed"):null);
            if(name.equals("remove-success")){stateCheck("before-refresh",wanted(list(),false,"REMOVING",null,"Title-alpha已移除，重新打开应用后生效",false,true,failures("omega","keep")));finishList();stateCheck("end",idle("Title-alpha已移除，重新打开应用后生效",false,true,failures("omega","keep")));}
            else stateCheck("end",idle(name.equals("remove-false")?"无法移除插件文件，请重试":"remove-failed",true,false,failures("alpha","old-failure","omega","keep")));
        }
        static void bulk(String name)throws Exception{
            init();seed();Uri a=Uri.parse("fixture:/a"),b=Uri.parse("fixture:/b"),c=Uri.parse("fixture:/c");
            if(name.equals("bulk-empty")){vm.installAll(Collections.emptyList());check("launches",Trace.queue.size(),0);check("message",current().getMessage(),"old");return;}
            if(name.equals("bulk-single-distinct")){vm.installAll(Arrays.asList(a,Uri.parse("fixture:/a")));Trace.Request r=enter("install");reply(r,plugin("alpha"),null);finishList();check("single",current().getMessage(),installedMessage("alpha"));return;}
            vm.installAll(name.equals("bulk-cascade")?Arrays.asList(a,b,c,a):Arrays.asList(a,b,a));Trace.step();
            String[] order=name.equals("bulk-cascade")?new String[]{"a","b","c","a","b","a"}:name.equals("bulk-retry")||name.equals("bulk-partial")?new String[]{"a","b","a"}:new String[]{"a","b"};
            List<Object> seen=new ArrayList<>();List<String> args=new ArrayList<>();List<InstalledPlugin> successes=new ArrayList<>();
            for(int i=0;i<order.length;i++){
                Trace.Request r=Trace.take("install");args.add(r.arg);seen.add(progress(current().getProgress()));check("bulk-io-"+i,r.onMain,false);
                Throwable error=null;String id=order[i].equals("a")?"alpha":order[i].equals("b")?"beta":"gamma";
                if(name.equals("bulk-duplicate-id"))id="alpha";
                if(name.equals("bulk-all-fail")||name.equals("bulk-partial")&&order[i].equals("a")||name.equals("bulk-retry")&&i==0||name.equals("bulk-cascade")&&(i==0||i==1||i==3))error=new IOException("dependency");
                if(name.equals("bulk-cancel")){reply(r,null,new java.util.concurrent.CancellationException("cancel"));stateCheck("end",idle("已取消下载",false,false,failures("alpha","old-failure","omega","keep")));check("cancelled",job().isCancelled(),true);return;}
                if(name.equals("bulk-error")){reply(r,null,new AssertionError("fatal"));stateCheck("end",idle(null,false,false,failures("alpha","old-failure","omega","keep")));check("unhandled",Trace.unhandled,list("java.lang.AssertionError"));return;}
                if(error==null)successes.add(plugin(id));reply(r,plugin(id),error);
            }
            List<Object> wantProgress=new ArrayList<>();if(name.equals("bulk-cascade"))for(long n:new long[]{1,2,3,2,3,3})wantProgress.add(list(n,3L));else if(name.equals("bulk-retry")||name.equals("bulk-partial"))for(long n:new long[]{1,2,2})wantProgress.add(list(n,2L));else{wantProgress.add(list(1L,2L));wantProgress.add(list(name.equals("bulk-all-fail")?2L:3L,2L));}
            check("progress",seen,wantProgress);List<Object> wantedArgs=new ArrayList<>();for(String x:order)wantedArgs.add("fixture:/"+x);check("request-order",args,wantedArgs);
            boolean none=name.equals("bulk-all-fail");String msg=none?"2 个未安装：dependency":name.equals("bulk-partial")?"已安装 Title-beta；1 个未安装：dependency。重新打开应用后生效":name.equals("bulk-retry")?"已安装 Title-beta、Title-alpha。重新打开应用后生效":name.equals("bulk-cascade")?"已安装 Title-gamma、Title-beta、Title-alpha。重新打开应用后生效":name.equals("bulk-duplicate-id")?"已安装 Title-alpha。重新打开应用后生效":"已安装 Title-alpha、Title-beta。重新打开应用后生效";
            check("summary-before-refresh",current().getMessage(),msg);finishList();Map<String,String> remaining=failures("omega","keep");if(none||name.equals("bulk-partial"))remaining.put("alpha","old-failure");stateCheck("state",idle(msg,none,!none,remaining));check("job-done",job().isCompleted(),true);
        }
        static void download(String name)throws Exception{
            init();seed();File f=new File(Trace.cache,"downloaded.koreplugin");Files.write(f.toPath(),new byte[]{1,2,3});Trace.downloadFile=f;
            if(name.equals("download-immediate")||name.equals("download-cancel-after-return")){Trace.downloadImmediate=true;Trace.cancelBeforeFileReturn=name.equals("download-cancel-after-return");}
            vm.download("fixture://package");Trace.step();check("address",Trace.address,"fixture://package");check("directory",Trace.directory.equals(new File(Trace.cache,"plugin-downloads")),true);
            if(name.equals("download-cancel-after-return")){check("deleted",f.exists(),false);check("no-install",Trace.requests.size(),0);check("cancel-message",current().getMessage(),"已取消下载");return;}
            if(!name.equals("download-immediate")){
                check("suspended",job().isCompleted(),false);check("download-label",field(Trace.downloadContinuation,"label"),1);
                Trace.progress.invoke(new PluginDownloadProgress(5L,20L));check("progress",progress(current().getProgress()),list(5L,20L));
                if(name.equals("download-late-progress")){mutable().setValue(state(plugins(),false,PluginOperation.IDLE,null,"late",false,false,failures()));Trace.progress.invoke(new PluginDownloadProgress(9L,null));stateCheck("late-progress",wanted(list(),false,"IDLE",list(9L,null),"late",false,false,failures()));Trace.downloadPending.resumeWith(resumeFailure(new IOException("end")));Trace.step();return;}
                if(name.equals("download-failure")){Trace.downloadPending.resumeWith(resumeFailure(new UnknownHostException("host")));Trace.step();stateCheck("end",idle("无法连接下载地址，请检查链接和网络",true,false,failures("alpha","old-failure","omega","keep")));check("no-install",Trace.requests.size(),0);return;}
                if(name.equals("download-cancel")){vm.cancelDownload();Trace.step();stateCheck("end",idle("已取消下载",false,false,failures("alpha","old-failure","omega","keep")));check("cancelled",job().isCancelled(),true);check("no-install",Trace.requests.size(),0);return;}
                Trace.downloadPending.resumeWith(f);Trace.step();
            }
            Trace.Request install=Trace.take("install");check("handoff-file",install.arg.equals(Uri.fromFile(f).toString()),true);check("installing",current().getOperation().name(),"INSTALLING");check("progress-cleared",current().getProgress(),null);
            reply(install,plugin("alpha"),name.equals("download-install-failure")?new IOException("install-bad"):null);
            if(!name.equals("download-install-failure")){Trace.Request l=Trace.take("list");reply(l,plugins("alpha"),name.equals("download-refresh-failure")?new IOException("list-bad"):null);}
            check("deleted",f.exists(),false);check("job-complete",job().isCompleted(),true);check("operation",current().getOperation().name(),"IDLE");check("error",current().getError(),name.equals("download-install-failure")||name.equals("download-refresh-failure"));check("message",current().getMessage(),name.equals("download-install-failure")?"install-bad":name.equals("download-refresh-failure")?"无法读取已安装插件，请重试":installedMessage("alpha"));
        }
        static void invalid()throws Exception{
            init();for(String suffix:SUFFIX){Class<?> c=Class.forName(P+"PluginManagerViewModel$"+suffix);Constructor<?> constructor=c.getDeclaredConstructors()[0];Class<?>[] types=constructor.getParameterTypes();Object[] args=new Object[types.length];for(int i=0;i<types.length;i++){Class<?> t=types[i];args[i]=t==PluginManagerViewModel.class?vm:t==String.class?"alpha":t==Uri.class?Uri.parse("fixture:/a"):t==List.class?Arrays.asList(Uri.parse("fixture:/a"),Uri.parse("fixture:/b")):t==Function1.class?(Function1<Object,Object>)(x)->Unit.INSTANCE:new Completion(EmptyCoroutineContext.INSTANCE);}Object instance=constructor.newInstance(args);set(instance,"label",42);Method m=c.getMethod("invokeSuspend",Object.class);check("invalid-"+suffix,outcome(()->m.invoke(instance,Unit.INSTANCE)),"java.lang.IllegalStateException");}
        }
        public static Map<String,Object> run(String name,String target,String common,String kotlin,String coroutines,String files)throws Throwable{
            Map<String,String> targetOrigins=origins(targets(),target),commonOrigins=origins(COMMON,common),libs=new LinkedHashMap<>();libs.putAll(origins(new String[]{"kotlin.Unit","kotlin.coroutines.jvm.internal.SuspendLambda"},kotlin));libs.putAll(origins(new String[]{"kotlinx.coroutines.Dispatchers","kotlinx.coroutines.flow.MutableStateFlow","kotlinx.coroutines.CancellableContinuationImpl"},coroutines));
            Trace.cache=new File(files,name);Files.createDirectories(Trace.cache.toPath());
            try{
                if(name.startsWith("state-"))states(name);else if(name.startsWith("helper-"))helpers(name);else if(name.startsWith("refresh-"))refresh(name);else if(name.startsWith("perform-")||name.equals("cancel-gate"))perform(name);else if(name.startsWith("install-"))install(name);else if(name.startsWith("remove-"))remove(name);else if(name.startsWith("bulk-"))bulk(name);else if(name.startsWith("download-"))download(name);else if(name.equals("invalid-labels"))invalid();
                else if(name.equals("vm-init")){create();stateCheck("initial",wanted(list(),true,"IDLE",null,null,false,false,failures()));check("queued-refresh",Trace.queue.size(),1);Trace.Request r=enter("list");check("loading-suspended",current().getLoading(),true);reply(r,plugins("alpha"),null);stateCheck("state",wanted(list("alpha"),false,"IDLE",null,null,false,false,failures()));check("downloader-defaults",list(Trace.downloaderMask,Trace.downloaderFactory,Trace.downloaderSize),list(3,null,0L));check("context-accessor",PluginManagerViewModel.class.getMethod("access$getContext$p",PluginManagerViewModel.class).invoke(null,vm)==app,true);check("readonly-flow",vm.getState()!=mutable(),true);}
                else if(name.equals("vm-dismiss")){init();seed();vm.dismissMessage();stateCheck("dismiss",wanted(list(),false,"IDLE",list(77L,100L),null,false,false,failures("alpha","old-failure","omega","keep")));vm.cancelDownload();check("idle-cancel",field(vm,"operationJob"),null);}
                else if(name.equals("vm-null-inputs")){init();check("null-app",outcome(()->new PluginManagerViewModel(null)),"java.lang.NullPointerException");check("null-uri",outcome(()->{vm.install(null);return null;}),"java.lang.NullPointerException");check("null-list",outcome(()->{vm.installAll(null);return null;}),"java.lang.NullPointerException");check("null-address",outcome(()->{vm.download(null);return null;}),"java.lang.NullPointerException");check("null-id",outcome(()->{vm.remove(null);return null;}),"java.lang.NullPointerException");}
                else throw new AssertionError("Unknown case "+name);
                return map("case",map("name",name,"actual",actual,"expected",expected),"origins",targetOrigins,"commonOrigins",commonOrigins,"libraryOrigins",libs);
            }finally{Trace.close();}
        }
    }
    public static void main(String[] args)throws Throwable{
        String[] entries=System.getProperty("java.class.path").split(File.pathSeparator);URL[] urls=new URL[entries.length];for(int i=0;i<entries.length;i++)urls[i]=new File(entries[i]).toURI().toURL();List<Object> cases=new ArrayList<>();Map<?,?> last=null;
        for(String name:NAMES){String filter=System.getProperty("manager.case","");if(!filter.isEmpty()&&!filter.equals(name))continue;System.out.println("case "+name);try(URLClassLoader loader=new URLClassLoader(urls,null)){Class<?> scenario=Class.forName("ManagerHarness$Scenario",true,loader);try{last=(Map<?,?>)scenario.getMethod("run",String.class,String.class,String.class,String.class,String.class,String.class).invoke(null,name,args[1],args[2],args[3],args[4],args[5]);}catch(InvocationTargetException e){throw new AssertionError("Scenario "+name,e.getCause());}cases.add(last.get("case"));}}
        Map<String,Object> report=map("targetOriginsVerified",true,"origins",last.get("origins"),"commonOrigins",last.get("commonOrigins"),"libraryOrigins",last.get("libraryOrigins"),"cases",cases);Files.write(Paths.get(args[0]),json(report).toString().getBytes(StandardCharsets.UTF_8));
    }
}
