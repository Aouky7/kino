package core.ui.fixture;

import kotlin.jvm.functions.Function0;

/** Completion double for the CRUD wrappers; records the call and returns nothing. */
public final class Function0Double implements Function0<Object> {
    @Override
    public Object invoke() {
        SchedulerBridge.event("function0.invoke");
        return "DONE";
    }
}