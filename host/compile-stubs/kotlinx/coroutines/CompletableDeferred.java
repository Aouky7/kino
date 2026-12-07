// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines;
public interface CompletableDeferred extends Deferred {
    boolean complete(Object value);
}
