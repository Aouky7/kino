package kotlin.collections;

import java.util.LinkedHashMap;
import java.util.Map;

/** Public double for the package-private Kotlin single-pair map facade. */
public class MapsKt__MapsJVMKt {
    private MapsKt__MapsJVMKt() {
    }

    public static final <K, V> Map<K, V> mapOf(kotlin.Pair<K, V> pair) {
        Map<K, V> map = new LinkedHashMap<K, V>();
        map.put(pair.getFirst(), pair.getSecond());
        return map;
    }

    /** The stdlib's own capacity heuristic, kept so the linked map allocates alike. */
    public static final int mapCapacity(int size) {
        if (size < 3) {
            return size + 1;
        }
        if (size < 1073741824) {
            return (int) (size / 0.75f + 1.0f);
        }
        return Integer.MAX_VALUE;
    }
}
