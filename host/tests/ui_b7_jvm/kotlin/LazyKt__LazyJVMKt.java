package kotlin;

import core.ui.fixture.LazyDouble;
import kotlin.jvm.functions.Function0;

/** Public double for the package-private lazy factory; resolves on first read. */
public class LazyKt__LazyJVMKt {
    private LazyKt__LazyJVMKt() {
    }

    public static Lazy lazy(Function0 initializer) {
        return new LazyDouble(initializer);
    }
}
