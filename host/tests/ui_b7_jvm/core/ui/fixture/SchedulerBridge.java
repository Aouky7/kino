package core.ui.fixture;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

/** Shared observation log for the UI search scheduler doubles; no Android, no network. */
public final class SchedulerBridge {
    public static final List<String> EVENTS = new ArrayList<String>();
    public static final List<String> NETWORK = new ArrayList<String>();
    public static Object lastScope;
    public static Object lastJob;
    public static Object lastBlock;
    public static Object lastTimeoutBlock;
    public static Object lastContinuation;
    public static String lastBlockClass = "";
    /** Return value of the timeout double; the B7g cases expect the original literal. */
    public static Object timeoutResult = "TIMEOUT-RESULT";
    /** Side effect the timeout double runs before returning, so a case can move the token. */
    public static Runnable timeoutAction;
    /** Return value of the scoped-coroutine double; defaults to the suspension marker. */
    public static Object coroutineScopeResult =
            kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
    /** Side effect the scoped-coroutine double runs with the block before returning. */
    public static Consumer<Object> coroutineScopeHook;
    /** When true, the visibility seam double throws instead of returning its input. */
    public static boolean visibilityThrows;
    /** When true, the visibility seam double reports no visible source. */
    public static boolean visibilityEmpty;

    private SchedulerBridge() {
    }

    public static void reset() {
        EVENTS.clear();
        NETWORK.clear();
        lastScope = null;
        lastJob = null;
        lastBlock = null;
        lastTimeoutBlock = null;
        lastContinuation = null;
        lastBlockClass = "";
        timeoutResult = "TIMEOUT-RESULT";
        timeoutAction = null;
        coroutineScopeResult =
                kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        coroutineScopeHook = null;
        visibilityThrows = false;
        visibilityEmpty = false;
    }

    public static void event(String value) {
        EVENTS.add(value);
    }

    public static void network(String value) {
        NETWORK.add(value);
    }
}
