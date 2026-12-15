package kotlinx.coroutines.flow;

/** Test double of the released flow interface: the replay drives the CAS loop through it. */
public interface MutableStateFlow<T> {
    T getValue();

    boolean compareAndSet(T expect, T update);
}
