// Compile-only ABI fixture; never include in a runtime artifact.
package java.lang;
public final class Class<T> {
    public static Class<?> forName(String name, boolean initialize, ClassLoader loader) { throw new AssertionError(); }
    public static Class<?> forName(String name) { throw new AssertionError(); }
    public Class<?> getComponentType() { throw new AssertionError(); }
    public String getName() { throw new AssertionError(); }
    public java.lang.reflect.Method getMethod(String name, Class<?>... types) { throw new AssertionError(); }
    public ClassLoader getClassLoader() { throw new AssertionError(); }
    public java.lang.reflect.Constructor<T> getDeclaredConstructor(Class<?>... types) { throw new AssertionError(); }
    public String getSimpleName() { throw new AssertionError(); }
    public boolean isAssignableFrom(Class<?> type) { throw new AssertionError(); }
    public java.lang.reflect.Method getDeclaredMethod(String name, Class<?>... types) throws NoSuchMethodException { throw new AssertionError(); }
    public int getModifiers() { throw new AssertionError(); }
    public java.lang.reflect.Field getDeclaredField(String name) { throw new AssertionError(); }
}
