import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;

/** Each fixture owns a fresh parentless loader; targets are never on the harness classpath. */
public final class CoreCollectHarness {
 static final String P="com.github.tvbox.osc.cache.";
 static Map<String,Object> map(Object... pairs){Map<String,Object> m=new LinkedHashMap<String,Object>();for(int i=0;i<pairs.length;i+=2)m.put((String)pairs[i],pairs[i+1]);return m;}
 static JsonValue json(Object v){
  if(v==null)return JsonValue.NULL;if(v instanceof JsonValue)return (JsonValue)v;
  if(v instanceof Boolean)return (Boolean)v?JsonValue.TRUE:JsonValue.FALSE;
  if(v instanceof Number)return Json.createObjectBuilder().add("v",((Number)v).longValue()).build().get("v");
  if(v instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?> e:((Map<?,?>)v).entrySet())b.add(String.valueOf(e.getKey()),json(e.getValue()));return b.build();}
  if(v instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object x:(Iterable<?>)v)b.add(json(x));return b.build();}
  return Json.createObjectBuilder().add("v",String.valueOf(v)).build().get("v");
 }
 static Throwable unwrap(Throwable t){while(t instanceof InvocationTargetException)t=((InvocationTargetException)t).getTargetException();return t;}
 static String s(JsonObject o,String k){return o.isNull(k)?null:o.getString(k);}
 static Object call(Class<?> c,String name,Class<?>[] types,Object... a)throws Exception{return c.getMethod(name,types).invoke(null,a);}
 public static void main(String[] args)throws Exception{
  Path target=Paths.get(args[0]).toRealPath(), adapters=Paths.get(args[1]).toRealPath(), jsonJar=Paths.get(args[2]).toRealPath();
  JsonArray fixtures;try(InputStream in=Files.newInputStream(Paths.get(args[3]))){fixtures=Json.createReader(in).readArray();}
  JsonArray owners;try(InputStream in=Files.newInputStream(Paths.get(args[8]))){owners=Json.createReader(in).readArray();}
  List<Object> results=new ArrayList<Object>();
  for(JsonValue f:fixtures){JsonObject fixture=(JsonObject)f;
   try(URLClassLoader loader=new URLClassLoader(new URL[]{target.toUri().toURL(),adapters.toUri().toURL(),jsonJar.toUri().toURL()},null)){
    List<Object> origins=new ArrayList<Object>();
    for(JsonValue name:owners){String n=((JsonString)name).getString().replace('/','.');Class<?> t=Class.forName(n,false,loader);
     URL origin=t.getProtectionDomain().getCodeSource().getLocation();
     if(t.getClassLoader()!=loader||!Paths.get(origin.toURI()).toRealPath().equals(target))throw new AssertionError("Wrong target origin: "+n+" "+origin);
     origins.add(map("class",n,"codeSource",origin.toString(),"parentless",loader.getParent()==null));
    }
    Class<?> bridge=Class.forName("core.collect.fixture.CollectBridge",true,loader), model=Class.forName(P+"VodCollect",true,loader);
    if(!Paths.get(bridge.getProtectionDomain().getCodeSource().getLocation().toURI()).toRealPath().equals(adapters))throw new AssertionError("Wrong adapter origin");
    Class<?> info=Class.forName("com.github.tvbox.osc.bean.VodInfo",true,loader), facade=Class.forName(P+"RoomDataManger",true,loader);
    Object entity=model.getConstructor().newInstance();Map<String,Object> defaults=new LinkedHashMap<String,Object>();
    defaults.put("id",model.getMethod("getId").invoke(entity));
    for(String key:new String[]{"vodId","updateTime","sourceKey","name","pic"})defaults.put(key,model.getField(key).get(entity));
    model.getMethod("setId",int.class).invoke(entity,-2147483648);defaults.put("setGetId",model.getMethod("getId").invoke(entity));
    defaults.put("serializable",java.io.Serializable.class.isAssignableFrom(model));
    call(bridge,"start",new Class[]{String.class,String.class,String.class,String.class,String.class},args[5],args[6],fixture.getString("db"),fixture.getString("fault",""),args[7]);
    List<Object> steps=new ArrayList<Object>();
    try{for(JsonValue raw:fixture.getJsonArray("ops")){JsonObject op=(JsonObject)raw;
     call(bridge,"configure",new Class[]{String.class,int.class},op.getString("failStage",""),op.getInt("failAt",1));
     Object v=null;if(!op.getBoolean("nullInfo",false)){v=info.getConstructor().newInstance();for(String k:new String[]{"id","name","pic"})info.getField(k).set(v,s(op,k));}
     long before=System.currentTimeMillis();Object result=null;String exception=null,message=null;List<String> stack=new ArrayList<String>();
     try{
      String entry=op.getString("entry");
      if(entry.equals("insert"))result=facade.getMethod("insertVodCollect",String.class,info).invoke(null,s(op,"source"),v);
      else if(entry.equals("delete"))result=facade.getMethod("deleteVodCollect",String.class,info).invoke(null,s(op,"source"),v);
      else if(entry.equals("set"))result=facade.getMethod("setVodCollect",String.class,info,boolean.class).invoke(null,s(op,"source"),v,op.getBoolean("saved"));
      else if(entry.equals("id"))result=facade.getMethod("deleteVodCollect",int.class).invoke(null,op.getInt("rowId"));
      else if(entry.equals("clear"))result=facade.getMethod("deleteVodCollectAll").invoke(null);
      else throw new AssertionError("Unknown entry "+entry);
     }catch(Throwable error){Throwable t=unwrap(error);exception=t.getClass().getName();message=t.getMessage();for(StackTraceElement e:t.getStackTrace())stack.add(e.toString());}
     long after=System.currentTimeMillis();
     JsonArray events=Json.createReader(new StringReader((String)call(bridge,"eventsJson",new Class[]{}))).readArray();
     JsonArray sql=Json.createReader(new StringReader((String)call(bridge,"sqlJson",new Class[]{}))).readArray();
     JsonObject snapshot=Json.createReader(new StringReader((String)call(bridge,"snapshot",new Class[]{}))).readObject();
     JsonArray retained=Json.createReader(new StringReader((String)call(bridge,"retainedJson",new Class[]{}))).readArray();
     steps.add(map("result",result,"exception",exception,"message",message,"stack",stack,"window",Arrays.asList(before,after),"events",events,"sql",sql,"retainedInsertEntities",retained,"snapshot",snapshot));
    }}finally{call(bridge,"close",new Class[]{});}
    results.add(map("name",fixture.getString("name"),"origins",origins,"model",defaults,"steps",steps));
   }
  }
  try(Writer out=Files.newBufferedWriter(Paths.get(args[4]),StandardCharsets.UTF_8)){out.write(json(results).toString()+"\n");}
 }
}
