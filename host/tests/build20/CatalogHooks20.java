import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import javax.json.*;

/** New build.20 catalog APIs execute from the exact candidate Catalog DEX. */
public final class CatalogHooks20 {
 private static final String C="com.koreplay.plugins.open.OpenPluginCatalog";
 private static final String P="com.github.tvbox.osc.mobile.plugins.manager.";
 private static final List<Object> cases=new ArrayList<Object>(),origins=new ArrayList<Object>();
 private static Class<?> catalog;
 private static Map<String,Object> map(Object... a){Map<String,Object> m=new LinkedHashMap<String,Object>();for(int i=0;i<a.length;i+=2)m.put((String)a[i],a[i+1]);return m;}
 private static JsonValue json(Object x){if(x==null)return JsonValue.NULL;if(x instanceof Boolean)return (Boolean)x?JsonValue.TRUE:JsonValue.FALSE;if(x instanceof Number)return Json.createObjectBuilder().add("v",((Number)x).longValue()).build().get("v");if(x instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?> e:((Map<?,?>)x).entrySet())b.add(String.valueOf(e.getKey()),json(e.getValue()));return b.build();}if(x instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object v:(Iterable<?>)x)b.add(json(v));return b.build();}return Json.createObjectBuilder().add("v",String.valueOf(x)).build().get("v");}
 private static void record(String n,Object actual,Object expected){cases.add(map("name",n,"actual",actual,"expected",expected));}
 private static Object call(String n,String id)throws Exception{return catalog.getMethod(n,String.class).invoke(null,id);}
 private static void origin(Class<?> type,Path expected)throws Exception{Path found=Paths.get(type.getProtectionDomain().getCodeSource().getLocation().toURI()).toRealPath();if(!found.equals(expected.toRealPath()))throw new AssertionError("Wrong origin "+type.getName()+" "+found);origins.add(map("class",type.getName(),"origin",found.toString()));}
 public static void main(String[] args)throws Exception{
  URL[] cp=new URL[5];for(int i=0;i<5;i++)cp[i]=Paths.get(args[i]).toUri().toURL();
  try(URLClassLoader loader=new URLClassLoader(cp,null)){
   catalog=Class.forName(C,true,loader);for(String suffix:new String[]{"","$1","$Cached","$Entry"})origin(Class.forName(C+suffix,false,loader),Paths.get(args[1]));
   origin(Class.forName(P+"PluginGroup",false,loader),Paths.get(args[0]));origin(Class.forName(P+"PluginSpec",false,loader),Paths.get(args[0]));
   Class<?> model=Class.forName("com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller$InstalledPlugin",true,loader);origin(model,Paths.get(args[2]));
   List<String> titles=Arrays.asList("界面","运行环境","播放引擎","扩展功能","其他插件");
   @SuppressWarnings("unchecked") List<String> first=(List<String>)catalog.getMethod("groupTitles").invoke(null);
   record("group-titles",map("value",new ArrayList<String>(first)),map("value",titles));first.set(0,"changed");
   record("group-titles-copy",map("value",catalog.getMethod("groupTitles").invoke(null)),map("value",titles));
   record("unknown-group",map("value",call("group","unseen")),map("value","其他插件"));
   record("unknown-order",map("value",call("orderKey","unseen")),map("value","2147484648:unseen"));
   Path root=Paths.get(args[5]);Files.createDirectory(root);List<Object> installed=new ArrayList<Object>();
   String[][] data={{"ui","ui","10","界面"},{"runtime","runtime","-2147483648","运行环境"},{"player","player","2147483647","播放引擎"},{"extension","extension","30","扩展功能"},{"other","unexpected","1000","其他插件"},{"aa","player","20","播放引擎"},{"bb","player","20","播放引擎"}};
   Constructor<?> ctor=model.getConstructor(String.class,String.class,String.class,File.class,boolean.class,String.class,String.class);
   for(String[] row:data){Path file=root.resolve(row[0]+".koreplugin");String metadata=Json.createObjectBuilder().add("pluginId",row[0]).add("category",row[1]).add("displayOrder",Integer.parseInt(row[2])).build().toString();try(ZipOutputStream z=new ZipOutputStream(Files.newOutputStream(file))){z.putNextEntry(new ZipEntry("plugin.json"));z.write(metadata.getBytes(StandardCharsets.UTF_8));z.closeEntry();}installed.add(ctor.newInstance(row[0],"1.0","arm64-v8a",file.toFile(),false,row[0],"description"));}
   catalog.getMethod("remember",List.class).invoke(null,installed);
   for(String[] row:data)record("metadata-group-"+row[0],map("value",call("group",row[0])),map("value",row[3]));
   record("minimum-order",map("value",call("orderKey","runtime")),map("value","0000000000:runtime"));
   record("maximum-order",map("value",call("orderKey","player")),map("value","4294967295:player"));
   record("tie-id-order",map("before",((String)call("orderKey","aa")).compareTo((String)call("orderKey","bb"))<0),map("before",true));
   Files.write(Paths.get(args[6]),(json(map("cases",cases,"origins",origins,"targetOriginsVerified",true)).toString()+"\n").getBytes(StandardCharsets.UTF_8));
  }
 }
}
