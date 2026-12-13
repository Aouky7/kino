package core.ui.fixture.aggregate;

import java.util.ArrayList;
import java.util.List;

import kotlinx.coroutines.flow.MutableStateFlow;

/**
 * Test double of the released {@code MutableStateFlow} the published aggregate is written through.
 *
 * <p>The frozen {@code publishResult} runs the standard collect-style CAS loop: read {@code value},
 * build the next state, then {@code compareAndSet}. The double reproduces that contract literally -
 * getValue returns the current reference and compareAndSet only succeeds when the expected reference
 * is still the current one, i.e. reference equality, exactly like AtomicReference#compareAndSet. The
 * replay is single threaded, so atomicity itself is not modelled; what matters is that a losing
 * compareAndSet re-reads the freshly published state on the next loop iteration.
 *
 * <p>A failure can be injected ({@link #failures}) together with the value another publisher slipped
 * in ({@link #interleave}) so the retry path is reachable and observable, and {@link #pending} lands
 * a concurrent store between the loop's read and its compareAndSet so the expected-value check itself
 * is exercised. Every call is traced.
 */
public final class AggregateFlow implements MutableStateFlow<Object> {

    public Object value;
    public int failures;
    public Object interleave;
    public Object pending;
    public int attempts;
    public final List<String> trace = new ArrayList<String>();

    public AggregateFlow(Object initial) {
        this.value = initial;
    }

    @Override
    public Object getValue() {
        return value;
    }

    @Override
    public boolean compareAndSet(Object expect, Object update) {
        attempts++;
        if (pending != null) {
            value = pending;
            pending = null;
        }
        if (failures > 0) {
            failures--;
            if (interleave != null) {
                value = interleave;
                interleave = null;
            }
            trace.add("fail");
            return false;
        }
        if (value != expect) {
            trace.add("identity-mismatch");
            return false;
        }
        value = update;
        trace.add("ok");
        return true;
    }
}
