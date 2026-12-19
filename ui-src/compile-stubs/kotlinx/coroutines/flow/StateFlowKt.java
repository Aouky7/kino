// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines.flow;

/** Compile-only stub: the mutable-flow factory the view model's initial state goes through. */
public final class StateFlowKt {
    private StateFlowKt() {
    }

    public static MutableStateFlow MutableStateFlow(Object value) {
        throw new AssertionError("compile stub");
    }
}
