package core.ui.fixture;

import kotlin.jvm.functions.Function0;

/** Resolves its initializer once on the first read and records the call. */
public final class LazyDouble implements kotlin.Lazy<Object> {
    private final Function0 initializer;
    private Object value;
    private boolean done;

    public LazyDouble(Function0 initializer) {
        this.initializer = initializer;
    }

    @Override
    public Object getValue() {
        if (!done) {
            SchedulerBridge.event("lazy.invoke");
            value = initializer.invoke();
            done = true;
        }
        return value;
    }

    @Override
    public boolean isInitialized() {
        return done;
    }
}
