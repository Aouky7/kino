package com.github.tvbox.osc.mobile.plugins.manager;

import kotlin.coroutines.Continuation;
import kotlin.coroutines.jvm.internal.ContinuationImpl;

public final class PluginManagerViewModel$refreshInstalled$1 extends ContinuationImpl {
    int I$0;
    int label;
    Object result;
    final PluginManagerViewModel this$0;

    public PluginManagerViewModel$refreshInstalled$1(PluginManagerViewModel self, Continuation continuation) {
        super(continuation);
        this.this$0 = self;
    }

    public final Object invokeSuspend(Object value) {
        result = value;
        label |= Integer.MIN_VALUE;
        return PluginManagerViewModel.access$refreshInstalled(this$0, this);
    }
}
