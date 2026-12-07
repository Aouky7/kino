// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines.flow; public interface MutableStateFlow<T> extends StateFlow<T> { T getValue(); boolean compareAndSet(T expected,T update); }
