package kotlinx.coroutines;

import java.util.concurrent.CancellationException;

/** Bridge double for the Kotlin {@code cancel$default} synthetic the shipped class calls. */
public final class Job$DefaultImpls {

    private Job$DefaultImpls() {
    }

    public static void cancel$default(Job job, CancellationException cause, int mask, Object marker) {
        if ((mask & 1) != 0) {
            cause = null;
        }
        job.cancel(cause);
    }
}
