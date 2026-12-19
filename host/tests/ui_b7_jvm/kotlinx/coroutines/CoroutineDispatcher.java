package kotlinx.coroutines;

import kotlin.coroutines.CoroutineContext;

/** Minimal dispatcher double; the replay never dispatches. */
public abstract class CoroutineDispatcher implements CoroutineContext {
    protected CoroutineDispatcher() {
    }
}
