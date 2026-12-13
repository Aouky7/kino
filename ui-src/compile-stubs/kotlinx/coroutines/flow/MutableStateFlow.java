package kotlinx.coroutines.flow;

public interface MutableStateFlow<T> {
    T getValue();

    boolean compareAndSet(T expect, T update);
}
