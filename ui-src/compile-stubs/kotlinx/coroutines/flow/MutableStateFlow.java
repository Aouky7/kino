package kotlinx.coroutines.flow;

public interface MutableStateFlow<T> extends StateFlow<T> {
    T getValue();

    boolean compareAndSet(T expect, T update);
}
