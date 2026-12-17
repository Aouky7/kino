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
        if (ListBridge.okHttpDelayMs > 0L) {
            try {
                Thread.sleep(ListBridge.okHttpDelayMs);
            } catch (InterruptedException interrupted) {
                // A cancelled future interrupts the pool task; report it as a failure, never as a
                // value, and leave the worker thread's interrupt status cleared for the next task.
                throw new IllegalStateException("fixture-okhttp-interrupted");
            }
        }
        if (ListBridge.okHttpThrows) {
            throw new IllegalStateException("fixture-okhttp-failure");
        }
        return ListBridge.okHttpBody;
    }
}
