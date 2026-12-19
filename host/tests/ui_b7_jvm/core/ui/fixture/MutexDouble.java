package core.ui.fixture;

import kotlinx.coroutines.sync.Mutex;

/** Marker lock for the activation seam; never locked by the replay. */
public final class MutexDouble implements Mutex {
}
