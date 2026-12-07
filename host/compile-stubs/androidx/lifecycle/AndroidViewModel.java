// Compile-only ABI fixture; never include in a runtime artifact.
package androidx.lifecycle; public class AndroidViewModel extends ViewModel { public AndroidViewModel(android.app.Application application) { throw new AssertionError(); } }
