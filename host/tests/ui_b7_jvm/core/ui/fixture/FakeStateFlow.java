package core.ui.fixture;

import kotlinx.coroutines.flow.MutableStateFlow;

/** Deterministic MutableStateFlow double: records attempts and can fail a fixed number of CAS calls. */
public final class FakeStateFlow implements MutableStateFlow<Object> {
    public Object value;
    public int failures;
    public int attempts;
    public int stores;

    public FakeStateFlow(Object initial) {
        this.value = initial;
    }

    @Override
    public Object getValue() {
        return value;
    }

    @Override
    public void setValue(Object update) {
        attempts++;
        stores++;
        value = update;
    }

    @Override
    public boolean compareAndSet(Object expect, Object update) {
        attempts++;
        if (failures > 0) {
            failures--;
            return false;
        }
        if (expect != value) {
            return false;
        }
        value = update;
        return true;
    }
}
