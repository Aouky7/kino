import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import sun.misc.Unsafe;

/**
 * Runs the migrated B7a {@code SearchViewModel} members against one side JAR.
 *
 * <p>The view model is allocated with {@link Unsafe} so the sealed Kotlin constructor never runs;
 * only the fields these six members read are written, each through reflection on the class loaded
 * from the side JAR. Every observation is a string, an integer or null so the reference and the
 * candidate replay compare as plain JSON.
 */
public final class SearchStateAccessorHarness {
    private static final String OWNER = "com.github.tvbox.osc.mobile.data.SearchViewModel";
    private static Unsafe unsafe;

    private SearchStateAccessorHarness() {
    }

    public static void main(String[] args) throws Exception {
        String outputPath = args[0];
        String jarPath = args[1];
        Field field = Unsafe.class.getDeclaredField("theUnsafe");
        field.setAccessible(true);
        unsafe = (Unsafe) field.get(null);
        URLClassLoader side = new URLClassLoader(new URL[]{Paths.get(jarPath).toUri().toURL()},
                SearchStateAccessorHarness.class.getClassLoader());
        List<String> rows = new ArrayList<String>();
        Class<?> modelClass = Class.forName(OWNER, true, side);

        rows.add(row("trim-zero", trimZeros(modelClass, 0.0)));
        rows.add(row("trim-integer", trimZeros(modelClass, 1.0)));
        rows.add(row("trim-round-up", trimZeros(modelClass, 1.25)));
        rows.add(row("trim-round-down", trimZeros(modelClass, 1.24)));
        rows.add(row("trim-negative", trimZeros(modelClass, -1.25)));
        rows.add(row("trim-large", trimZeros(modelClass, 1234567.0)));
        rows.add(row("trim-nan", trimZeros(modelClass, Double.NaN)));

        Object model = unsafe.allocateInstance(modelClass);
        set(modelClass, model, "searchTokenSeq",
                Class.forName("java.util.concurrent.atomic.AtomicInteger", true, side)
                        .getConstructor(int.class).newInstance(0));
        set(modelClass, model, "currentToken", "");
        StringBuilder tokens = new StringBuilder();
        for (int i = 0; i < 3; i++) {
            Object token = invoke(model, "nextToken", new Class<?>[0]);
            if (i > 0) tokens.append('|');
            tokens.append(String.valueOf(token)).append(':')
                    .append(String.valueOf(get(modelClass, model, "currentToken")));
        }
        rows.add(row("token-sequence", tokens.toString()));

        Object stateProbe = stateProbe(side);
        set(modelClass, model, "state", stateProbe);
        Object state = invoke(model, "getState", new Class<?>[0]);
        rows.add(row("state-field", state == stateProbe ? "same" : "different"));

        Object handler = Class.forName("android.os.Handler", true, side)
                .getConstructor().newInstance();
        set(modelClass, model, "mainHandler$delegate", lazy(side, handler));
        Object resolved = invoke(model, "getMainHandler", new Class<?>[0]);
        rows.add(row("handler-delegate", resolved == handler ? "same" : "different"));

        for (int category = 0; category <= 5; category++) {
            rows.add(row("trending-" + category,
                    invoke(model, "trendingCategoryLabel", new Class<?>[]{int.class}, category)));
        }
        rows.add(row("stat-zero", invoke(model, "formatStat",
                new Class<?>[]{String.class, double.class}, "play", 0.0)));
        rows.add(row("stat-negative", invoke(model, "formatStat",
                new Class<?>[]{String.class, double.class}, "play", -5.0)));
        rows.add(row("stat-plain", invoke(model, "formatStat",
                new Class<?>[]{String.class, double.class}, "play", 1234.0)));
        rows.add(row("stat-ten-thousand", invoke(model, "formatStat",
                new Class<?>[]{String.class, double.class}, "play", 12345.0)));
        rows.add(row("stat-hundred-million", invoke(model, "formatStat",
                new Class<?>[]{String.class, double.class}, "play", 1.5E8)));
        rows.add(row("stat-boundary-million", invoke(model, "formatStat",
                new Class<?>[]{String.class, double.class}, "x", 1.0E8)));
        rows.add(row("stat-boundary-ten-thousand", invoke(model, "formatStat",
                new Class<?>[]{String.class, double.class}, "x", 10000.0)));

        Files.write(Paths.get(outputPath),
                ("[" + join(rows) + "]").getBytes(StandardCharsets.UTF_8));
        side.close();
        System.out.println("cases=" + rows.size() + " failures=0");
        System.exit(0);
    }

    private static String trimZeros(Class<?> modelClass, double value) throws Exception {
        Object model = unsafe.allocateInstance(modelClass);
        return String.valueOf(invoke(model, "trimZeros", new Class<?>[]{double.class}, value));
    }

    private static Object stateProbe(ClassLoader side) throws Exception {
        Class<?> type = Class.forName("kotlinx.coroutines.flow.StateFlow", true, side);
        return Proxy.newProxyInstance(side, new Class<?>[]{type}, new InvocationHandler() {
            public Object invoke(Object proxy, Method method, Object[] args) {
                return null;
            }
        });
    }

    private static Object lazy(ClassLoader side, Object value) throws Exception {
        Class<?> type = Class.forName("kotlin.Lazy", true, side);
        return Proxy.newProxyInstance(side, new Class<?>[]{type}, new InvocationHandler() {
            public Object invoke(Object proxy, Method method, Object[] args) {
                return method.getName().equals("getValue") ? value : null;
            }
        });
    }

    private static Object invoke(Object instance, String name, Class<?>[] types, Object... args)
            throws Exception {
        Method method = instance.getClass().getMethod(name, types);
        method.setAccessible(true);
        try {
            return method.invoke(instance, args);
        } catch (java.lang.reflect.InvocationTargetException error) {
            Throwable cause = error.getCause();
            return cause.getClass().getName() + ": " + cause.getMessage();
        }
    }

    private static void set(Class<?> owner, Object instance, String name, Object value)
            throws Exception {
        Field field = owner.getDeclaredField(name);
        field.setAccessible(true);
        field.set(instance, value);
    }

    private static Object get(Class<?> owner, Object instance, String name) throws Exception {
        Field field = owner.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(instance);
    }

    private static String row(String name, Object value) {
        String cell = value == null ? "null" : quote(String.valueOf(value));
        return "{\"name\":" + quote(name) + ",\"value\":" + cell + "}";
    }

    private static String join(List<String> rows) {
        StringBuilder builder = new StringBuilder();
        for (String row : rows) {
            if (builder.length() > 0) builder.append(',');
            builder.append(row);
        }
        return builder.toString();
    }

    private static String quote(String text) {
        StringBuilder builder = new StringBuilder("\"");
        for (char cell : text.toCharArray()) {
            if (cell == '"' || cell == '\\') {
                builder.append('\\').append(cell);
            } else if (cell == '\n') {
                builder.append("\\n");
            } else if (cell < 0x20 || cell > 0x7e) {
                builder.append(String.format("\\u%04x", (int) cell));
            } else {
                builder.append(cell);
            }
        }
        return builder.append('"').toString();
    }
}