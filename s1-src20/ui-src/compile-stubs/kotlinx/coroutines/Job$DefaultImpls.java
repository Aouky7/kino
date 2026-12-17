package kotlinx.coroutines;

import java.util.concurrent.CancellationException;

/** Compile-only stub: the coroutines cancel$default bridge the shipped class calls. */
public final class Job$DefaultImpls {

    private Job$DefaultImpls() {
    }

    public static void cancel$default(Job job, CancellationException cause, int mask, Object marker) {
        throw new AssertionError("compile stub");
    }
}
