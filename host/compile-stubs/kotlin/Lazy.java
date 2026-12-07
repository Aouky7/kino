// Compile-only ABI fixture; never include in a runtime artifact.
package kotlin;
public interface Lazy<T> {
    T getValue();
}
