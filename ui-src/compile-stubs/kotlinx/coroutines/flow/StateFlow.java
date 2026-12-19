// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines.flow;

public interface StateFlow<T> {
    T getValue();
}
