package kotlin.collections;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Public double for the package-private Kotlin JVM list facade; same immutable list contract. */
public class CollectionsKt__CollectionsJVMKt {
    private CollectionsKt__CollectionsJVMKt() {
    }

    public static final <T> List<T> listOf(T value) {
        List<T> list = new ArrayList<T>(1);
        list.add(value);
        return java.util.Collections.unmodifiableList(list);
    }

    public static final <T> List<T> listOf(T... values) {
        return java.util.Collections.unmodifiableList(new ArrayList<T>(Arrays.asList(values)));
    }
}
