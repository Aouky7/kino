// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines.flow;

/** Compile-only stub: the read-only view the constructor publishes beside the mutable cell. */
public final class FlowKt {
    private FlowKt() {
    }

    public static StateFlow asStateFlow(MutableStateFlow flow) {
        throw new AssertionError("compile stub");
    }
}
