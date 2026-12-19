package core.ui.fixture;

import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;

/** Read-only view over a mutable cell: a distinct object, like the shipped wrapper. */
public final class StateFlowDouble implements StateFlow<Object> {
    private final MutableStateFlow delegate;

    public StateFlowDouble(MutableStateFlow delegate) {
        this.delegate = delegate;
    }

    @Override
    public Object getValue() {
        return delegate.getValue();
    }
}
