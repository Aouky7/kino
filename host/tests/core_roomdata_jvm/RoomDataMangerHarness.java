import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Replays RoomDataManger from real DEX-derived classes under isolated loaders.
 * Every case gets a fresh loader plus recording Room/Gson/Hawk/Store doubles.
 */
public final class RoomDataMangerHarness {

    private static final String OWNER = "com.github.tvbox.osc.cache.RoomDataManger";
    private static final String INFOS = "com.github.tvbox.osc.bean.VodInfo";
    private static final String STORE_HISTORY = "com.github.tvbox.osc.cache.VodHistoryStore";
    private static final String STORE_COLLECT = "com.github.tvbox.osc.cache.VodCollectStore";
    private static final String APPDATA = "com.github.tvbox.osc.data.AppDataManager";
    private static final String DBASE = "com.github.tvbox.osc.data.AppDataBase";
    private static final String TRACE = "fixture.Trace";
    private static final String HAWK = "com.orhanobut.hawk.Hawk";

    private static final String[] CASES = {
            "static-init",
            "gson-build",
            "gson-alt-strategy",
            "current-api-default",
            "current-api-trim",
            "current-api-null",
            "current-api-wrong-type",
            "vod-record-name",
            "collect-delegation",
            "history-delegation",
            "set-collect-true",
            "set-collect-false",
            "set-collect-failure",
            "insert-record",
            "insert-record-failure",
            "null-database-set",
            "null-database-record",
    };

    public static void main(String[] args) throws Exception {
        Path targetJar = Paths.get(args[0]).toAbsolutePath();
        Path fixtureJar = Paths.get(args[1]).toAbsolutePath();
        Path work = Paths.get(args[2]).toAbsolutePath();
        Path output = Paths.get(args[3]).toAbsolutePath();
        Files.createDirectories(work);
        List<Object> results = new ArrayList<Object>();
        for (String name : CASES) {
            results.add(run(targetJar, fixtureJar, work.resolve(name), name));
        }
        StringBuilder text = new StringBuilder();
        write(results, text);
        Files.write(output, (text + "\n").getBytes(StandardCharsets.UTF_8));
    }

    private static Map<String, Object> run(Path targetJar, Path fixtureJar, Path caseDir, String name)
            throws Exception {
        Files.createDirectories(caseDir);
        List<URL> urls = new ArrayList<URL>();
        urls.add(fixtureJar.toUri().toURL());
        urls.add(targetJar.toUri().toURL());
        URLClassLoader loader = new URLClassLoader(urls.toArray(new URL[0]), null);
        Map<String, Object> result = new LinkedHashMap<String, Object>();
        result.put("name", name);
        try {
            Class<?> trace = loader.loadClass(TRACE);
            trace.getMethod("reset").invoke(null);
            Class<?> appdata = loader.loadClass(APPDATA);
            Class<?> dbase = loader.loadClass(DBASE);
            Object database = name.startsWith("null-database-") ? null : dbase.getConstructor().newInstance();
            appdata.getField("database").set(null, database);
            body(loader, name, result);
        } catch (InvocationTargetException error) {
            Throwable cause = error.getCause() == null ? error : error.getCause();
            result.put("exceptionClass", cause.getClass().getName());
        } catch (Throwable error) {
            result.put("exceptionClass", error.getClass().getName());
        } finally {
            try {
                Class<?> trace = loader.loadClass(TRACE);
                result.put("events", trace.getMethod("events").invoke(null));
            } catch (Throwable ignored) {
                result.put("events", new ArrayList<Object>());
            }
            loader.close();
        }
        return result;
    }

    private static void body(URLClassLoader loader, String name, Map<String, Object> result)
            throws Exception {
        Class<?> rdm = Class.forName(OWNER, true, loader);
        Class<?> infos = loader.loadClass(INFOS);
        if ("static-init".equals(name)) {
            Object strategy = rdm.getField("vodInfoStrategy").get(null);
            Class<?> attrClass = loader.loadClass("com.google.gson.FieldAttributes");
            java.lang.reflect.Constructor<?> ctor = attrClass.getConstructor(Class.class, String.class);
            String[] names = {"seriesFlags", "seriesMap", "name", "id", "seriesFlags", "seriesMap"};
            Class<?>[] owners = {infos, infos, infos, infos, String.class, String.class};
            List<Object> skips = new ArrayList<Object>();
            Method shouldSkipField = strategy.getClass().getMethod("shouldSkipField", attrClass);
            for (int index = 0; index < names.length; index++) {
                Object field = ctor.newInstance(owners[index], names[index]);
                skips.add(shouldSkipField.invoke(strategy, field));
            }
            Method shouldSkipClass = strategy.getClass().getMethod("shouldSkipClass", Class.class);
            result.put("strategyClass", strategy.getClass().getName());
            result.put("fieldSkips", skips);
            result.put("classSkips", Arrays.asList(
                    shouldSkipClass.invoke(strategy, infos), shouldSkipClass.invoke(strategy, String.class)));
            return;
        }
        if ("gson-build".equals(name) || "gson-alt-strategy".equals(name)) {
            if ("gson-alt-strategy".equals(name)) {
                Class<?> alt = loader.loadClass("fixture.AltStrategy");
                Object altObject = alt.getConstructor().newInstance();
                rdm.getField("vodInfoStrategy").set(null, altObject);
            }
            Object gson = call(rdm, "getVodInfoGson", new Class<?>[0]);
            Field strategyField = gson.getClass().getField("strategy");
            Object used = strategyField.get(gson);
            Object configured = rdm.getField("vodInfoStrategy").get(null);
            result.put("gsonClass", gson.getClass().getName());
            result.put("gsonStrategyClass", used == null ? null : used.getClass().getName());
            result.put("sameStrategy", used == configured);
            return;
        }
        if (name.startsWith("current-api-")) {
            Class<?> hawk = loader.loadClass(HAWK);
            if ("current-api-trim".equals(name)) {
                hawk.getMethod("seed", String.class, Object.class).invoke(null, "api_url", "  http://x.example/api  ");
            } else if ("current-api-null".equals(name)) {
                hawk.getMethod("seed", String.class, Object.class).invoke(null, "api_url", null);
            } else if ("current-api-wrong-type".equals(name)) {
                hawk.getMethod("seed", String.class, Object.class).invoke(null, "api_url", Integer.valueOf(7));
            }
            result.put("value", call(rdm, "currentHistoryApi", new Class<?>[0]));
            return;
        }
        if ("vod-record-name".equals(name)) {
            List<Object> names = new ArrayList<Object>();
            Object[] inputs = {
                    null,
                    info(infos, null, null, null),
                    info(infos, null, "", null),
                    info(infos, null, "  Name  ", null),
                    info(infos, null, " \t ", null),
                    info(infos, null, " 剧集🧩 ", null),
            };
            Class<?>[] types = {infos};
            for (Object input : inputs) {
                names.add(call(rdm, "getVodRecordName", types, input));
            }
            result.put("names", names);
            return;
        }
        if ("collect-delegation".equals(name)) {
            Object first = info(infos, "v1", "N", "P");
            Object second = info(infos, "v2", "N2", "P2");
            call(rdm, "insertVodCollect", new Class<?>[]{String.class, infos}, "src", first);
            call(rdm, "deleteVodCollect", new Class<?>[]{int.class}, 7);
            call(rdm, "deleteVodCollect", new Class<?>[]{String.class, infos}, "src2", second);
            call(rdm, "deleteVodCollectAll", new Class<?>[0]);
            call(rdm, "insertVodCollect", new Class<?>[]{String.class, infos}, "nullsrc", null);
            return;
        }
        if ("history-delegation".equals(name)) {
            classOf(loader, STORE_HISTORY);
            Object info = info(infos, "v3", "N3", "P3");
            Class<?> store = loader.loadClass(STORE_HISTORY);
            store.getField("nextInfo").set(null, info);
            Object first = call(rdm, "getVodInfo", new Class<?>[]{String.class, String.class, String.class},
                    "api", "src", "vod");
            result.put("first", infoMap(infos, first));
            store.getField("nextInfo").set(null, null);
            Object second = call(rdm, "getVodInfo", new Class<?>[]{String.class, String.class, String.class},
                    "api2", "src2", "vod2");
            result.put("second", infoMap(infos, second));
            Class<?> daoClass = loader.loadClass("com.github.tvbox.osc.cache.VodRecordDao");
            Object dao = store.getMethod("dao").invoke(null);
            call(rdm, "saveHistory", new Class<?>[]{daoClass, String.class, String.class, infos},
                    dao, "api", "src", info);
            call(rdm, "removeSameNameVodRecords", new Class<?>[]{daoClass, String.class, String.class, infos},
                    dao, "api3", "src3", info);
            return;
        }
        if ("set-collect-true".equals(name) || "set-collect-false".equals(name)
                || "set-collect-failure".equals(name)) {
            Object info = info(infos, "v4", "N4", "P4");
            if ("set-collect-failure".equals(name)) {
                loader.loadClass(STORE_COLLECT).getField("failInsert").set(null, Boolean.TRUE);
            }
            call(rdm, "setVodCollect", new Class<?>[]{String.class, infos, boolean.class},
                    "src", info, !"set-collect-false".equals(name));
            return;
        }
        if ("insert-record".equals(name) || "insert-record-failure".equals(name)) {
            Object info = info(infos, "v5", "N5", "P5");
            if ("insert-record-failure".equals(name)) {
                loader.loadClass(STORE_HISTORY).getField("failSave").set(null, Boolean.TRUE);
            }
            call(rdm, "insertVodRecord", new Class<?>[]{String.class, String.class, infos},
                    "api", "src", info);
            return;
        }
        if ("null-database-set".equals(name)) {
            call(rdm, "setVodCollect", new Class<?>[]{String.class, infos, boolean.class},
                    "src", info(infos, "v6", "N6", "P6"), true);
            return;
        }
        if ("null-database-record".equals(name)) {
            call(rdm, "insertVodRecord", new Class<?>[]{String.class, String.class, infos},
                    "api", "src", info(infos, "v7", "N7", "P7"));
            return;
        }
        throw new IllegalArgumentException("Unknown RoomDataManger case: " + name);
    }

    private static Class<?> classOf(URLClassLoader loader, String name) throws Exception {
        return loader.loadClass(name);
    }

    private static Object info(Class<?> infoClass, String id, String name, String pic) throws Exception {
        Object info = infoClass.getConstructor().newInstance();
        infoClass.getField("id").set(info, id);
        infoClass.getField("name").set(info, name);
        infoClass.getField("pic").set(info, pic);
        return info;
    }

    private static Map<String, Object> infoMap(Class<?> infoClass, Object value) throws Exception {
        if (value == null) {
            return null;
        }
        Map<String, Object> row = new LinkedHashMap<String, Object>();
        row.put("id", infoClass.getField("id").get(value));
        row.put("name", infoClass.getField("name").get(value));
        row.put("pic", infoClass.getField("pic").get(value));
        return row;
    }

    private static Object call(Class<?> owner, String name, Class<?>[] types, Object... args)
            throws Exception {
        Method method = owner.getMethod(name, types);
        return method.invoke(null, args);
    }

    private static void write(Object value, StringBuilder out) {
        if (value == null) {
            out.append("null");
        } else if (value instanceof Map) {
            out.append('{');
            boolean first = true;
            for (Object entry : ((Map<?, ?>) value).entrySet()) {
                Map.Entry<?, ?> row = (Map.Entry<?, ?>) entry;
                if (!first) {
                    out.append(',');
                }
                first = false;
                write(String.valueOf(row.getKey()), out);
                out.append(':');
                write(row.getValue(), out);
            }
            out.append('}');
        } else if (value instanceof Iterable) {
            out.append('[');
            boolean first = true;
            for (Object item : (Iterable<?>) value) {
                if (!first) {
                    out.append(',');
                }
                first = false;
                write(item, out);
            }
            out.append(']');
        } else if (value instanceof Boolean || value instanceof Number) {
            out.append(value.toString());
        } else {
            quote(String.valueOf(value), out);
        }
    }

    private static void quote(String text, StringBuilder out) {
        out.append('"');
        for (int index = 0; index < text.length(); index++) {
            char letter = text.charAt(index);
            if (letter == '"' || letter == '\\') {
                out.append('\\').append(letter);
            } else if (letter == '\n') {
                out.append("\\n");
            } else if (letter < 0x20) {
                out.append(String.format("\\u%04x", (int) letter));
            } else {
                out.append(letter);
            }
        }
        out.append('"');
    }

    private RoomDataMangerHarness() { }
}
