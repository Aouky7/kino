package kotlinx.coroutines.flow;

public interface MutableStateFlow<T> extends StateFlow<T> {
    @Override
    T getValue();

    boolean compareAndSet(T expect, T update);
}
