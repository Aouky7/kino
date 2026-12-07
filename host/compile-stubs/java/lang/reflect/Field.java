// Compile-only ABI fixture; never include in a runtime artifact.
package java.lang.reflect;
public final class Field extends AccessibleObject {
    public Object get(Object receiver) { throw new AssertionError(); }
    public void set(Object receiver, Object value) { throw new AssertionError(); }
}
