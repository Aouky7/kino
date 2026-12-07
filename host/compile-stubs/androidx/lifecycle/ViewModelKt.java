// Compile-only ABI fixture; never include in a runtime artifact.
package androidx.lifecycle; public class ViewModelKt { public static kotlinx.coroutines.CoroutineScope getViewModelScope(ViewModel self) { throw new AssertionError(); } }
