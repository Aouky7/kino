import java.io.*;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import javax.json.*;
import org.json.JSONObject;

/** Executes only converted DEX classes; there is no compatibility implementation here. */
public final class CompatibilityHarness {
    static final Class<?> TYPE;
    static final Object INSTANCE;
    static final Field CACHE;
    static {
        try {
            TYPE = Class.forName("com.github.tvbox.osc.mobile.plugins.manager.PluginCompatibility");
            INSTANCE = TYPE.getField("INSTANCE").get(null);
            CACHE = TYPE.getDeclaredField("decoded");
            CACHE.setAccessible(true);
        } catch (ReflectiveOperationException error) { throw new ExceptionInInitializerError(error); }
    }
    static Object invoke(String name, Class<?>[] types, Object... args) throws Throwable {
        try { return TYPE.getMethod(name, types).invoke(INSTANCE, args); }
        catch (InvocationTargetException error) { throw error.getCause(); }
    }
    static Set<?> symbols(String text) throws Throwable {
        return (Set<?>) invoke("symbols", new Class<?>[]{String.class}, text);
    }
    static String packed(String text) throws IOException {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (GZIPOutputStream gzip = new GZIPOutputStream(buffer)) { gzip.write(text.getBytes(StandardCharsets.UTF_8)); }
        return Base64.getEncoder().encodeToString(buffer.toByteArray());
    }
    static Object argument(JsonValue value) throws Exception {
        if (value == JsonValue.NULL) return null;
        if (value instanceof JsonObject) return new JSONObject(value.toString());
        return ((JsonString) value).getString();
    }
    static Object execute(JsonObject fixture) throws Throwable {
        String operation = fixture.getString("method");
        if (operation.equals("cache")) return cache();
        if (operation.equals("bridges")) return bridges();
        if (operation.equals("limit")) return limit(fixture.getString("kind"));
        JsonArray arguments = fixture.getJsonArray("args");
        Object[] args = new Object[arguments.size()];
        Class<?>[] types = new Class<?>[args.length];
        for (int index = 0; index < args.length; index++) {
            args[index] = argument(arguments.get(index));
            types[index] = (operation.equals("check") || operation.equals("checkPair") ||
                    (operation.equals("checkGuard$app_mobile") && index < 2)) ? JSONObject.class : String.class;
        }
        Object value = invoke(operation, types, args);
        if (value instanceof Set) return new ArrayList<>(new TreeSet<>((Set<String>) value));
        return value;
    }
    static Map<String, Object> cache() throws Throwable {
        Map<String, Object> result = new LinkedHashMap<>();
        Map<?, ?> map = (Map<?, ?>) CACHE.get(null);
        String first = packed("cache-0");
        Set<?> original = symbols(first);
        result.put("hitIdentity", original == symbols(first));
        ((Set) original).add("mutated");
        result.put("hitMutationVisible", symbols(first).contains("mutated"));
        List<String> keys = new ArrayList<>();
        keys.add(first);
        Set<?> second = null;
        for (int index = 1; index < 32; index++) {
            keys.add(packed("cache-" + index));
            Set<?> inserted = symbols(keys.get(index));
            if (index == 1) second = inserted;
        }
        ((Set) second).add("mutated");
        result.put("sizeAt32", map.size());
        symbols(first);
        symbols(packed("cache-32"));
        result.put("sizeAfter33", map.size());
        result.put("accessPromotes", map.containsKey(first));
        result.put("oldestEvicted", !map.containsKey(keys.get(1)));
        result.put("evictionRecreates", symbols(keys.get(1)) != second && !symbols(keys.get(1)).contains("mutated"));
        Set<?> uncached = (Set<?>) invoke("decode", new Class<?>[]{String.class}, first);
        result.put("decodeBypassesCache", uncached != symbols(first) && !uncached.contains("mutated"));
        int before = map.size();
        try { symbols("invalid!"); } catch (IllegalArgumentException expected) { /* failed decode must not enter cache */ }
        result.put("failureNotCached", map.size() == before && !map.containsKey("invalid!"));
        return result;
    }
    static Map<String, Object> bridges() throws Exception {
        Class<?> helper = Class.forName(TYPE.getName() + "$decoded$1");
        Map map = (Map) helper.getConstructor().newInstance();
        Set<String> one = new HashSet<>(Arrays.asList("one"));
        Set<String> fallback = new HashSet<>(Arrays.asList("fallback"));
        map.put("one", one);
        map.put(null, one);
        map.put(Integer.valueOf(7), one);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("nonStringKeyHidden", !map.containsKey(null) && !map.containsKey(7) && map.get(null) == null && map.get(7) == null);
        result.put("wrongValueHidden", !map.containsValue("one") && !map.containsValue(null) && map.containsValue(one));
        result.put("typedGet", helper.getMethod("get", String.class).invoke(map, "one") == one);
        result.put("getOrDefault", map.getOrDefault(7, "plain") .equals("plain") && map.getOrDefault("missing", fallback) == fallback && map.getOrDefault("one", fallback) == one);
        result.put("typedDefault", helper.getMethod("getOrDefault", String.class, Set.class).invoke(map, "missing", fallback) == fallback);
        result.put("views", map.size() == 3 && map.keySet().size() == 3 && map.values().size() == 3 && map.entrySet().size() == 3 && ((Integer) helper.getMethod("getSize").invoke(map)) == 3);
        result.put("typedViews", ((Set) helper.getMethod("getKeys").invoke(map)).size() == 3 && ((Collection) helper.getMethod("getValues").invoke(map)).size() == 3 && ((Set) helper.getMethod("getEntries").invoke(map)).size() == 3);
        result.put("wrongRemoveHidden", map.remove(7) == null && !map.remove(7, one) && !map.remove("one", "one"));
        result.put("typedRemove", helper.getMethod("remove", String.class, Set.class).invoke(map, "one", one).equals(true));
        map.put("one", one);
        result.put("remove", map.remove("one") == one);
        map.put("one", one);
        result.put("typedRemoveOne", helper.getMethod("remove", String.class).invoke(map, "one") == one);
        return result;
    }
    static Object limit(String kind) throws Throwable {
        if (kind.equals("encoded-over")) {
            char[] chars = new char[0x800001]; Arrays.fill(chars, 'A');
            return invoke("decode", new Class<?>[]{String.class}, new String(chars));
        }
        if (kind.equals("encoded-at")) {
            char[] chars = new char[0x800000]; Arrays.fill(chars, 'A');
            return invoke("decode", new Class<?>[]{String.class}, new String(chars));
        }
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (GZIPOutputStream gzip = new GZIPOutputStream(buffer)) {
            if (kind.startsWith("characters-")) {
                byte[] line = new byte[1024]; Arrays.fill(line, (byte) 'x'); line[1023] = '\n';
                for (int index = 0; index < 65536; index++) gzip.write(line);
                if (kind.equals("characters-over")) gzip.write('\n');
            } else {
                for (int index = 0; index < 1000000; index++) gzip.write((index + "\n").getBytes(StandardCharsets.UTF_8));
                if (kind.equals("entries-over-empty")) gzip.write('\n');
                if (kind.equals("entries-over-duplicate")) gzip.write("0\n".getBytes(StandardCharsets.UTF_8));
            }
        }
        Set<?> result = (Set<?>) invoke("decode", new Class<?>[]{String.class}, Base64.getEncoder().encodeToString(buffer.toByteArray()));
        return result.size();
    }
    static JsonValue json(Object value) {
        if (value == null) return JsonValue.NULL;
        if (value instanceof Boolean) return (Boolean) value ? JsonValue.TRUE : JsonValue.FALSE;
        if (value instanceof Number) return Json.createObjectBuilder().add("v", ((Number) value).longValue()).build().get("v");
        if (value instanceof Map) {
            JsonObjectBuilder object = Json.createObjectBuilder();
            for (Map.Entry<?, ?> entry : ((Map<?, ?>) value).entrySet()) object.add(String.valueOf(entry.getKey()), json(entry.getValue()));
            return object.build();
        }
        if (value instanceof Iterable) {
            JsonArrayBuilder array = Json.createArrayBuilder();
            for (Object item : (Iterable<?>) value) array.add(json(item));
            return array.build();
        }
        return Json.createObjectBuilder().add("v", String.valueOf(value)).build().get("v");
    }
    public static void main(String[] args) throws Throwable {
        JsonArray fixtures;
        try (InputStream input = Files.newInputStream(Paths.get(args[0])); JsonReader reader = Json.createReader(input)) { fixtures = reader.readArray(); }
        JsonArrayBuilder results = Json.createArrayBuilder();
        for (JsonValue item : fixtures) {
            JsonObject fixture = (JsonObject) item;
            ((Map<?, ?>) CACHE.get(null)).clear();
            JsonObjectBuilder result = Json.createObjectBuilder().add("name", fixture.getString("name"));
            try { result.add("accepted", true).add("result", json(execute(fixture))); }
            catch (Exception error) {
                result.add("accepted", false).add("exception", error.getClass().getName());
                // Helpful NPE text describes JVM instructions, not the DEX API contract.
                result.add("message", error instanceof NullPointerException ? JsonValue.NULL : json(error.getMessage()));
            }
            results.add(result);
        }
        try (OutputStream output = Files.newOutputStream(Paths.get(args[1])); JsonWriter writer = Json.createWriter(output)) { writer.writeArray(results.build()); }
        System.out.println("COMPATIBILITY_JVM_CASES=" + fixtures.size());
    }
}
