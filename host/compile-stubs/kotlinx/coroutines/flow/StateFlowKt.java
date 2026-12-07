// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines.flow; public class StateFlowKt { public static <T> MutableStateFlow<T> MutableStateFlow(T value) { throw new AssertionError(); } }
