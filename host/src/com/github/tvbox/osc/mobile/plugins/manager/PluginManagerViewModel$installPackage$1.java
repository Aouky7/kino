package com.github.tvbox.osc.mobile.plugins.manager;

import kotlin.coroutines.Continuation;
import kotlin.coroutines.jvm.internal.ContinuationImpl;

public final class PluginManagerViewModel$installPackage$1 extends ContinuationImpl {
    Object L$0;
    Object L$1;
    int label;
    Object result;
    final PluginManagerViewModel this$0;

    public PluginManagerViewModel$installPackage$1(PluginManagerViewModel self, Continuation continuation) {
        super(continuation);
        this.this$0 = self;
    }

    public final Object invokeSuspend(Object value) {
        result = value;
        label |= Integer.MIN_VALUE;
        return PluginManagerViewModel.access$installPackage(this$0, null, this);
    }
}
