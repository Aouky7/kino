package androidx.lifecycle;

public abstract class ViewModel {
    /** Replay counter: proves a subclass reached the superclass hook. */
    public static int onClearedCalls;

    protected void onCleared() { onClearedCalls++; }
    public void clear() { onCleared(); }
}
