import java.io.File;
import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.security.CodeSource;
import java.util.ArrayList;
import java.util.List;

public final class SourceVisibilityHarness {
    private static int checks;

    private SourceVisibilityHarness() {}

    private static void check(boolean value, String message) {
        checks++;
        if (!value) throw new AssertionError(message);
    }

    private static File codeSource(Class<?> type) throws Exception {
        CodeSource source = type.getProtectionDomain().getCodeSource();
        check(source != null && source.getLocation() != null, type.getName() + " has no CodeSource");
        return new File(source.getLocation().toURI()).getCanonicalFile();
    }

    private static Object bean(Constructor<?> constructor, int hide) throws Exception {
        return constructor.newInstance(Integer.valueOf(hide));
    }

    private static List<?> invoke(Method method, List<?> input) throws Exception {
        Object value = method.invoke(null, input);
        check(value instanceof List, "visibleSources returned a non-List or null");
        return (List<?>) value;
    }

    private static void matches(List<?> actual, Object[] expected, String label) {
        check(actual.size() == expected.length, label + " size differs");
        for (int i = 0; i < expected.length; i++)
            check(actual.get(i) == expected[i], label + " order/object identity differs at " + i);
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("owner.jar fixture-classes kotlin.jar");
        File ownerJar = new File(args[0]).getCanonicalFile();
        File fixtureClasses = new File(args[1]).getCanonicalFile();
        File kotlinJar = new File(args[2]).getCanonicalFile();
        URL[] urls = {ownerJar.toURI().toURL(), fixtureClasses.toURI().toURL(), kotlinJar.toURI().toURL()};
        try (URLClassLoader loader = new URLClassLoader(urls, null)) {
            Class<?> owner = loader.loadClass("com.github.tvbox.osc.mobile.data.SourceVisibilityKt");
            Class<?> sourceBean = loader.loadClass("com.github.tvbox.osc.bean.SourceBean");
            Class<?> collectionsShim = loader.loadClass("kotlin.collections.CollectionsKt__CollectionsKt");
            check(codeSource(owner).equals(ownerJar), "target owner did not load from actual converted DEX jar");
            check(codeSource(sourceBean).equals(fixtureClasses), "SourceBean did not load from the test fixture");
            check(codeSource(collectionsShim).equals(fixtureClasses), "Kotlin emptyList shim did not load from fixture");
            check(owner.getClassLoader() == loader && sourceBean.getClassLoader() == loader
                            && collectionsShim.getClassLoader() == loader,
                    "target/dependency class loader differs");
            Method visible = owner.getMethod("visibleSources", List.class);
            Constructor<?> constructor = sourceBean.getConstructor(int.class);

            matches(invoke(visible, null), new Object[0], "null input");
            matches(invoke(visible, new ArrayList<Object>()), new Object[0], "empty input");

            Object zero = bean(constructor, 0);
            Object hidden = bean(constructor, 1);
            Object other = bean(constructor, 2);
            Object hiddenAgain = bean(constructor, 1);
            Object negative = bean(constructor, -7);
            Object large = bean(constructor, 99);
            ArrayList<Object> input = new ArrayList<Object>();
            input.add(zero);
            input.add(hidden);
            input.add(other);
            input.add(hiddenAgain);
            input.add(negative);
            input.add(large);
            Object[] before = input.toArray();
            List<?> output = invoke(visible, input);
            matches(output, new Object[] {zero, other, negative, large}, "hide/order/identity");
            check(input.size() == before.length, "visibleSources mutated input size");
            for (int i = 0; i < before.length; i++)
                check(input.get(i) == before[i], "visibleSources mutated input at " + i);
            System.out.println("PASS checks=" + checks + " cases=null,empty,hide-1-0-other-order-object-identity");
        }
    }
}
