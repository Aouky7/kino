import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;

/** Runs SourceBean loaded from a complete actual core DEX conversion. */
public final class SourceBeanHarness {
  static Map<String,Object> map(Object... pairs) {
    Map<String,Object> result=new LinkedHashMap<String,Object>();
    for(int i=0;i<pairs.length;i+=2) result.put((String)pairs[i],pairs[i+1]);
    return result;
  }
  static JsonValue json(Object value) {
    if(value==null) return JsonValue.NULL;
    if(value instanceof JsonValue) return (JsonValue)value;
    if(value instanceof Boolean) return (Boolean)value?JsonValue.TRUE:JsonValue.FALSE;
    if(value instanceof Number) return Json.createObjectBuilder().add("v",((Number)value).longValue()).build().get("v");
    if(value instanceof Map) {
      JsonObjectBuilder b=Json.createObjectBuilder();
      for(Map.Entry<?,?> e:((Map<?,?>)value).entrySet()) b.add(String.valueOf(e.getKey()),json(e.getValue()));
      return b.build();
    }
    if(value instanceof Iterable) {
      JsonArrayBuilder b=Json.createArrayBuilder();
      for(Object item:(Iterable<?>)value) b.add(json(item));
      return b.build();
    }
    return Json.createObjectBuilder().add("v",String.valueOf(value)).build().get("v");
  }
  static Object fieldView(Object value,Class<?> type)throws Exception {
    Map<String,Object> fields=new LinkedHashMap<String,Object>();
    for(String name:new String[]{"api","categories","category","changeable","clickSelector","ext","filterable","genre","header","hide","indexs","jar","key","name","playerType","playerUrl","push","quickSearch","searchable","style","timeout","type"})
      fields.put(name,type.getField(name).get(value));
    return fields;
  }
  static Object getterView(Object value,Class<?> type)throws Exception {
    Map<String,Object> getters=new LinkedHashMap<String,Object>();
    for(String name:new String[]{"getApi","getCategories","getCategory","getClickSelector","getExt","getGenre","getHeader","getHide","getIndexs","getJar","getKey","getName","getPlayTimeoutSeconds","getPlayerUrl","getStyle","getType","isPush","isSearchable"})
      getters.put(name,type.getMethod(name).invoke(value));
    return getters;
  }
  static Object parse(Class<?> gsonType,Object gson,String raw,Class<?> target)throws Exception {
    return gsonType.getMethod("fromJson",String.class,Class.class).invoke(gson,raw,target);
  }
  static void setterNull(Object value,Class<?> type,boolean categories)throws Exception {
    for(String name:new String[]{"setApi","setCategory","setClickSelector","setExt","setGenre","setHeader","setJar","setKey","setName","setPlayerUrl","setStyle"})
      type.getMethod(name,String.class).invoke(value,new Object[]{null});
    if(categories) type.getMethod("setCategories",ArrayList.class).invoke(value,new Object[]{null});
  }
  static Object setterValues(Class<?> gsonType,Object gson,String raw,Class<?> type)throws Exception {
    Object input=parse(gsonType,gson,raw,type),bean=type.getConstructor().newInstance();
    for(Field field:type.getFields()) {
      String name=field.getName();
      type.getMethod("set"+Character.toUpperCase(name.charAt(0))+name.substring(1),field.getType()).invoke(bean,field.get(input));
    }
    return bean;
  }
  static String origin(Class<?> type)throws Exception {
    return Paths.get(type.getProtectionDomain().getCodeSource().getLocation().toURI()).toRealPath().toString();
  }
  static Object observation(JsonObject fixture,Class<?> gsonType,Object gson,Class<?> beanType,String target,String gsonJar,boolean parentless)throws Exception {
    String name=fixture.getString("name"),operation=fixture.getString("operation","parse");
    try {
      Object bean;
      if(operation.startsWith("set-null")) {
        bean=beanType.getConstructor().newInstance();
        setterNull(bean,beanType,operation.endsWith("categories"));
      } else if(operation.equals("construct")) bean=beanType.getConstructor().newInstance();
      else if(operation.equals("set-values")) bean=setterValues(gsonType,gson,fixture.getString("raw"),beanType);
      else bean=parse(gsonType,gson,fixture.getString("raw"),beanType);
      String serialized=(String)gsonType.getMethod("toJson",Object.class).invoke(gson,bean);
      Object roundTrip=parse(gsonType,gson,serialized,beanType);
      return map("name",name,"exception",null,"fields",fieldView(bean,beanType),"getter",getterView(bean,beanType),
          "serialized",serialized,"roundTripFields",fieldView(roundTrip,beanType),"roundTripGetter",getterView(roundTrip,beanType),
          "targetCodeSource",target,"gsonCodeSource",gsonJar,"isolatedPlatformParent",parentless);
    } catch(InvocationTargetException error) {
      Throwable cause=error.getCause();
      return map("name",name,"exception",cause.getClass().getName(),"targetCodeSource",target,
          "gsonCodeSource",gsonJar,"isolatedPlatformParent",parentless);
    }
  }
  public static void main(String[] args)throws Exception {
    Path target=Paths.get(args[0]).toRealPath(),gsonJar=Paths.get(args[1]).toRealPath(),jsonJar=Paths.get(args[2]).toRealPath();
    Path fixtures=Paths.get(args[3]),output=Paths.get(args[4]);
    URL[] urls={gsonJar.toUri().toURL(),target.toUri().toURL(),jsonJar.toUri().toURL()};
    try(URLClassLoader loader=new URLClassLoader(urls,ClassLoader.getSystemClassLoader().getParent())) {
      Class<?> gsonType=Class.forName("com.google.gson.Gson",true,loader);
      Class<?> beanType=Class.forName("com.github.tvbox.osc.bean.SourceBean",true,loader);
      String targetOrigin=origin(beanType),gsonOrigin=origin(gsonType);
      boolean parentless=loader.getParent()==ClassLoader.getSystemClassLoader().getParent();
      if(!target.equals(Paths.get(targetOrigin))||!gsonJar.equals(Paths.get(gsonOrigin))||!parentless)
        throw new AssertionError("Wrong SourceBean/Gson origin or classloader parent");
      Object gson=gsonType.getConstructor().newInstance();
      JsonArray input;try(InputStream stream=Files.newInputStream(fixtures)){input=Json.createReader(stream).readArray();}
      List<Object> observations=new ArrayList<Object>();
      for(JsonValue row:input) observations.add(observation((JsonObject)row,gsonType,gson,beanType,targetOrigin,gsonOrigin,parentless));
      try(Writer writer=Files.newBufferedWriter(output,StandardCharsets.UTF_8)) {
        writer.write(json(observations).toString());writer.write("\n");
      }
    }
  }
}
