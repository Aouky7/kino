// Compile-only ABI fixture; never include in a runtime artifact.
package java.lang.reflect;
public final class Constructor<T> extends AccessibleObject {
    public T newInstance(Object... values) { throw new AssertionError(); }
}
