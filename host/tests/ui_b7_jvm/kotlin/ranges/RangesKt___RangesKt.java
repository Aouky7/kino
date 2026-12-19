package kotlin.ranges;

/** Public double for the package-private Kotlin range facade the parsers loop with. */
public class RangesKt___RangesKt {
    private RangesKt___RangesKt() {
    }

    public static final IntRange until(int start, int endInclusive) {
        return new IntRange(start, endInclusive - 1);
    }

    public static final int coerceAtLeast(int value, int minimum) {
        return Math.max(value, minimum);
    }
}
