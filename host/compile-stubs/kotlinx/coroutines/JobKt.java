// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines; public class JobKt { public static void ensureActive(kotlin.coroutines.CoroutineContext context) { throw new AssertionError(); } }
