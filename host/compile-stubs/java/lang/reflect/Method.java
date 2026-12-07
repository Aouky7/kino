// Compile-only ABI fixture; never include in a runtime artifact.
package java.lang.reflect;
public final class Method extends AccessibleObject {
    public Object invoke(Object receiver, Object... arguments) { throw new AssertionError(); }
    public int getModifiers() { throw new AssertionError(); }
    public Class<?> getReturnType() { throw new AssertionError(); }
}
