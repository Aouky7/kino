// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines; public class Dispatchers { public static CoroutineDispatcher getIO() { throw new AssertionError(); } }
