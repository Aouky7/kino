import com.github.tvbox.osc.mobile.MainActivity;
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
import com.github.tvbox.osc.mobile.security.ReleaseIntegrity;
import com.github.tvbox.osc.mobile.plugins.MobileUiPlugin;
import com.github.tvbox.osc.mobile.plugins.MobileUiPlugins;
import com.github.tvbox.osc.mobile.extension.MobileExtension;
import com.github.tvbox.osc.mobile.extension.MobileExtensions;
import com.github.tvbox.osc.mobile.extension.ExtensionRegistry;
import test.runtime.Trace;
import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import javax.json.*;

/** Actual runtime DEX is isolated per case; only dependencies and plugin entries are fixtures. */
public final class RuntimeHarness {
    private static final String[] TARGETS={
        "com.github.tvbox.osc.mobile.plugins.MobileUiPlugins",
        "com.github.tvbox.osc.mobile.extension.MobileExtensions"};
    private static final String[] COMMON={
        "com.github.tvbox.osc.mobile.plugins.MobileUiPlugin",
        "com.github.tvbox.osc.mobile.extension.MobileExtension",
        "com.github.tvbox.osc.mobile.extension.$$ExternalSynthetic$kp$10568abc73946900b2c07a1336c60c6f"};
    private static final String[] NAMES={
        "ui-no-cap", "ui-no-cap-retry", "ui-cold-cache", "ui-cached-require-failure",
        "ui-cached-entry-change", "ui-entry-null", "ui-entry-missing", "ui-entry-wrong",
        "ui-entry-noarg", "ui-entry-private", "ui-entry-abstract", "ui-constructor-error",
        "ui-constructor-vmerror-wrapped", "ui-static-error", "ui-has-error", "ui-entry-error",
        "ui-reflection-retry", "ui-monitor-release", "ui-cached-fatal-retry",
        "ext-empty-cache", "ext-sorted-success", "ext-partial-register-isolation",
        "ext-require-failure", "ext-missing", "ext-wrong", "ext-noarg", "ext-privatector",
        "ext-constructor-exception", "ext-constructor-vmerror-wrapped", "ext-static-runtime-isolation",
        "ext-static-vmerror-fatal", "ext-register-runtime", "ext-register-linkage",
        "ext-register-assertion", "ext-register-threaddeath", "ext-register-internal",
        "ext-register-oome", "ext-register-stackoverflow", "ext-merge-failure",
        "ext-failure-copy", "ext-lazy-ids-failure-retry", "ext-lazy-null-ids-retry",
        "ext-root-constructor-failure", "ext-staging-constructor-failure",
        "ext-lazy-fatal-retry-stale-failures", "ext-fatal-monitor-release",
        "ext-log-failure-not-cached", "ext-failure-cache", "ext-direct-lambda-bypasses-lazy"
    };
    private static final String FAILURE="扩展加载失败，请更新此插件或本体";
    private static List<Object> list(Object... values){return Arrays.asList(values);}
    private static Map<String,Object> map(Object... values){
        Map<String,Object> result=new LinkedHashMap<>();
        for(int i=0;i<values.length;i+=2)result.put((String)values[i],values[i+1]);
        return result;
    }
    private static Object snapshot(Object value){
        if(value instanceof Map){Map<String,Object> out=new LinkedHashMap<>();
            for(Map.Entry<?,?> item:((Map<?,?>)value).entrySet())out.put((String)item.getKey(),snapshot(item.getValue()));return out;}
        if(value instanceof Iterable){List<Object> out=new ArrayList<>();for(Object item:(Iterable<?>)value)out.add(snapshot(item));return out;}
        return value;
    }
    private interface Action {Object call() throws Throwable;}
    private static Object outcome(Action action){
        try{action.call();return "ok";}catch(Throwable error){
            List<String> chain=new ArrayList<>();
            for(int i=0;error!=null&&i<8;i++,error=error.getCause())chain.add(error.getClass().getName());
            return chain;
        }
    }
    private static List<Object> error(String... names){
        List<Object> out=new ArrayList<>();
        for(String name:names)out.add(name.contains(".")?name:"java.lang."+name);return out;
    }
    private static boolean crossThread(Action action)throws Exception{
        FutureTask<Object> future=new FutureTask<>(()->outcome(action));
        Thread thread=new Thread(future,"runtime-monitor-probe");thread.setDaemon(true);thread.start();
        try{return "ok".equals(future.get(5,TimeUnit.SECONDS));}
        catch(TimeoutException timeout){return false;}
    }
    private static JsonValue value(Object input){
        if(input==null)return JsonValue.NULL;
        if(input instanceof Boolean)return (Boolean)input?JsonValue.TRUE:JsonValue.FALSE;
        if(input instanceof String)return Json.createArrayBuilder().add((String)input).build().get(0);
        if(input instanceof Number)return Json.createArrayBuilder().add(new java.math.BigDecimal(input.toString())).build().get(0);
        if(input instanceof Map){JsonObjectBuilder out=Json.createObjectBuilder();
            for(Map.Entry<?,?> item:((Map<?,?>)input).entrySet())out.add((String)item.getKey(),value(item.getValue()));return out.build();}
        if(input instanceof Iterable){JsonArrayBuilder out=Json.createArrayBuilder();for(Object item:(Iterable<?>)input)out.add(value(item));return out.build();}
        throw new AssertionError("unsupported observation "+input.getClass());
    }
    private static Map<String,String> origins(String[] names,String expected)throws Exception{
        Map<String,String> result=new LinkedHashMap<>();File path=new File(expected).getCanonicalFile();
        for(String name:names){
            Class<?> type=Class.forName(name,false,RuntimeHarness.class.getClassLoader());
            File source=new File(type.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();
            if(!path.equals(source))throw new AssertionError("class shadowed: "+name+" at "+source);
            result.put(name,source.toString());
        }return result;
    }

    public static abstract class UiBase implements MobileUiPlugin {
        public float fontScale(){return 1;}
        public void mount(MainActivity activity){}
        public void unmount(MainActivity activity){}
        public void onPictureInPicture(boolean active){}
        public void onUserLeave(MainActivity activity){}
    }
    public static final class UiGood extends UiBase {
        static{Trace.init("ui-good");}public UiGood(){Trace.construct("ui-good");}
    }
    public static final class UiOther extends UiBase {
        static{Trace.init("ui-other");}public UiOther(){Trace.construct("ui-other");}
    }
    public static final class UiWrong {public UiWrong(){Trace.construct("ui-wrong");}}
    public static final class UiNoArg extends UiBase {public UiNoArg(String ignored){}}
    public static final class UiPrivate extends UiBase {private UiPrivate(){}}
    public static abstract class UiAbstract extends UiBase {public UiAbstract(){}}
    public static final class UiStatic extends UiBase {
        static{Trace.init("ui-static");}public UiStatic(){Trace.construct("ui-static");}
    }

    /** Loaded with a fresh parentless URLClassLoader for each single scenario. */
    public static final class Scenario {
        private static final Map<String,Object> actual=new LinkedHashMap<>(),expected=new LinkedHashMap<>();
        private static ExtensionRegistry registry;
        private static void check(String key,Object observed,Object wanted){actual.put(key,snapshot(observed));expected.put(key,snapshot(wanted));}
        private static void ids(String... names){CapabilityBootstrap.ids=new LinkedHashSet<>(Arrays.asList(names));}
        private static Object load(){return outcome(()->{registry=MobileExtensions.INSTANCE.getRegistry();return registry;});}
        private static Map<String,String> failures(){return MobileExtensions.INSTANCE.getFailures();}
        private static boolean initialized()throws Exception{
            Field field=MobileExtensions.class.getDeclaredField("registry$delegate");field.setAccessible(true);
            return ((kotlin.Lazy<?>)field.get(null)).isInitialized();
        }
        private static List<String> items(){return registry==null?Collections.emptyList():registry.items;}
        private static List<String> aggregate(){return ExtensionRegistry.created.isEmpty()?Collections.emptyList():ExtensionRegistry.created.get(0).items;}
        private static void extensionSummary(Object status,Object wanted,List<?> wantedItems,List<?> wantedRequired,Map<?,?> wantedFailures,List<?> wantedLogs,boolean lazy)throws Exception{
            check("status",status,wanted);check("items",items(),wantedItems);check("required",ReleaseIntegrity.required,wantedRequired);
            check("failures",failures(),wantedFailures);check("logs",Trace.logs,wantedLogs);check("lazyInitialized",initialized(),lazy);
        }
        private static List<Object> pair(String id){return list(id+":first",id+":last");}
        private static List<Object> pairs(String... ids){List<Object> out=new ArrayList<>();for(String id:ids)out.addAll(pair(id));return out;}
        private static Throwable fixtureError(String kind){
            switch(kind){
                case "runtime":return new IllegalStateException("fixture register");
                case "linkage":return new NoClassDefFoundError("fixture linkage");
                case "assertion":return new AssertionError("fixture assertion");
                case "threaddeath":return new ThreadDeath();
                case "internal":return new InternalError("fixture internal");
                case "oome":return new OutOfMemoryError("fixture synthetic oome");
                case "stackoverflow":return new StackOverflowError("fixture synthetic stack");
                default:throw new AssertionError(kind);
            }
        }
        private static void uiFailure(String className,List<?> wanted)throws Exception{
            ReleaseIntegrity.entry=className;
            check("status",outcome(()->MobileUiPlugins.INSTANCE.load()),wanted);
            check("required",ReleaseIntegrity.required,list());
            ReleaseIntegrity.entry="RuntimeHarness$UiGood";
            Object retried=MobileUiPlugins.INSTANCE.load();
            check("retryType",retried.getClass().getName(),"RuntimeHarness$UiGood");
            check("retryRequired",ReleaseIntegrity.required,list());
        }
        public static Map<String,Object> run(String name,String targetJar,String commonJar,String kotlinJar)throws Exception{
            Map<String,String> targetOrigins=origins(TARGETS,targetJar),commonOrigins=origins(COMMON,commonJar);
            commonOrigins.putAll(origins(new String[]{"kotlin.Lazy","kotlin.SynchronizedLazyImpl"},kotlinJar));
            if(name.startsWith("ui-"))ui(name);else extensions(name);
            Map<String,Object> row=map("name",name,"actual",actual,"expected",expected,
                "trace",snapshot(Trace.events),"loggedTypes",snapshot(Trace.logs));
            return map("row",row,"origins",targetOrigins,"commonOrigins",commonOrigins);
        }
        private static void ui(String name)throws Exception{
            switch(name){
            case "ui-no-cap":
                CapabilityBootstrap.available=false;
                check("isNull",MobileUiPlugins.INSTANCE.load()==null,true);
                check("trace",Trace.events,list("has:ui"));check("required",ReleaseIntegrity.required,list());break;
            case "ui-no-cap-retry":
                CapabilityBootstrap.available=false;check("firstNull",MobileUiPlugins.INSTANCE.load()==null,true);
                CapabilityBootstrap.available=true;Object later=MobileUiPlugins.INSTANCE.load();
                check("type",later.getClass().getName(),"RuntimeHarness$UiGood");
                check("trace",Trace.events,list("has:ui","has:ui","entry","init:ui-good","ctor:ui-good"));break;
            case "ui-cold-cache":{
                Object first=MobileUiPlugins.INSTANCE.load();Object second=MobileUiPlugins.INSTANCE.load();Object third=MobileUiPlugins.INSTANCE.load();
                check("same",first==second&&first==third,true);
                check("loaderMatches",first.getClass().getClassLoader()==MobileUiPlugins.class.getClassLoader(),true);
                check("trace",Trace.events,list("has:ui","entry","init:ui-good","ctor:ui-good","require:ui","require:ui"));
                check("required",ReleaseIntegrity.required,list("ui","ui"));break;}
            case "ui-cached-require-failure":case "ui-cached-fatal-retry":{
                Object first=MobileUiPlugins.INSTANCE.load();
                Throwable failure=name.equals("ui-cached-fatal-retry")?new OutOfMemoryError("fixture synthetic oome"):new SecurityException("fixture denied");
                ReleaseIntegrity.errors.put("ui",failure);
                check("status",outcome(()->MobileUiPlugins.INSTANCE.load()),error(failure.getClass().getName()));
                ReleaseIntegrity.errors.clear();Object again=MobileUiPlugins.INSTANCE.load();check("sameAfterError",again==first,true);
                check("required",ReleaseIntegrity.required,list("ui","ui"));
                check("constructCount",Collections.frequency(Trace.events,"ctor:ui-good"),1);break;}
            case "ui-cached-entry-change":{
                Object first=MobileUiPlugins.INSTANCE.load();ReleaseIntegrity.entry="RuntimeHarness$UiOther";CapabilityBootstrap.available=false;
                check("same",MobileUiPlugins.INSTANCE.load()==first,true);
                check("trace",Trace.events,list("has:ui","entry","init:ui-good","ctor:ui-good","require:ui"));break;}
            case "ui-entry-null":uiFailure(null,error("NullPointerException"));break;
            case "ui-entry-missing":uiFailure("fixture.missing.Ui",error("ClassNotFoundException"));break;
            case "ui-entry-wrong":uiFailure("RuntimeHarness$UiWrong",error("ClassCastException"));break;
            case "ui-entry-noarg":uiFailure("RuntimeHarness$UiNoArg",error("NoSuchMethodException"));break;
            case "ui-entry-private":uiFailure("RuntimeHarness$UiPrivate",error("IllegalAccessException"));break;
            case "ui-entry-abstract":uiFailure("RuntimeHarness$UiAbstract",error("InstantiationException"));break;
            case "ui-constructor-error":case "ui-constructor-vmerror-wrapped":{
                boolean fatal=name.endsWith("vmerror-wrapped");
                Trace.constructors.put("ui-good",fatal?new OutOfMemoryError("fixture synthetic oome"):new IllegalStateException("fixture ctor"));
                check("status",outcome(()->MobileUiPlugins.INSTANCE.load()),error("java.lang.reflect.InvocationTargetException",fatal?"OutOfMemoryError":"IllegalStateException"));
                Trace.constructors.clear();Object plugin=MobileUiPlugins.INSTANCE.load();
                check("retryType",plugin.getClass().getName(),"RuntimeHarness$UiGood");
                check("constructCount",Collections.frequency(Trace.events,"ctor:ui-good"),2);check("required",ReleaseIntegrity.required,list());break;}
            case "ui-static-error":
                Trace.initializers.put("ui-static",new IllegalStateException("fixture init"));
                uiFailure("RuntimeHarness$UiStatic",error("ExceptionInInitializerError","IllegalStateException"));break;
            case "ui-has-error":
                CapabilityBootstrap.hasError=new IllegalStateException("fixture has");
                check("status",outcome(()->MobileUiPlugins.INSTANCE.load()),error("IllegalStateException"));
                check("trace",Trace.events,list("has:ui"));CapabilityBootstrap.hasError=null;
                check("retry",outcome(()->MobileUiPlugins.INSTANCE.load()),"ok");break;
            case "ui-entry-error":
                ReleaseIntegrity.entryError=new SecurityException("fixture entry");
                check("status",outcome(()->MobileUiPlugins.INSTANCE.load()),error("SecurityException"));
                check("trace",Trace.events,list("has:ui","entry"));ReleaseIntegrity.entryError=null;
                check("retry",outcome(()->MobileUiPlugins.INSTANCE.load()),"ok");check("required",ReleaseIntegrity.required,list());break;
            case "ui-reflection-retry":
                ReleaseIntegrity.entry="fixture.missing.Ui";
                check("first",outcome(()->MobileUiPlugins.INSTANCE.load()),error("ClassNotFoundException"));
                check("second",outcome(()->MobileUiPlugins.INSTANCE.load()),error("ClassNotFoundException"));
                ReleaseIntegrity.entry="RuntimeHarness$UiGood";MobileUiPlugins.INSTANCE.load();
                check("hasCount",Collections.frequency(Trace.events,"has:ui"),3);check("required",ReleaseIntegrity.required,list());break;
            case "ui-monitor-release":
                ReleaseIntegrity.entry=null;check("failure",outcome(()->MobileUiPlugins.INSTANCE.load()),error("NullPointerException"));
                ReleaseIntegrity.entry="RuntimeHarness$UiGood";
                check("monitorReleased",crossThread(()->MobileUiPlugins.INSTANCE.load()),true);break;
            default:throw new AssertionError("unknown scenario "+name);
            }
        }
        private static void extensions(String name)throws Exception{
            if(name.startsWith("ext-register-")){
                String kind=name.substring("ext-register-".length());Throwable failure=fixtureError(kind);ids("zeta","alpha");
                Trace.registrations.put("alpha",failure);boolean fatal=kind.equals("oome")||kind.equals("stackoverflow");
                extensionSummary(load(),fatal?error(failure.getClass().getName()):"ok",fatal?list():pair("zeta"),
                    fatal?list("alpha"):list("alpha","zeta"),fatal?map():map("alpha",FAILURE),
                    fatal?list():list(failure.getClass().getName()),!fatal);
                check("aggregate",aggregate(),fatal?list():pair("zeta"));
                check("mergeCount",ExtensionRegistry.merges.size(),fatal?0:1);return;
            }
            switch(name){
            case "ext-empty-cache":{
                check("initialFailures",failures(),map());check("lazyBefore",initialized(),false);
                check("first",load(),"ok");ExtensionRegistry first=registry;ids("alpha");
                check("second",load(),"ok");check("same",first==registry,true);
                check("trace",Trace.events,list("registry:1","ids"));check("items",items(),list());check("lazyAfter",initialized(),true);break;}
            case "ext-sorted-success":{
                ids("zeta","beta","alpha");extensionSummary(load(),"ok",pairs("alpha","beta","zeta"),list("alpha","beta","zeta"),map(),list(),true);
                check("trace",Trace.events,list("registry:1","ids","registry:2","require:alpha","init:alpha","ctor:alpha","register:alpha","merge:alpha:first,alpha:last",
                    "registry:3","require:beta","init:beta","ctor:beta","register:beta","merge:beta:first,beta:last",
                    "registry:4","require:zeta","init:zeta","ctor:zeta","register:zeta","merge:zeta:first,zeta:last"));
                check("distinctStaging",ExtensionRegistry.created.get(0)!=ExtensionRegistry.created.get(1)&&ExtensionRegistry.created.get(1)!=ExtensionRegistry.created.get(2),true);break;}
            case "ext-partial-register-isolation":
                ids("zeta","beta","alpha");Trace.registrations.put("beta",new IllegalStateException("fixture midway"));
                extensionSummary(load(),"ok",pairs("alpha","zeta"),list("alpha","beta","zeta"),map("beta",FAILURE),list("java.lang.IllegalStateException"),true);
                check("stagedPartial",ExtensionRegistry.created.get(2).items,list("beta:first"));
                check("merged",ExtensionRegistry.merges,list(pair("alpha"),pair("zeta")));break;
            case "ext-require-failure":
                ids("zeta","alpha");ReleaseIntegrity.errors.put("alpha",new SecurityException("fixture denied"));
                extensionSummary(load(),"ok",pair("zeta"),list("alpha","zeta"),map("alpha",FAILURE),list("java.lang.SecurityException"),true);
                check("alphaNeverInitialized",!Trace.events.contains("init:alpha"),true);break;
            case "ext-missing":case "ext-wrong":case "ext-noarg":case "ext-privatector":{
                String id=name.substring(4);ids("zeta",id);
                String type=id.equals("missing")?"ClassNotFoundException":id.equals("wrong")?"ClassCastException":id.equals("noarg")?"NoSuchMethodException":"IllegalAccessException";
                List<Object> ordered=id.compareTo("zeta")<0?list(id,"zeta"):list("zeta",id);
                extensionSummary(load(),"ok",pair("zeta"),ordered,map(id,FAILURE),list("java.lang."+type),true);break;}
            case "ext-constructor-exception":case "ext-constructor-vmerror-wrapped":{
                ids("zeta","constructor");Trace.constructors.put("constructor",name.endsWith("vmerror-wrapped")?new OutOfMemoryError("fixture synthetic oome"):new IllegalStateException("fixture ctor"));
                extensionSummary(load(),"ok",pair("zeta"),list("constructor","zeta"),map("constructor",FAILURE),list("java.lang.reflect.InvocationTargetException"),true);
                check("noRegister",!Trace.events.contains("register:constructor"),true);break;}
            case "ext-static-runtime-isolation":case "ext-static-vmerror-fatal":{
                boolean fatal=name.endsWith("vmerror-fatal");ids("zeta","staticfail");
                Trace.initializers.put("staticfail",fatal?new OutOfMemoryError("fixture synthetic oome"):new IllegalStateException("fixture init"));
                extensionSummary(load(),fatal?error("OutOfMemoryError"):"ok",fatal?list():pair("zeta"),
                    fatal?list("staticfail"):list("staticfail","zeta"),fatal?map():map("staticfail",FAILURE),
                    fatal?list():list("java.lang.ExceptionInInitializerError"),!fatal);break;}
            case "ext-merge-failure":
                ids("zeta","alpha");ExtensionRegistry.mergeError=new IllegalStateException("fixture merge");
                extensionSummary(load(),"ok",list(),list("alpha","zeta"),map("alpha",FAILURE,"zeta",FAILURE),
                    list("java.lang.IllegalStateException","java.lang.IllegalStateException"),true);
                check("mergeAttempts",ExtensionRegistry.merges,list(pair("alpha"),pair("zeta")));break;
            case "ext-failure-copy":{
                check("initial",failures(),map());ids("beta","alpha");
                ReleaseIntegrity.errors.put("alpha",new SecurityException("fixture denied"));Trace.registrations.put("beta",new InternalError("fixture internal"));
                check("status",load(),"ok");Map<String,String> first=failures(),second=failures();first.clear();first.put("injected","fixture");
                check("differentObjects",first!=second,true);check("unmodifiedInternal",failures(),map("alpha",FAILURE,"beta",FAILURE));
                check("insertionOrder",new ArrayList<>(second.keySet()),list("alpha","beta"));break;}
            case "ext-lazy-ids-failure-retry":case "ext-lazy-null-ids-retry":{
                boolean nullSet=name.contains("null-ids");
                if(nullSet)CapabilityBootstrap.ids=null;else CapabilityBootstrap.idsError=new IllegalStateException("fixture ids");
                check("first",load(),error(nullSet?"NullPointerException":"IllegalStateException"));check("lazyAfterFailure",initialized(),false);
                CapabilityBootstrap.idsError=null;ids("alpha");check("retry",load(),"ok");check("lazyAfterRetry",initialized(),true);
                check("items",items(),pair("alpha"));check("idCalls",Collections.frequency(Trace.events,"ids"),2);break;}
            case "ext-root-constructor-failure":case "ext-staging-constructor-failure":{
                boolean root=name.contains("root-");ids("alpha","zeta");ExtensionRegistry.failConstruction=root?1:2;
                ExtensionRegistry.constructorError=new IllegalStateException("fixture registry ctor");
                check("first",load(),error("IllegalStateException"));check("lazyAfterFailure",initialized(),false);check("failures",failures(),map());
                check("logs",Trace.logs,list());check("requiredBeforeRetry",ReleaseIntegrity.required,list());
                ExtensionRegistry.failConstruction=0;check("retry",load(),"ok");check("items",items(),pairs("alpha","zeta"));break;}
            case "ext-lazy-fatal-retry-stale-failures":
                ids("zeta","beta","alpha");Trace.registrations.put("alpha",new IllegalStateException("fixture register"));Trace.registrations.put("beta",new OutOfMemoryError("fixture synthetic oome"));
                check("first",load(),error("OutOfMemoryError"));check("lazyAfterFailure",initialized(),false);
                check("failuresBeforeRetry",failures(),map("alpha",FAILURE));check("requiredBeforeRetry",ReleaseIntegrity.required,list("alpha","beta"));
                Trace.registrations.clear();check("retry",load(),"ok");check("lazyAfterRetry",initialized(),true);
                check("items",items(),pairs("alpha","beta","zeta"));check("staleFailureRetained",failures(),map("alpha",FAILURE));break;
            case "ext-fatal-monitor-release":
                ids("alpha");Trace.registrations.put("alpha",new OutOfMemoryError("fixture synthetic oome"));
                check("first",load(),error("OutOfMemoryError"));Trace.registrations.clear();
                check("monitorReleased",crossThread(()->MobileExtensions.INSTANCE.getRegistry()),true);
                check("lazyAfterRetry",initialized(),true);check("required",ReleaseIntegrity.required,list("alpha","alpha"));break;
            case "ext-log-failure-not-cached":
                ids("alpha","zeta");Trace.registrations.put("alpha",new IllegalStateException("fixture register"));Trace.logError=new IllegalStateException("fixture log");
                check("first",load(),error("IllegalStateException"));check("lazyAfterFailure",initialized(),false);check("noFailureInserted",failures(),map());
                Trace.logError=null;Trace.registrations.clear();check("retry",load(),"ok");check("items",items(),pairs("alpha","zeta"));break;
            case "ext-failure-cache":{
                ids("alpha");Trace.registrations.put("alpha",new IllegalStateException("fixture register"));check("first",load(),"ok");ExtensionRegistry first=registry;
                Trace.registrations.clear();ids("beta");check("second",load(),"ok");check("same",first==registry,true);
                check("items",items(),list());check("required",ReleaseIntegrity.required,list("alpha"));check("failures",failures(),map("alpha",FAILURE));break;}
            case "ext-direct-lambda-bypasses-lazy":{
                ids("alpha");check("first",load(),"ok");ExtensionRegistry first=registry;
                ids("beta");ExtensionRegistry direct=MobileExtensions.$r8$lambda$Cw6UefZILJ_yz5tZn2cJneXw36M();
                check("newRegistry",direct!=first,true);check("directItems",direct.items,pair("beta"));
                check("lazyUnchanged",MobileExtensions.INSTANCE.getRegistry()==first,true);check("cachedItems",first.items,pair("alpha"));
                check("required",ReleaseIntegrity.required,list("alpha","beta"));break;}
            default:throw new AssertionError("unknown scenario "+name);
            }
        }
    }

    @SuppressWarnings("unchecked") public static void main(String[] args)throws Exception{
        List<Object> cases=new ArrayList<>();Map<String,String> targetOrigins=null,commonOrigins=null;
        String[] entries=System.getProperty("java.class.path").split(java.util.regex.Pattern.quote(File.pathSeparator));
        URL[] urls=new URL[entries.length];for(int i=0;i<entries.length;i++)urls[i]=new File(entries[i]).toURI().toURL();
        for(String name:NAMES){
            try(URLClassLoader loader=new URLClassLoader(urls,null)){
                Class<?> scenario=Class.forName("RuntimeHarness$Scenario",true,loader);
                Map<String,Object> result;
                try{result=(Map<String,Object>)scenario.getMethod("run",String.class,String.class,String.class,String.class).invoke(null,name,args[1],args[2],args[3]);}
                catch(InvocationTargetException error){throw new AssertionError("scenario failed: "+name,error.getCause());}
                cases.add(result.get("row"));
                if(targetOrigins==null){targetOrigins=(Map<String,String>)result.get("origins");commonOrigins=(Map<String,String>)result.get("commonOrigins");}
            }
        }
        Files.write(Paths.get(args[0]),value(map("targetOriginsVerified",true,"origins",targetOrigins,"commonOrigins",commonOrigins,"cases",cases)).toString().getBytes(StandardCharsets.UTF_8));
        System.out.println("RUNTIME_JVM_PASS cases="+cases.size()+" isolatedLoaders="+cases.size());
    }
}
