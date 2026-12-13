package kotlin.collections;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Test double of the Kotlin stdlib facade part the frozen class calls.
 *
 * <p>The shipped facade part is package private in kotlin-stdlib, so a class in the app package
 * cannot link to it on a plain JVM even though ART does not care. The double keeps the documented
 * semantics - {@code toMutableMap()} returns an insertion ordered copy - so the sliced bytecode runs
 * unchanged. Only the members the sliced methods reach are declared.
 */
public class MapsKt__MapsKt {

    private MapsKt__MapsKt() {
    }

    public static Map toMutableMap(Map source) {
        return new LinkedHashMap(source);
    }
}
