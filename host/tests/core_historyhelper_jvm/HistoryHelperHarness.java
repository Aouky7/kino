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
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;

/**
 * Replays the HistoryHelper owner from real DEX-derived classes under isolated loaders.
 * Every case gets a fresh loader and recording Hawk double.
 */
public final class HistoryHelperHarness {

    private static final String[] CASES = {
            "static-init",
            "build-api-line",
            "parse-api-line",
            "merge-api-lines",
            "search-history-default",
            "search-history-move-front",
            "search-history-cap",
            "search-history-null",
            "clear-search-history",
            "api-history",
            "api-history-existing-no-move",
            "api-history-cap",
            "live-api-history",
            "live-api-history-cap",
            "clear-api-line-list",
            "hawk-wrong-type",
    };

    public static void main(String[] args) throws Exception {
        Path targetJar = Paths.get(args[0]).toAbsolutePath();
        Path fixtureJar = Paths.get(args[1]).toAbsolutePath();
        Path work = Paths.get(args[3]).toAbsolutePath();
        Path output = Paths.get(args[4]).toAbsolutePath();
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
        Class<?> hawk = loader.loadClass("com.orhanobut.hawk.Hawk");
        hawk.getMethod("reset").invoke(null);
        try {
            body(loader, hawk, name, result);
        } catch (InvocationTargetException error) {
            Throwable cause = error.getCause() == null ? error : error.getCause();
            result.put("exceptionClass", cause.getClass().getName());
        } catch (Throwable error) {
            result.put("exceptionClass", error.getClass().getName());
        } finally {
            result.put("events", hawk.getMethod("events").invoke(null));
            loader.close();
        }
        return result;
    }

    private static void body(URLClassLoader loader, Class<?> hawk, String name,
                             Map<String, Object> result) throws Exception {
        Class<?> helper = loader.loadClass("com.github.tvbox.osc.util.HistoryHelper");
        if ("static-init".equals(name)) {
            result.put("array", Arrays.asList((Object[]) helper.getField("hisNumArray").get(null)));
            return;
        }
        if ("build-api-line".equals(name)) {
            List<Object> lines = new ArrayList<Object>();
            lines.add(call(helper, "buildApiLine", new Class<?>[]{String.class, String.class}, null, null));
            lines.add(call(helper, "buildApiLine", new Class<?>[]{String.class, String.class}, null, "  http://b  "));
            lines.add(call(helper, "buildApiLine", new Class<?>[]{String.class, String.class}, "  name ", null));
            lines.add(call(helper, "buildApiLine", new Class<?>[]{String.class, String.class}, "  ", "  url  "));
            lines.add(call(helper, "buildApiLine", new Class<?>[]{String.class, String.class}, "a\tb", "u"));
            lines.add(call(helper, "buildApiLine", new Class<?>[]{String.class, String.class}, "", ""));
            result.put("lines", lines);
            return;
        }
        if ("parse-api-line".equals(name)) {
            String[] inputs = {null, "", "  name  ", "name\turl", "  name \t  url  ",
                    "a\tb\tc", "\turl", "name\t", "\t"};
            List<Object> names = new ArrayList<Object>();
            List<Object> urls = new ArrayList<Object>();
            Class<?>[] types = new Class<?>[]{String.class};
            for (String input : inputs) {
                names.add(call(helper, "getApiLineName", types, input));
                urls.add(call(helper, "getApiLineUrl", types, input));
            }
            result.put("names", names);
            result.put("urls", urls);
            return;
        }
        if ("merge-api-lines".equals(name)) {
            List<String> first = Arrays.asList(" A \thttp://a ", "B\thttp://b", "C\thttp://a", "D\t");
            List<String> second = Arrays.asList("E\thttp://c", "F\thttp://b",
                    "G\t  http://d  ", "H\t ");
            result.put("merged", call(helper, "mergeApiLines",
                    new Class<?>[]{List.class, List.class}, first, second));
            return;
        }
        Class<?>[] stringTypes = new Class<?>[]{String.class};
        if ("search-history-default".equals(name)) {
            call(helper, "setSearchHistory", stringTypes, "alpha");
            snap(hawk, "search_history", result);
            return;
        }
        if ("search-history-move-front".equals(name)) {
            List<String> seed = new ArrayList<String>(Arrays.asList("old1", "alpha", "old2"));
            seed(hawk, "search_history", seed);
            call(helper, "setSearchHistory", stringTypes, "alpha");
            snap(hawk, "search_history", result);
            return;
        }
        if ("search-history-cap".equals(name)) {
            List<String> seed = numbered(30);
            seed(hawk, "search_history", seed);
            call(helper, "setSearchHistory", stringTypes, "new");
            snap(hawk, "search_history", result);
            return;
        }
        if ("search-history-null".equals(name)) {
            call(helper, "setSearchHistory", stringTypes, (Object) null);
            snap(hawk, "search_history", result);
            return;
        }
        if ("clear-search-history".equals(name)) {
            seed(hawk, "search_history", new ArrayList<String>(Arrays.asList("old")));
            call(helper, "clearSearchHistory", new Class<?>[0]);
            snap(hawk, "search_history", result);
            return;
        }
        if ("api-history".equals(name)) {
            call(helper, "setApiHistory", stringTypes, "a");
            snap(hawk, "api_history", result, "storedAfterA");
            call(helper, "setApiHistory", stringTypes, "b");
            snap(hawk, "api_history", result);
            return;
        }
        if ("api-history-existing-no-move".equals(name)) {
            seed(hawk, "api_history", new ArrayList<String>(Arrays.asList("a", "b")));
            call(helper, "setApiHistory", stringTypes, "b");
            snap(hawk, "api_history", result);
            return;
        }
        if ("api-history-cap".equals(name)) {
            seed(hawk, "api_history", numbered(30));
            call(helper, "setApiHistory", stringTypes, "new");
            snap(hawk, "api_history", result);
            return;
        }
        if ("live-api-history".equals(name)) {
            call(helper, "setLiveApiHistory", stringTypes, "a");
            call(helper, "setLiveApiHistory", stringTypes, "b");
            call(helper, "setLiveApiHistory", stringTypes, "a");
            snap(hawk, "live_api_history", result);
            return;
        }
        if ("live-api-history-cap".equals(name)) {
            seed(hawk, "live_api_history", numbered(30));
            call(helper, "setLiveApiHistory", stringTypes, "new");
            snap(hawk, "live_api_history", result);
            return;
        }
        if ("clear-api-line-list".equals(name)) {
            seed(hawk, "api_line_list", new ArrayList<String>(Arrays.asList("old")));
            call(helper, "clearApiLineList", new Class<?>[0]);
            snap(hawk, "api_line_list", result);
            Object source = hawk.getMethod("stored", String.class).invoke(null, "api_line_source");
            result.put("apiLineSource", source);
            return;
        }
        if ("hawk-wrong-type".equals(name)) {
            LinkedHashSet<String> wrong = new LinkedHashSet<String>(Arrays.asList("x"));
            seed(hawk, "search_history", wrong);
            call(helper, "setSearchHistory", stringTypes, "y");
            return;
        }
        throw new IllegalArgumentException("Unknown HistoryHelper case: " + name);
    }

    private static List<String> numbered(int count) {
        List<String> values = new ArrayList<String>();
        for (int index = 0; index < count; index++) {
            values.add("v" + index);
        }
        return values;
    }

    private static void seed(Class<?> hawk, String key, Object value) throws Exception {
        hawk.getMethod("seed", String.class, Object.class).invoke(null, key, value);
    }

    private static void snap(Class<?> hawk, String key, Map<String, Object> result) throws Exception {
        snap(hawk, key, result, "stored");
    }

    private static void snap(Class<?> hawk, String key, Map<String, Object> result, String field)
            throws Exception {
        Object value = hawk.getMethod("stored", String.class).invoke(null, key);
        result.put(field, value instanceof List ? new ArrayList<Object>((List<?>) value) : value);
        result.put(field + "Class", value == null ? null : value.getClass().getName());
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

    private HistoryHelperHarness() { }
}
