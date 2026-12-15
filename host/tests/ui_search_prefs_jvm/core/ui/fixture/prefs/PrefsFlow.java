package core.ui.fixture.prefs;

import kotlinx.coroutines.flow.MutableStateFlow;

/** Deterministic MutableStateFlow double that records attempts and can fail a fixed CAS count. */
public final class PrefsFlow implements MutableStateFlow<Object> {

    public Object value;
    public int failures;
    public int attempts;

    public PrefsFlow(Object initial) {
        this.value = initial;
    }

    @Override
    public Object getValue() {
        return value;
    }

    @Override
    public boolean compareAndSet(Object expect, Object update) {
        attempts++;
        if (failures > 0) {
            failures--;
            return false;
        }
        if (value != expect) {
            return false;
        }
        value = update;
        return true;
    }
}
