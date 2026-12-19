package androidx.lifecycle;

import kotlin.coroutines.CoroutineContext;

import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.Job;

/** The replay is single-threaded, so the scope hands out a scope double and never dispatches. */
public final class ViewModelKt {
    private ViewModelKt() {
    }

    public static final CoroutineScope getViewModelScope(ViewModel model) {
        CoroutineScope scope = new Scope();
        core.ui.fixture.SchedulerBridge.lastScope = scope;
        return scope;
    }

    private static final class Scope implements CoroutineScope {
        @Override
        public CoroutineContext getCoroutineContext() {
            return null;
        }
    }
}
