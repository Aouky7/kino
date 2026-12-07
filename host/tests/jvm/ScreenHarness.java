import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;

/** Executes complete actual Screen classes with explicit headless external boundaries. */
public final class ScreenHarness {
 private static final String P="com.github.tvbox.osc.mobile.plugins.manager.";
 private static final List<Object> cases=new ArrayList<Object>(), origins=new ArrayList<Object>();
 private static final Set<String> executed=new TreeSet<String>();
 private static URLClassLoader loader;
 private static Class<?> screen;
 private static Object unit;
 private static Map<String,Object> map(Object... pairs){Map<String,Object> m=new LinkedHashMap<String,Object>();for(int i=0;i<pairs.length;i+=2)m.put((String)pairs[i],pairs[i+1]);return m;}
 private static JsonValue json(Object o){
  if(o==null)return JsonValue.NULL;if(o instanceof Boolean)return (Boolean)o?JsonValue.TRUE:JsonValue.FALSE;
  if(o instanceof Number)return Json.createObjectBuilder().add("v",((Number)o).longValue()).build().get("v");
  if(o instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?> e:((Map<?,?>)o).entrySet())b.add(String.valueOf(e.getKey()),json(e.getValue()));return b.build();}
  if(o instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object v:(Iterable<?>)o)b.add(json(v));return b.build();}
  return Json.createObjectBuilder().add("v",String.valueOf(o)).build().get("v");
 }
 private static void record(String n,Object a,Object e){cases.add(map("name",n,"actual",a,"expected",e));}
 private static Throwable unwrap(Throwable t){while(t instanceof InvocationTargetException)t=((InvocationTargetException)t).getTargetException();return t;}
 private static String error(Throwable t){Throwable cause=unwrap(t);if(cause instanceof LinkageError)cause.printStackTrace(System.err);return cause.getClass().getName();}
 private static Class<?> type(String n)throws Exception{return Class.forName(n,false,loader);}
 private static Method method(String n,int count)throws Exception {Method selected=null;for(Method m:screen.getDeclaredMethods())if(m.getName().equals(n)&&m.getParameterTypes().length==count){if(selected!=null)throw new AssertionError("Ambiguous method "+n);selected=m;}if(selected==null)throw new NoSuchMethodException(n);return selected;}
 private static Object call(String n,Object... args)throws Exception {executed.add(n);return method(n,args.length).invoke(null,args);}
 private static Object proxy(String n,InvocationHandler h)throws Exception{return java.lang.reflect.Proxy.newProxyInstance(loader,new Class<?>[]{type(n)},h);}
 private static String render(Object o){if(o==null)return "null";return String.valueOf(o);}
 private static final class State implements InvocationHandler {
  Object value;final List<String> events;String fail;
  State(Object value,List<String> events){this.value=value;this.events=events;}
  public Object invoke(Object p,Method m,Object[] a){String n=m.getName();if(n.equals("getValue")){events.add("get");if("get".equals(fail))throw new IllegalStateException("get");return value;}
   if(n.equals("setValue")){events.add("set:"+render(a[0]));if("set".equals(fail))throw new IllegalStateException("set");value=a[0];return null;}
   if(n.equals("toString"))return "StateBoundary";if(n.equals("hashCode"))return System.identityHashCode(p);if(n.equals("equals"))return p==a[0];throw new AssertionError(n);}
  Object object()throws Exception{return proxy("androidx.compose.runtime.MutableState",this);}
 }
 private static void formats()throws Exception {
  long[] numbers={Long.MIN_VALUE,-1,0,1,1023,1024,1535,1536,1048575,1048576,1572864,Long.MAX_VALUE};
  String[] expected={"-9223372036854775808 B","-1 B","0 B","1 B","1023 B","1 KB","1 KB","2 KB","1024 KB","1.0 MB","1.5 MB","8796093022208.0 MB"};
  Locale old=Locale.getDefault();try{for(Locale locale:new Locale[]{Locale.US,Locale.GERMANY}){Locale.setDefault(locale);for(int i=0;i<numbers.length;i++)record("format-"+locale+"-"+numbers[i],map("value",call("formatPluginBytes",numbers[i])),map("value",expected[i]));}}finally{Locale.setDefault(old);}
 }
 private static final class TraceMap extends HashMap<String,Object>{
  final List<String> events;boolean fail;TraceMap(List<String> e){events=e;}
  public boolean containsKey(Object id){events.add("contains:"+id);if(fail)throw new IllegalStateException("contains");return super.containsKey(id);}
 }
 private static final class TraceList extends AbstractList<Object>{
  final List<Object> values=new ArrayList<Object>();final List<String> events;boolean fail;
  TraceList(List<String> e){events=e;}public int size(){return values.size();}public Object get(int i){return values.get(i);}
  public boolean isEmpty(){events.add("isEmpty");return values.isEmpty();}
  public Iterator<Object> iterator(){events.add("iterator");if(fail)throw new IllegalStateException("iterator");return values.iterator();}
 }
 private static Object installed(String id,List<String> events)throws Exception{return type("com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller$InstalledPlugin").getConstructor(String.class,List.class).newInstance(id,events);}
 private static void statuses()throws Exception {
  String n="PluginManagerScreen$lambda$13$0";
  for(int mode=0;mode<11;mode++){
   List<String> events=new ArrayList<String>();TraceMap failures=new TraceMap(events);TraceList list=new TraceList(events);
   String id=new String("id");Object state;
   if(mode==1||mode==2)failures.put(new String("id"),mode==1?"failure":null);
   if(mode==1||mode==2||mode==3||mode==4){list.values.add(installed("other",events));list.values.add(installed(new String("id"),events));}
   if(mode==5)failures.fail=true;if(mode==6){list.fail=true;list.values.add(installed("other",events));}if(mode==7)list.values.add(null);
   state=type(P+"PluginManagerState").getConstructor(List.class,Map.class,List.class).newInstance(list,mode==8?null:failures,events);
   if(mode==9)id=null;if(mode==10)state=null;
   String result=null,exception=null;try{result=((Enum<?>)call(n,state,id)).name();}catch(Throwable t){exception=error(t);}
   List<String> expected=new ArrayList<String>();String want=null,throwsName=null;
   if(mode==9||mode==10)throwsName="java.lang.NullPointerException";
   else {expected.add("failures");if(mode==8)throwsName="java.lang.NullPointerException";
    else {expected.add("contains:id");if(mode==5)throwsName="java.lang.IllegalStateException";
     else if(mode==1||mode==2)want="FAILED";
     else{expected.add("installed");expected.add("isEmpty");if(mode==0)want="MISSING";
      else if(mode==6){expected.add("iterator");throwsName="java.lang.IllegalStateException";}
      else if(mode==7){expected.add("iterator");throwsName="java.lang.NullPointerException";}
      else{expected.add("iterator");expected.add("id:other");expected.add("id:id");want="INSTALLED";}}}}
   record("status-"+mode,map("result",result,"exception",exception,"events",events),map("result",want,"exception",throwsName,"events",expected));
  }
 }
 private static void states()throws Exception {
  String[] gets={"InstallCard$lambda$1","PluginManagerScreen$lambda$1","PluginManagerScreen$lambda$4","PluginManagerScreen$lambda$7","access$PluginManagerScreen$lambda$4"};
  for(String n:gets)for(int mode=0;mode<4;mode++){
   List<String> events=new ArrayList<String>();Object value=mode==0?new String(" raw "):mode==1?null:mode==2?Integer.valueOf(7):"unused";
   State state=new State(value,events);if(mode==3)state.fail="get";Object got=null;String exception=null;
   try{got=call(n,state.object());}catch(Throwable t){exception=error(t);}
   record("state-get-"+n+"-"+mode,map("value",got,"sameReference",exception==null&&got==value,"exception",exception,"events",events),map("value",mode<2?value:null,"sameReference",mode<2,"exception",mode==2?"java.lang.ClassCastException":mode==3?"java.lang.IllegalStateException":null,"events",Arrays.asList("get")));
  }
  String[] sets={"InstallCard$lambda$2","PluginManagerScreen$lambda$2","PluginManagerScreen$lambda$5","PluginManagerScreen$lambda$8","access$PluginManagerScreen$lambda$5","access$PluginManagerScreen$lambda$8"};
  for(String n:sets)for(int mode=0;mode<3;mode++){
   List<String> events=new ArrayList<String>();String value=mode==1?null:new String(" raw ");State state=new State("old",events);if(mode==2)state.fail="set";String exception=null;
   try{call(n,state.object(),value);}catch(Throwable t){exception=error(t);}
   record("state-set-"+n+"-"+mode,map("sameReference",state.value==value,"value",state.value,"exception",exception,"events",events),map("sameReference",mode!=2,"value",mode==2?"old":value,"exception",mode==2?"java.lang.IllegalStateException":null,"events",Arrays.asList("set:"+value)));
  }
  for(int mode=0;mode<5;mode++){
   List<String> events=new ArrayList<String>();Object value=mode==0?Boolean.FALSE:mode==1?Boolean.TRUE:mode==2?null:mode==3?"wrong":Boolean.TRUE;
   State state=new State(value,events);if(mode==4)state.fail="get";Object got=null;String exception=null;try{got=call("PluginManagerScreen$lambda$10",state.object());}catch(Throwable t){exception=error(t);}
   record("state-boolean-get-"+mode,map("value",got,"exception",exception,"events",events),map("value",mode<2?value:null,"exception",mode==2?"java.lang.NullPointerException":mode==3?"java.lang.ClassCastException":mode==4?"java.lang.IllegalStateException":null,"events",Arrays.asList("get")));
  }
  for(String n:new String[]{"PluginManagerScreen$lambda$11","access$PluginManagerScreen$lambda$11"})for(boolean value:new boolean[]{false,true}){
   List<String> events=new ArrayList<String>();State state=new State(null,events);call(n,state.object(),value);record("state-boolean-set-"+n+"-"+value,map("value",state.value,"boxedSingleton",state.value==Boolean.valueOf(value),"events",events),map("value",value,"boxedSingleton",true,"events",Arrays.asList("set:"+value)));
  }
 }
 private static void urls()throws Exception {
  for(int mode=0;mode<9;mode++){
   final int m=mode;final List<String> events=new ArrayList<String>();Object raw=mode==2?" \t\n ":mode==3?null:mode==4?Integer.valueOf(1):" \thttps://example.test/a \n";
   State state=new State(raw,events);if(mode==7)state.fail="get";
   Object keyboard=mode==1?null:proxy("androidx.compose.ui.platform.SoftwareKeyboardController",(p,f,a)->{events.add("hide");if(m==5)throw new IllegalStateException("hide");return null;});
   Object callback=mode==8?null:proxy("kotlin.jvm.functions.Function1",(p,f,a)->{events.add("submit:"+a[0]);if(m==6)throw new IllegalStateException("submit");return "ignored";});
   Object got=null;String exception=null;try{got=call("InstallCard$lambda$3$0",keyboard,callback,state.object());}catch(Throwable t){exception=error(t);}
   List<String> want=new ArrayList<String>();if(mode!=1)want.add("hide");if(mode!=5)want.add("get");if(mode==0||mode==1||mode==2||mode==6)want.add("submit:"+(mode==2?"":"https://example.test/a"));
   String ex=mode==3||mode==8?"java.lang.NullPointerException":mode==4?"java.lang.ClassCastException":mode>=5&&mode<=7?"java.lang.IllegalStateException":null;
   record("url-submit-"+mode,map("exception",exception,"unit",got==unit,"events",events,"inputUnchanged",state.value==raw),map("exception",ex,"unit",ex==null,"events",want,"inputUnchanged",true));
  }
 }
 private static void actions()throws Exception {
  for(int mode=0;mode<4;mode++){
   List<String> events=new ArrayList<String>();State state=new State(mode==0?new String("id"):mode==1?"other":null,events);Object result=null;String exception=null;
   try{result=call("PluginManagerScreen$lambda$15$0$0$0",state.object(),mode==3?null:new String("id"));}catch(Throwable t){exception=error(t);}
   String value=mode==0||mode==3?null:"id";record("selection-toggle-"+mode,map("value",state.value,"unit",result==unit,"exception",exception,"events",events),map("value",value,"unit",mode!=3,"exception",mode==3?"java.lang.NullPointerException":null,"events",mode==3?Collections.emptyList():Arrays.asList("get","set:"+value)));
  }
  for(String n:new String[]{"PluginManagerScreen$lambda$18$0$0","PluginManagerScreen$lambda$18$2$0$0","PluginManagerScreen$lambda$17$0$0"}){
   List<String> events=new ArrayList<String>();State state=new State("old",events);Object result=call(n,state.object());record("clear-"+n,map("value",state.value,"unit",result==unit,"events",events),map("value",null,"unit",true,"events",Arrays.asList("set:null")));
  }
  for(int mode=0;mode<3;mode++){
   final int m=mode;final List<String> events=new ArrayList<String>();State state=new State("old",events);if(mode==1)state.fail="set";
   Object cb=proxy("kotlin.jvm.functions.Function1",(p,f,a)->{events.add("remove:"+a[0]);if(m==2)throw new IllegalStateException("remove");return null;});
   String exception=null;Object result=null;try{result=call("PluginManagerScreen$lambda$18$1$0$0",cb,"id",state.object());}catch(Throwable t){exception=error(t);}
   record("remove-confirm-"+mode,map("value",state.value,"unit",result==unit,"exception",exception,"events",events),map("value",mode==1?"old":null,"unit",mode==0,"exception",mode==0?null:"java.lang.IllegalStateException","events",mode==1?Arrays.asList("set:null"):Arrays.asList("set:null","remove:id")));
  }
  for(String n:new String[]{"OverviewCard$lambda$2$0$1$0$0$0","PluginGroupCard$lambda$0$1$0$0$1$0"}){
   final List<String> events=new ArrayList<String>();final String id=new String("id");final boolean[] same={false};
   Object cb=proxy("kotlin.jvm.functions.Function1",(p,f,a)->{events.add("callback:"+a[0]);same[0]=a[0]==id;return null;});Object spec=type(P+"PluginSpec").getConstructor(String.class).newInstance(id);Object result=call(n,cb,spec);
   record("spec-forward-"+n,map("unit",result==unit,"sameId",same[0],"events",events),map("unit",true,"sameId",true,"events",Arrays.asList("callback:id")));
  }
 }
 private static void skips()throws Exception {
  for(String n:new String[]{"PluginManagerScreen$lambda$18$3","PluginManagerScreen$lambda$18$4"})for(int flags:new int[]{0,1,2,3,6,7})for(int mode=0;mode<2;mode++){
   final List<String> events=new ArrayList<String>();final int m=mode;Object composer=proxy("androidx.compose.runtime.Composer",(p,f,a)->{if(f.getName().equals("shouldExecute")){events.add("should:"+a[0]+":"+a[1]);if(m==1)throw new IllegalStateException("should");return false;}if(f.getName().equals("skipToGroupEnd")){events.add("skip");return null;}throw new AssertionError(f.getName());});
   Object result=null;String exception=null;try{result=call(n,null,composer,flags);}catch(Throwable t){exception=error(t);}
   List<String> want=new ArrayList<String>();want.add("should:"+((flags&3)!=2)+":"+(flags&1));if(mode==0)want.add("skip");
   record("composer-skip-"+n+"-"+flags+"-"+mode,map("unit",result==unit,"exception",exception,"events",events),map("unit",mode==0,"exception",mode==0?null:"java.lang.IllegalStateException","events",want));
  }
 }
 public static void main(String[] args)throws Exception {
  // args: secondary primary shapeClasses executableBoundaries android kotlin coroutines json output
  URL[] urls=new URL[8];for(int i=0;i<8;i++)urls[i]=Paths.get(args[i]).toUri().toURL();
  String[] targets={"PluginManagerScreenKt","PluginManagerScreenKt$PluginManagerScreen$1$1","PluginManagerScreenKt$PluginManagerScreen$2$1$1$1$1$1$1","PluginManagerScreenKt$WhenMappings","ComposableSingletons$PluginManagerScreenKt"};
  loader=new URLClassLoader(urls,null);try{
   for(String name:targets){String full=P+name;if(ClassLoader.getSystemResource(full.replace('.','/')+".class")!=null)throw new AssertionError("Parent shadow "+full);Class<?> c=type(full);Path expected=Paths.get(args[name.startsWith("Composable")?1:0]).toRealPath();URL source=c.getProtectionDomain().getCodeSource().getLocation();if(c.getClassLoader()!=loader||!Paths.get(source.toURI()).toRealPath().equals(expected))throw new AssertionError("Bad target origin "+full);origins.add(map("class",full,"codeSource",source.toString(),"declaredMethods",c.getDeclaredMethods().length,"declaredFields",c.getDeclaredFields().length));}
   screen=type(P+"PluginManagerScreenKt");unit=type("kotlin.Unit").getField("INSTANCE").get(null);
   formats();statuses();states();urls();actions();skips();
   Files.write(Paths.get(args[8]),(json(map("cases",cases,"origins",origins,"targetOriginsVerified",true,"executedEntrypoints",executed)).toString()+"\n").getBytes(StandardCharsets.UTF_8));
  }finally{loader.close();}
 }
}
