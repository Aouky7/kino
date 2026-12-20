package androidx.activity.result;
public abstract class ActivityResultRegistry {
    public abstract <I, O> ActivityResultLauncher<I> register(String key, ActivityResultContract<I, O> contract, ActivityResultCallback<O> callback);
    public abstract void unregister(String key);
}
