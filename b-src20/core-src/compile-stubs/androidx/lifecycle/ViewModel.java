// Compile-only declaration; never include in a runtime artifact.
package androidx.lifecycle;

public abstract class ViewModel {
    protected void onCleared() { }
}
