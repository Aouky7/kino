// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines.flow; public class FlowKt { public static <T> StateFlow<T> asStateFlow(MutableStateFlow<T> state) { throw new AssertionError(); } }
