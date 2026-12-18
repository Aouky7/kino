package com.github.catvod.net;

import core.sourcelist.fixture.ListBridge;
import java.util.Map;

/**
 * Out-of-seam double for the catvod HTTP helper, shadowed from harness-classes only.
 *
 * {@code SourceViewModel.getFixUrl} resolves an http {@code ext} through a pool task that calls
 * {@code OkHttp.string(url, null)} and then waits on the returned future with the timeout the
 * caller chose. The real helper opens a socket, which would make the replay both slow and
 * non-deterministic, so this double answers from the fixture and can suspend for a controlled
 * time: that is what lets a case show {@code getFixUrl(ext)} (20 s) still resolving while
 * {@code getFixUrl(ext, 6L)} already gave up. It is never part of the target-class origin check.
 */
public final class OkHttp {
    private OkHttp() { }

    public static String string(String url, Map headers) {
        ListBridge.event("okHttp.string:" + url);
        hold();
        if (ListBridge.okHttpThrows) {
            throw new IllegalStateException("fixture-okhttp-failure");
        }
        return ListBridge.okHttpBody;
    }

    /**
     * Applies the case's artificial latency before answering.
     *
     * <p>The release deadline is absolute (case start + {@code okHttpHoldMs}), because the two
     * directions a case can pin have opposite needs and only this one keeps both honest:
     *
     * <ul>
     *   <li>A resolving case uses a few hundred milliseconds, far inside the caller's window, so a
     *       late start cannot stretch the fetch past it.</li>
     *   <li>An expiry case uses a very large value and relies on the caller cancelling the future:
     *       the fetch is still pending whenever the window expires, however long the machine took
     *       to get here. The cancel interrupts this hold.</li>
     * </ul>
     *
     * <p>The interrupt is reported as a failure, never as a value, and the worker's interrupt
     * status is left cleared for the next task.
     */
    private static void hold() {
        long until = ListBridge.okHttpHoldUntilNanos;
        if (Boolean.getBoolean("harness.timing")) {
            System.err.println("hold enter thread=" + Thread.currentThread().getName()
                    + " armed=" + (until != 0L)
                    + " remainingMs=" + (until == 0L ? 0L : (until - System.nanoTime()) / 1000000L));
        }
        while (until != 0L) {
            long remaining = until - System.nanoTime();
            if (remaining <= 0L) return;
            try {
                Thread.sleep(Math.max(1L, Math.min(remaining / 1000000L, 25L)));
            } catch (InterruptedException interrupted) {
                // A cancelled future interrupts the pool task here.
                throw new IllegalStateException("fixture-okhttp-interrupted");
            }
        }
    }
}
