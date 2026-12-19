package kotlin.collections;

import java.util.Collections;
import java.util.Map;

/** Public double for the package-private Kotlin map facade; same empty map contract. */
public class MapsKt__MapsKt {
    private MapsKt__MapsKt() {
    }

    public static final <K, V> Map<K, V> emptyMap() {
        return Collections.emptyMap();
    }
}
