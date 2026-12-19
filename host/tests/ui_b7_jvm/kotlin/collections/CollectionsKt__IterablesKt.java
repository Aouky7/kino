package kotlin.collections;

/** Public double for the package-private Kotlin iterable facade's sized-copy helper. */
public class CollectionsKt__IterablesKt {
    private CollectionsKt__IterablesKt() {
    }

    public static final int collectionSizeOrDefault(Iterable<?> source, int fallback) {
        if (source instanceof java.util.Collection) {
            return ((java.util.Collection<?>) source).size();
        }
        int count = 0;
        for (Object ignored : source) {
            count++;
        }
        return count > 0 ? count : fallback;
    }
}
