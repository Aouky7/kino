import java.io.File;
import java.lang.reflect.Constructor;
import java.lang.reflect.InvocationTargetException;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Replays the database-lifecycle owner from real DEX-derived classes under isolated
 * loaders. Every case gets a fresh loader, so the static singleton starts from zero.
 */
public final class AppDataHarness {

    private static final String[] CASES = {
            "dbpath",
            "get-before-init",
            "get-builds-once",
            "migration",
            "callback",
            "backup-missing",
            "backup-copies",
            "backup-open",
            "restore-existing",
            "restore-directory",
            "restore-missing-parent",
            "restore-open",
    };

    public static void main(String[] args) throws Exception {
        Path targetJar = Paths.get(args[0]).toAbsolutePath();
        Path fixtureJar = Paths.get(args[1]).toAbsolutePath();
        Path caseJar = "-".equals(args[2]) ? null : Paths.get(args[2]).toAbsolutePath();
        Path work = Paths.get(args[3]).toAbsolutePath();
        Path output = Paths.get(args[4]).toAbsolutePath();
        Files.createDirectories(work);
        List<Object> results = new ArrayList<Object>();
        for (String name : CASES) {
            results.add(run(targetJar, fixtureJar, caseJar, work.resolve(name), name));
        }
        StringBuilder text = new StringBuilder();
        write(results, text);
        Files.write(output, (text + "\n").getBytes(StandardCharsets.UTF_8));
    }

    private static Map<String, Object> run(Path targetJar, Path fixtureJar, Path caseJar,
                                           Path caseDir, String name) throws Exception {
        Files.createDirectories(caseDir);
        List<URL> urls = new ArrayList<URL>();
        if (caseJar != null) {
            urls.add(caseJar.toUri().toURL());
        }
        // Doubles first: the platform seams the frozen DEX cannot resolve in the JVM
        // (AndroidX Room, Context) and the copy helper whose class signature names
        // OkHttp types. The shipped classes stay first for everything else.
        urls.add(fixtureJar.toUri().toURL());
        urls.add(targetJar.toUri().toURL());
        URLClassLoader loader = new URLClassLoader(urls.toArray(new URL[0]), null);
        Map<String, Object> result = new LinkedHashMap<String, Object>();
        result.put("name", name);
        Path root = caseDir.resolve("dbroot");
        Class<?> trace = loader.loadClass("fixture.Trace");
        trace.getMethod("reset", File.class).invoke(null, root.toFile());
        try {
            body(loader, caseDir, root, name, result);
        } catch (InvocationTargetException error) {
            Throwable cause = error.getCause() == null ? error : error.getCause();
            result.put("exception", cause.getClass().getName() + ": " + cause.getMessage());
        } finally {
            result.put("events", trace.getMethod("events").invoke(null));
            loader.close();
        }
        return result;
    }

    private static void body(URLClassLoader loader, Path caseDir, Path root, String name,
                             Map<String, Object> result) throws Exception {
        Class<?> model = loader.loadClass("com.github.tvbox.osc.data.AppDataManager");
        if ("dbpath".equals(name)) {
            result.put("return", model.getMethod("dbPath").invoke(null));
            return;
        }
        if ("get-before-init".equals(name)) {
            result.put("return", model.getMethod("get").invoke(null));
            return;
        }
        if ("get-builds-once".equals(name)) {
            model.getMethod("init").invoke(null);
            Object first = model.getMethod("get").invoke(null);
            Object second = model.getMethod("get").invoke(null);
            result.put("instanceClass", first == null ? null : first.getClass().getName());
            result.put("sameInstance", first != null && first == second);
            return;
        }
        if ("migration".equals(name)) {
            Class<?> migration = loader.loadClass("com.github.tvbox.osc.data.AppDataManager$1");
            Class<?> database = loader.loadClass("androidx.sqlite.db.SupportSQLiteDatabase");
            Object fakeDb = loader.loadClass("fixture.FakeDb").getConstructor().newInstance();
            Constructor<?> constructor = migration.getDeclaredConstructor(int.class, int.class);
            constructor.setAccessible(true);
            Object instance = constructor.newInstance(1, 2);
            java.lang.reflect.Field start = migration.getField("start");
            java.lang.reflect.Field end = migration.getField("end");
            start.setAccessible(true);
            end.setAccessible(true);
            result.put("startVersion", start.get(instance));
            result.put("endVersion", end.get(instance));
            call(migration, "migrate", new Class<?>[]{database}, instance, fakeDb);
            return;
        }
        if ("callback".equals(name)) {
            Class<?> callback = loader.loadClass("com.github.tvbox.osc.data.AppDataManager$2");
            Class<?> database = loader.loadClass("androidx.sqlite.db.SupportSQLiteDatabase");
            Object fakeDb = loader.loadClass("fixture.FakeDb").getConstructor().newInstance();
            Constructor<?> constructor = callback.getDeclaredConstructor();
            constructor.setAccessible(true);
            Object instance = constructor.newInstance();
            call(callback, "onCreate", new Class<?>[]{database}, instance, fakeDb);
            call(callback, "onOpen", new Class<?>[]{database}, instance, fakeDb);
            return;
        }
        File database = new File(root.toFile(), "koreplay.v3.db");
        File target = caseDir.resolve("copy.bin").toFile();
        File source = caseDir.resolve("source.bin").toFile();
        if ("backup-missing".equals(name)) {
            Files.createDirectories(root);
            result.put("return", model.getMethod("backup", File.class).invoke(null, target));
            result.put("targetExists", target.exists());
            return;
        }
        if ("backup-copies".equals(name) || "backup-open".equals(name)) {
            Files.createDirectories(root);
            Files.write(database.toPath(), "db-bytes".getBytes(StandardCharsets.UTF_8));
            if ("backup-open".equals(name)) {
                model.getMethod("init").invoke(null);
                model.getMethod("get").invoke(null);
            }
            result.put("return", model.getMethod("backup", File.class).invoke(null, target));
            result.put("targetText", read(target));
            return;
        }
        Files.write(source.toPath(), "restore-bytes".getBytes(StandardCharsets.UTF_8));
        if ("restore-existing".equals(name) || "restore-open".equals(name)
                || "restore-directory".equals(name)) {
            Files.createDirectories(root);
        }
        if ("restore-existing".equals(name) || "restore-open".equals(name)) {
            Files.write(database.toPath(), "old-bytes".getBytes(StandardCharsets.UTF_8));
        }
        if ("restore-directory".equals(name)) {
            Files.createDirectories(database.toPath());
        }
        if ("restore-open".equals(name)) {
            model.getMethod("init").invoke(null);
            model.getMethod("get").invoke(null);
        }
        result.put("return", model.getMethod("restore", File.class).invoke(null, source));
        result.put("rootExists", Files.isDirectory(root));
        result.put("databaseIsFile", database.isFile());
        result.put("databaseText", database.isFile()
                ? new String(Files.readAllBytes(database.toPath()), StandardCharsets.UTF_8) : null);
    }

    private static Object call(Class<?> owner, String name, Class<?>[] types, Object receiver, Object... args)
            throws Exception {
        java.lang.reflect.Method method = owner.getMethod(name, types);
        method.setAccessible(true);
        return method.invoke(receiver, args);
    }

    private static String read(File file) throws java.io.IOException {
        return file.isFile() ? new String(Files.readAllBytes(file.toPath()), StandardCharsets.UTF_8) : null;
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

    private AppDataHarness() { }
}
