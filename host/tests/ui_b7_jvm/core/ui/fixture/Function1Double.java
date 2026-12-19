package core.ui.fixture;

import kotlin.jvm.functions.Function1;

/** Mapping double for the request helper; returns a fixed value. */
public final class Function1Double implements Function1<Object, Object> {
    @Override
    public Object invoke(Object value) {
        SchedulerBridge.event("function1.invoke:" + String.valueOf(value));
        return "MAPPED";
    }
}
