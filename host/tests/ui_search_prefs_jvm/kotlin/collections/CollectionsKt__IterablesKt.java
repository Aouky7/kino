package kotlin.collections;

/** Test double of {@code collectionSizeOrDefault}: a capacity hint only, so the default is used. */
public final class CollectionsKt__IterablesKt {

    private CollectionsKt__IterablesKt() {
    }

    public static int collectionSizeOrDefault(Iterable<?> source, int fallback) {
        return fallback;
    }
}
