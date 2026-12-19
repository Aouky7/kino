package kotlin.coroutines.intrinsics;

import core.ui.fixture.SchedulerBridge;
import kotlin.coroutines.Continuation;

/**
 * Public double of the package-private stdlib facade the machines call.
 *
 * <p>The shipped body wraps the continuation when its context carries an interceptor; the replay
 * contexts never do, so the double records the call and hands the continuation back.
 */
public class IntrinsicsKt__IntrinsicsJvmKt {

    private IntrinsicsKt__IntrinsicsJvmKt() {
    }

    public static Continuation intercepted(Continuation completion) {
        SchedulerBridge.event("continuation.intercepted");
        return completion;
    }
}
