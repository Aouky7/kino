package kotlin.collections;

import java.util.Collections;
import java.util.Map;

/** Public double for the package-private Kotlin map facade; same empty map contract. */
public class MapsKt__MapsKt {
    private MapsKt__MapsKt() {
    }

    public static final <K, V> Map<K, V> mapOf(kotlin.Pair<K, V>[] pairs) {
        Map<K, V> map = new java.util.LinkedHashMap<K, V>();
        for (kotlin.Pair<K, V> pair : pairs) {
            map.put(pair.getFirst(), pair.getSecond());
        }
        return java.util.Collections.unmodifiableMap(map);
    }

    public static final <K, V> java.util.LinkedHashMap<K, V> linkedMapOf(kotlin.Pair<K, V>[] pairs) {
        java.util.LinkedHashMap<K, V> map = new java.util.LinkedHashMap<K, V>();
        for (kotlin.Pair<K, V> pair : pairs) {
            map.put(pair.getFirst(), pair.getSecond());
        }
        return map;
    }

    public static final <K, V> Map<K, V> emptyMap() {
        return Collections.emptyMap();
    }

    /** Kotlin's mutable copy: a linked map seeded from the source, keeping its order. */
    public static final <K, V> Map<K, V> toMutableMap(Map<? extends K, ? extends V> source) {
        return new java.util.LinkedHashMap<K, V>(source);
    }
}
