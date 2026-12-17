// Compile-only declaration; never include in a runtime artifact.
package androidx.lifecycle;

public class MutableLiveData<T> {
    public void postValue(T value) { }

    public void setValue(T value) { }

    public T getValue() { return null; }
}
