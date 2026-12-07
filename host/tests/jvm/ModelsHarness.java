import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import javax.json.*;

/** Parentless actual-DEX model replay. Presentation boundaries never define targets. */
public final class ModelsHarness {
    private static final String P = "com.github.tvbox.osc.mobile.plugins.manager.";
    private static final String C = "com.koreplay.plugins.open.OpenPluginCatalog";
    private static final String I = "androidx.compose.ui.graphics.vector.ImageVector";
    private static final List<Object> cases = new ArrayList<Object>();
    private static final List<Object> origins = new ArrayList<Object>();
    private static Path target, common, boundaries, json, kotlin, root;
    private static int serial;

    private static Map<String,Object> map(Object... pairs) {
        Map<String,Object> result = new LinkedHashMap<String,Object>();
        for (int i=0; i<pairs.length; i+=2) result.put((String)pairs[i], pairs[i+1]);
        return result;
    }
    private static JsonValue value(Object object) {
        if (object == null) return JsonValue.NULL;
        if (object instanceof Boolean) return (Boolean)object ? JsonValue.TRUE : JsonValue.FALSE;
        if (object instanceof Number) return Json.createObjectBuilder().add("v", ((Number)object).longValue()).build().get("v");
        if (object instanceof Map) {
            JsonObjectBuilder builder=Json.createObjectBuilder();
            for (Object item: ((Map<?,?>)object).entrySet()) {
                Map.Entry<?,?> entry=(Map.Entry<?,?>)item;
                builder.add(String.valueOf(entry.getKey()),value(entry.getValue()));
            }
            return builder.build();
        }
        if (object instanceof Iterable) {
            JsonArrayBuilder builder=Json.createArrayBuilder();
            for (Object item:(Iterable<?>)object) builder.add(value(item));
            return builder.build();
        }
        return Json.createObjectBuilder().add("v",String.valueOf(object)).build().get("v");
    }
    private static void record(String name, Object actual, Object expected) {
        cases.add(map("name", name, "actual", actual, "expected", expected));
    }
    private static Object get(Object object, String method) throws Exception {
        return object.getClass().getMethod(method).invoke(object);
    }
    private static Throwable unwrap(Throwable error) {
        while (error instanceof InvocationTargetException) error=((InvocationTargetException)error).getTargetException();
        return error;
    }
    private static final class Env implements AutoCloseable {
        final URLClassLoader loader;
        final Class<?> group, spec, image;
        final Path directory;
        Env() throws Exception {
            directory=root.resolve("case-"+(++serial)); Files.createDirectory(directory);
            loader=new URLClassLoader(new URL[]{target.toUri().toURL(), common.toUri().toURL(),
                    boundaries.toUri().toURL(),json.toUri().toURL(),kotlin.toUri().toURL()}, null);
            group=checked(P+"PluginGroup",target); spec=checked(P+"PluginSpec",target);
            image=checked(I,boundaries);
            for (String suffix:new String[]{"", "$1", "$Cached", "$Entry"}) checked(C+suffix,common);
            checked(P+"PluginManagerState",boundaries);
            checked("com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller$InstalledPlugin",boundaries);
        }
        Class<?> checked(String name,Path expected) throws Exception {
            Class<?> type=Class.forName(name,false,loader);
            URL location=type.getProtectionDomain().getCodeSource().getLocation();
            if (!Paths.get(location.toURI()).toRealPath().equals(expected.toRealPath()) || type.getClassLoader()!=loader)
                throw new AssertionError("Unexpected origin: "+name+" "+location);
            origins.add(map("class",name,"codeSource",location.toString()));
            return type;
        }
        Object icon(String label) throws Exception { return image.getConstructor(String.class).newInstance(label); }
        Object spec(String id,String description,Object icon) throws Exception {
            return spec.getConstructor(String.class,String.class,image).newInstance(id,description,icon);
        }
        Object group(String title,String hint,List<?> plugins) throws Exception {
            return group.getConstructor(String.class,String.class,List.class).newInstance(title,hint,plugins);
        }
        Class<?> type(String name) throws Exception { return Class.forName(name,true,loader); }
        public void close() throws Exception { loader.close(); }
    }

    private static void declarations() throws Exception {
        for (String name:new String[]{"PluginGroup","PluginSpec"}) try (Env env=new Env()) {
            Class<?> type=name.equals("PluginGroup")?env.group:env.spec;
            List<String> fields=new ArrayList<String>(), methods=new ArrayList<String>();
            for (Field field:type.getDeclaredFields()) fields.add(field.getName()+":"+field.getType().getName()+":"+Modifier.toString(field.getModifiers()));
            for (Method method:type.getDeclaredMethods()) methods.add(method.getName()+":"+method.getReturnType().getName()+":"+Modifier.toString(method.getModifiers()));
            Collections.sort(fields); Collections.sort(methods);
            List<String> expectedFields=name.equals("PluginGroup")?
                Arrays.asList("hint:java.lang.String:private final","plugins:java.util.List:private final","title:java.lang.String:private final"):
                Arrays.asList("description:java.lang.String:private final","icon:"+I+":private final","id:java.lang.String:private final");
            List<String> expectedMethods=name.equals("PluginGroup")?
                Arrays.asList("getHint:java.lang.String:public final","getPlugins:java.util.List:public final","getTitle:java.lang.String:public final"):
                Arrays.asList("getDescription:java.lang.String:public final","getIcon:"+I+":public final","getId:java.lang.String:public final");
            record("declaration-"+name,map("classFlags",Modifier.toString(type.getModifiers()),"fields",fields,
                   "methods",methods,"constructors",type.getDeclaredConstructors().length),
                   map("classFlags","public final","fields",expectedFields,"methods",expectedMethods,"constructors",1));
        }
    }
    private static void valuesAndIdentity() throws Exception {
        String[][] values={{"title","hint"},{"",""},{"相同🧩","相同🧩"},{"  raw\n","\tΩ"}};
        for (int i=0;i<values.length;i++) try (Env env=new Env()) {
            String a=new String(values[i][0]),b=new String(values[i][1]);
            Object icon=env.icon("icon-"+i), spec=env.spec(a,b,icon);
            record("spec-identity-"+i,map("id",get(spec,"getId"),"description",get(spec,"getDescription"),
                "idSame",get(spec,"getId")==a,"descriptionSame",get(spec,"getDescription")==b,"iconSame",get(spec,"getIcon")==icon),
                map("id",a,"description",b,"idSame",true,"descriptionSame",true,"iconSame",true));
            List<Object> list=new ArrayList<Object>(); list.add(spec);
            Object group=env.group(a,b,list);
            record("group-identity-"+i,map("title",get(group,"getTitle"),"hint",get(group,"getHint"),
                "titleSame",get(group,"getTitle")==a,"hintSame",get(group,"getHint")==b,"listSame",get(group,"getPlugins")==list,
                "elementSame",((List<?>)get(group,"getPlugins")).get(0)==spec),
                map("title",a,"hint",b,"titleSame",true,"hintSame",true,"listSame",true,"elementSame",true));
        }
    }
    private static void nulls() throws Exception {
        for (boolean group:new boolean[]{false,true}) for (int mask=1;mask<8;mask++) try (Env env=new Env()) {
            Object third=group?new ArrayList<Object>():env.icon("null-test");
            Object[] args={new String("first"),new String("second"),third};
            for (int i=0;i<3;i++) if ((mask&(1<<i))!=0) args[i]=null;
            String exception="accepted";
            try {
                (group?env.group:env.spec).getConstructor(String.class,String.class,group?List.class:env.image).newInstance(args);
            } catch (Throwable error) { exception=unwrap(error).getClass().getName(); }
            record((group?"group":"spec")+"-null-mask-"+mask,map("exception",exception),map("exception","java.lang.NullPointerException"));
        }
    }
    private static final class ProbeList extends AbstractList<Object> {
        final List<String> calls=new ArrayList<String>();
        public Object get(int index) { calls.add("get"); throw new AssertionError("List must not be inspected"); }
        public int size() { calls.add("size"); throw new AssertionError("List must not be inspected"); }
        public Object[] toArray() { calls.add("toArray"); throw new AssertionError("List must not be copied"); }
    }
    @SuppressWarnings("unchecked")
    private static void lists() throws Exception {
        try (Env env=new Env()) {
            List<Object> source=new ArrayList<Object>(); Object a=new Object(),b=new Object();
            source.add(a); Object group=env.group("t","h",source);
            List<Object> returned=(List<Object>)get(group,"getPlugins");
            source.add(b); boolean add=returned.size()==2 && returned.get(1)==b;
            returned.set(0,b); boolean set=source.get(0)==b;
            returned.remove(1); boolean remove=source.size()==1;
            source.clear(); boolean clear=returned.isEmpty();
            record("group-list-bidirectional-mutations",map("same",returned==source,"addVisible",add,"setVisible",set,"removeVisible",remove,"clearVisible",clear),
                map("same",true,"addVisible",true,"setVisible",true,"removeVisible",true,"clearVisible",true));
        }
        for (int kind=0;kind<6;kind++) try (Env env=new Env()) {
            Object marker=new Object(); List<Object> list;
            switch(kind) {
                case 0: list=new LinkedList<Object>(); list.add(marker); break;
                case 1: list=Arrays.asList(marker); break;
                case 2: list=Collections.unmodifiableList(Arrays.asList(marker)); break;
                case 3: list=Collections.singletonList(null); break;
                case 4: list=new ArrayList<Object>(Arrays.asList(null,"raw",marker)); break;
                default: list=new ProbeList();
            }
            Object group=env.group("t","h",list); Object returned=get(group,"getPlugins");
            boolean untouched=!(list instanceof ProbeList)||((ProbeList)list).calls.isEmpty();
            record("group-list-kind-"+kind,map("sameReference",returned==list,"notInspected",untouched),
                map("sameReference",true,"notInspected",true));
        }
    }
    @SuppressWarnings("unchecked")
    private static void catalog(int mode) throws Exception {
        try (Env env=new Env()) {
            Class<?> installed=env.type("com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller$InstalledPlugin");
            Constructor<?> make=installed.getConstructor(String.class,String.class,String.class,File.class,boolean.class,String.class,String.class);
            List<Object> plugins=new ArrayList<Object>(); Map<String,String> failures=new LinkedHashMap<String,String>();
            Map<String,Object> originalIds=new HashMap<String,Object>();
            String[] ids={"ui","java","mpv","ext","custom"};
            String[] categories={"ui","runtime","player","extension","other"};
            String[] titles={"界面","运行环境","播放引擎","扩展功能","其他插件"};
            String[] hints={"界面插件独立安装","按数据源需要安装","按需安装播放引擎","安装并重新打开应用后生效","未分类或加载失败的插件"};
            if (mode==2) for (int index=0;index<ids.length;index++) {
                String id=new String(ids[index]); originalIds.put(id,id);
                Path file=env.directory.resolve(id+".koreplugin");
                String text=Json.createObjectBuilder().add("pluginId",id).add("category",categories[index])
                    .add("description","description-"+id).add("displayOrder",1000).build().toString();
                try (ZipOutputStream zip=new ZipOutputStream(Files.newOutputStream(file))) {
                    zip.putNextEntry(new ZipEntry("plugin.json")); zip.write(text.getBytes(StandardCharsets.UTF_8)); zip.closeEntry();
                }
                plugins.add(make.newInstance(id,"arm64-v8a","1",file.toFile(),index==3,"title-"+id,"fallback"));
            }
            if (mode>0) failures.put(new String("missing"),"fixture failure");
            Class<?> stateType=env.type(P+"PluginManagerState");
            Object state=stateType.getConstructor(List.class,Map.class,boolean.class).newInstance(plugins,failures,false);
            Class<?> catalog=env.checked(C,common);
            List<?> groups=(List<?>)catalog.getMethod("groups",stateType).invoke(null,state);
            List<?> flat=(List<?>)catalog.getMethod("specs",stateType).invoke(null,state);
            boolean snapshot=groups==catalog.getMethod("groups",stateType).invoke(null,state);
            Field tf=catalog.getDeclaredField("TITLES"),hf=catalog.getDeclaredField("HINTS");tf.setAccessible(true);hf.setAccessible(true);
            String[] rawTitles=(String[])tf.get(null),rawHints=(String[])hf.get(null);
            List<Object> groupTitles=new ArrayList<Object>(),descriptions=new ArrayList<Object>(),actualIds=new ArrayList<Object>();
            boolean trueModels=true,shared=true,stringsSame=true,iconsSame=true,idsSame=true,unmodifiable=true;
            int at=0;
            List<?> created=(List<?>)env.image.getField("created").get(null);
            for(Object group:groups) {
                trueModels &= group.getClass()==env.group;
                String title=(String)get(group,"getTitle"); groupTitles.add(title);
                int index=Arrays.asList(titles).indexOf(title);
                stringsSame &= index>=0 && title==rawTitles[index] && get(group,"getHint")==rawHints[index] && hints[index].equals(get(group,"getHint"));
                List<Object> groupSpecs=(List<Object>)get(group,"getPlugins");
                for(Object spec:groupSpecs) {
                    trueModels &= spec.getClass()==env.spec;
                    shared &= at<flat.size() && spec==flat.get(at++);
                    String id=(String)get(spec,"getId");actualIds.add(id);descriptions.add(get(spec,"getDescription"));
                    idsSame &= !originalIds.containsKey(id) || get(spec,"getId")==originalIds.get(id);
                    Object icon=get(spec,"getIcon"); boolean found=false;
                    for(Object original:created) if(original==icon) found=true;
                    iconsSame &= found;
                }
                try { groupSpecs.add(null); unmodifiable=false; } catch(UnsupportedOperationException expected) { }
            }
            List<String> expectedIds=mode==0?Collections.<String>emptyList():mode==1?Arrays.asList("missing"):Arrays.asList("ui","java","mpv","ext","custom","missing");
            List<String> expectedDescriptions=mode==0?Collections.<String>emptyList():mode==1?Arrays.asList("加载失败的插件"):
                Arrays.asList("description-ui","description-java","description-mpv","description-ext","description-custom","加载失败的插件");
            List<String> expectedTitles=mode==0?Collections.<String>emptyList():mode==1?Arrays.asList("其他插件"):Arrays.asList(titles);
            record("actual-catalog-models-"+mode,map("titles",groupTitles,"ids",actualIds,"descriptions",descriptions,
                "actualTargetClasses",trueModels,"groupFlatSameObjects",shared && at==flat.size(),"catalogStringReferences",stringsSame,
                "installedIdReferences",idsSame,"createdIconReferences",iconsSame,"catalogListUnmodifiable",unmodifiable,"snapshotSame",snapshot),
                map("titles",expectedTitles,"ids",expectedIds,"descriptions",expectedDescriptions,"actualTargetClasses",true,
                "groupFlatSameObjects",true,"catalogStringReferences",true,"installedIdReferences",true,"createdIconReferences",true,
                "catalogListUnmodifiable",true,"snapshotSame",true));
        }
    }
    public static void main(String[] args) throws Exception {
        target=Paths.get(args[0]);common=Paths.get(args[1]);boundaries=Paths.get(args[2]);json=Paths.get(args[3]);kotlin=Paths.get(args[4]);root=Paths.get(args[5]);
        if (Files.exists(root)) throw new AssertionError("Case root must be new"); Files.createDirectory(root);
        for (String name:new String[]{"PluginGroup","PluginSpec"})
            if (ClassLoader.getSystemResource((P+name).replace('.','/')+".class")!=null) throw new AssertionError("Parent target shadow");
        declarations();valuesAndIdentity();nulls();lists();for(int mode=0;mode<3;mode++) catalog(mode);
        JsonValue result=value(map("cases",cases,"origins",origins,"targetOriginsVerified",true));
        Files.write(Paths.get(args[6]),(result.toString()+"\n").getBytes(StandardCharsets.UTF_8));
    }
}
