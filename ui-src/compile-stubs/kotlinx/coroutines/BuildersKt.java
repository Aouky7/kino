package kotlinx.coroutines;

import kotlin.coroutines.CoroutineContext;

import kotlin.jvm.functions.Function2;

public final class BuildersKt {
    private BuildersKt() {
    }

    public static final Job launch$default(CoroutineScope scope, CoroutineContext context,
            CoroutineStart start, Function2<?, ?, ?> block, int flags, Object marker) {
        return null;
    }

    public static final Object withContext(CoroutineContext context, Function2 block,
            kotlin.coroutines.Continuation continuation) {
        throw new AssertionError("compile stub");
    }
}
