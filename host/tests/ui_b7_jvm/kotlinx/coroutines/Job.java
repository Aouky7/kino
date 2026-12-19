package kotlinx.coroutines;

import java.util.concurrent.CancellationException;

/** Double for the coroutines job surface the search view model touches. */
public interface Job {
    void cancel(CancellationException cause);
}
