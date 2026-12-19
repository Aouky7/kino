package kotlinx.coroutines.sync;

import core.ui.fixture.MutexDouble;
import core.ui.fixture.SchedulerBridge;

/** Public double for the package-private mutex factory: hands back a marker lock. */
public final class MutexKt {
    private MutexKt() {
    }

    public static Mutex Mutex$default(boolean fair, int mask, Object marker) {
        SchedulerBridge.event("mutex.new:" + fair + ":" + mask);
        return new MutexDouble();
    }
}
