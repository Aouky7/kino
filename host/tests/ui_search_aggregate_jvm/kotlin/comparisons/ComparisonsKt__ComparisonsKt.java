package kotlin.comparisons;

/**
 * Test double of the Kotlin stdlib facade part the sorting comparator calls.
 *
 * <p>{@code compareValues} is natural ordering with Kotlin's null placement (null first). The order
 * values the frozen comparator feeds it are non-null Integers, so the double only has to reproduce
 * {@code compareTo} exactly.
 */
public class ComparisonsKt__ComparisonsKt {

    private ComparisonsKt__ComparisonsKt() {
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    public static int compareValues(Comparable left, Comparable right) {
        if (left == right) {
            return 0;
        }
        if (left == null) {
            return -1;
        }
        if (right == null) {
            return 1;
        }
        return left.compareTo(right);
    }
}
