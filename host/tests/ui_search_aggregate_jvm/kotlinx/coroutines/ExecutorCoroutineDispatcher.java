package kotlinx.coroutines;

import kotlin.coroutines.CoroutineContext;

/** Field-type stand-in for the released owner; the replay never touches the search dispatcher. */
public abstract class ExecutorCoroutineDispatcher implements CoroutineContext {
    protected ExecutorCoroutineDispatcher() {
    }

    public abstract void close();
}
