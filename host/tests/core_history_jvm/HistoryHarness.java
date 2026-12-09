import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;

/** Each scenario gets complete target classes on one parentless loader. */
public final class HistoryHarness {
 static final String P="com.github.tvbox.osc.cache.";
 static Map<String,Object> map(Object...p){Map<String,Object>m=new LinkedHashMap<String,Object>();for(int i=0;i<p.length;i+=2)m.put((String)p[i],p[i+1]);return m;}
 static JsonValue json(Object v){if(v==null)return JsonValue.NULL;if(v instanceof JsonValue)return(JsonValue)v;if(v instanceof Boolean)return(Boolean)v?JsonValue.TRUE:JsonValue.FALSE;if(v instanceof Number)return Json.createObjectBuilder().add("v",((Number)v).longValue()).build().get("v");if(v instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?>e:((Map<?,?>)v).entrySet())b.add(String.valueOf(e.getKey()),json(e.getValue()));return b.build();}if(v instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object x:(Iterable<?>)v)b.add(json(x));return b.build();}return Json.createObjectBuilder().add("v",String.valueOf(v)).build().get("v");}
 static Throwable unwrap(Throwable t){while(t instanceof InvocationTargetException)t=((InvocationTargetException)t).getTargetException();return t;}
 static String str(JsonObject o,String k){return o.isNull(k)?null:o.getString(k);}
 static Object call(Class<?>c,String n,Class<?>[]t,Object...a)throws Exception{return c.getMethod(n,t).invoke(null,a);}
 static Object field(JsonObject o,String k){if(o.isNull(k))return null;JsonValue v=o.get(k);if(v.getValueType()==JsonValue.ValueType.STRING)return((JsonString)v).getString();if(v.getValueType()==JsonValue.ValueType.NUMBER)return((JsonNumber)v).longValue();if(v.getValueType()==JsonValue.ValueType.TRUE)return true;if(v.getValueType()==JsonValue.ValueType.FALSE)return false;return v.toString();}
 static Object info(Class<?> c,JsonObject o)throws Exception{
  Object x=c.getConstructor().newInstance();
  for(String n:new String[]{"id","name","pic","playFlag","playNote","watchedEpisodeName"}) if(has(c,n))c.getField(n).set(x,str(o,n));
  for(String n:new String[]{"playPosition","totalDuration"})if(has(c,n))c.getField(n).setLong(x,o.getJsonNumber(n).longValue());
  for(String n:new String[]{"playIndex","watchedEpisodeIndex","watchedEpisodeCount"})if(has(c,n))c.getField(n).setInt(x,o.getInt(n,0));
  if(has(c,"seriesMap")){LinkedHashMap<String,ArrayList<String>> m=new LinkedHashMap<String,ArrayList<String>>();m.put("season-A",new ArrayList<String>(Arrays.asList("episode-A")));c.getField("seriesMap").set(x,m);}
  if(has(c,"seriesFlags"))c.getField("seriesFlags").set(x,new ArrayList<String>(Arrays.asList("flag-A")));
  return x;
 }
 static boolean has(Class<?>c,String n){try{c.getField(n);return true;}catch(NoSuchFieldException e){return false;}}
 static Object infoView(Object x)throws Exception{if(x==null)return null;Class<?>c=x.getClass();Map<String,Object>m=new LinkedHashMap<String,Object>();for(String n:new String[]{"id","name","playPosition","totalDuration","playFlag","playIndex","watchedEpisodeName","watchedEpisodeIndex","watchedEpisodeCount","playNote","seriesMap","seriesFlags"})if(has(c,n)){Object v=c.getField(n).get(x);m.put(n,v instanceof Map||v instanceof List?String.valueOf(v):v);}return m;}
 public static void main(String[]a)throws Exception{
  Path target=Paths.get(a[0]).toRealPath(), adapters=Paths.get(a[1]).toRealPath(), gson=Paths.get(a[2]).toRealPath(), android=Paths.get(a[3]).toRealPath(), jsonJar=Paths.get(a[4]).toRealPath(), fixturesPath=Paths.get(a[5]), outputPath=Paths.get(a[6]);
  JsonArray fixtures;try(InputStream in=Files.newInputStream(fixturesPath)){fixtures=Json.createReader(in).readArray();}
  JsonArray owners;try(InputStream in=Files.newInputStream(Paths.get(a[7]))){owners=Json.createReader(in).readArray();}
  List<Object> results=new ArrayList<Object>();
  for(JsonValue raw:fixtures){JsonObject f=(JsonObject)raw;try(URLClassLoader loader=new URLClassLoader(new URL[]{target.toUri().toURL(),adapters.toUri().toURL(),gson.toUri().toURL(),android.toUri().toURL(),jsonJar.toUri().toURL()},ClassLoader.getSystemClassLoader().getParent())){
   Class<?>bridge=Class.forName("core.history.fixture.HistoryBridge",true,loader), facade=Class.forName(P+"RoomDataManger",true,loader), infoClass=Class.forName("com.github.tvbox.osc.bean.VodInfo",true,loader), model=Class.forName(P+"VodRecord",true,loader);
   if(!Paths.get(bridge.getProtectionDomain().getCodeSource().getLocation().toURI()).toRealPath().equals(adapters))throw new AssertionError("Wrong adapter origin");
   List<Object> origins=new ArrayList<Object>();for(JsonValue v:owners){String n=((JsonString)v).getString().replace('/','.');Class<?>t=Class.forName(n,false,loader);URL u=t.getProtectionDomain().getCodeSource().getLocation();if(t.getClassLoader()!=loader||!Paths.get(u.toURI()).toRealPath().equals(target))throw new AssertionError("Wrong actual target origin: "+n+" "+u);origins.add(map("class",n,"codeSource",u.toString(),"isolatedPlatformParent",loader.getParent()==ClassLoader.getSystemClassLoader().getParent()));}
   call(bridge,"start",new Class[]{String.class,String.class,String.class,String.class,String.class,boolean.class},a[8],a[9],f.getString("db"),a[10],f.getString("failStage",""),f.getBoolean("merge",false));
   call(bridge,"configure",new Class[]{String.class,int.class},f.getString("failStage",""),f.getInt("failAt",1));
   Object arg=f.getBoolean("nullInfo",false)?null:info(infoClass,f.getJsonObject("info"));String entry=f.getString("entry");long before=System.currentTimeMillis();Object result=null;String exception=null,message=null;List<String>stack=new ArrayList<String>();
   try{if(entry.equals("save"))result=facade.getMethod("insertVodRecord",String.class,String.class,infoClass).invoke(null,str(f,"apiUrl"),str(f,"sourceKey"),arg);
    else if(entry.equals("get"))result=facade.getMethod("getVodInfo",String.class,String.class,String.class).invoke(null,str(f,"apiUrl"),str(f,"sourceKey"),str(f,"vodId"));
    else if(entry.equals("remove")){Class<?>dao=Class.forName(P+"VodRecordDao",true,loader);Object d=Class.forName("core.history.fixture.HistoryBridge$TestDao",true,loader).getConstructor().newInstance();result=facade.getMethod("removeSameNameVodRecords",dao,String.class,String.class,infoClass).invoke(null,d,str(f,"apiUrl"),str(f,"sourceKey"),arg);}
    else throw new AssertionError("Unknown entry "+entry);
   }catch(Throwable e){Throwable t=unwrap(e);t.printStackTrace();exception=t.getClass().getName();message=t.getMessage();for(StackTraceElement x:t.getStackTrace())stack.add(x.toString());}
   long after=System.currentTimeMillis();String events=(String)call(bridge,"eventsJson",new Class[]{}), sql=(String)call(bridge,"sqlJson",new Class[]{}), snap=(String)call(bridge,"snapshot",new Class[]{});Object resultView=result==null?null:(result.getClass()==infoClass?infoView(result):String.valueOf(result));
   call(bridge,"close",new Class[]{});results.add(map("name",f.getString("name"),"origins",origins,"window",Arrays.asList(before,after),"events",Json.createReader(new StringReader(events)).readArray(),"sql",Json.createReader(new StringReader(sql)).readArray(),"snapshot",Json.createReader(new StringReader(snap)).readObject(),"result",resultView,"exception",exception,"message",message,"stack",stack,"savedInfo",infoView(arg)));
  }}
  try(Writer out=Files.newBufferedWriter(outputPath,StandardCharsets.UTF_8)){out.write(json(results).toString()+"\n");}
 }
}
