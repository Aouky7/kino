// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines;
public interface Deferred extends Job {
    Object await(kotlin.coroutines.Continuation continuation);
}
