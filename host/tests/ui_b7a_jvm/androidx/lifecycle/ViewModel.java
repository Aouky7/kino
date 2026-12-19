package androidx.lifecycle;

public class ViewModel {
    protected void onCleared() {
    }

    public void clear() {
        onCleared();
    }
}
