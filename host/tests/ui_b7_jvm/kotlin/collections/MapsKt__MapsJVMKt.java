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
}
