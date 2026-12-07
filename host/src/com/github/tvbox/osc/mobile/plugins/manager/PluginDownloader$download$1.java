package com.github.tvbox.osc.mobile.plugins.manager;

import kotlin.coroutines.Continuation;
import kotlin.coroutines.jvm.internal.ContinuationImpl;

public final class PluginDownloader$download$1 extends ContinuationImpl {
    Object L$0;
    Object L$1;
    Object L$2;
    Object L$3;
    Object L$4;
    Object L$5;
    Object L$6;
    int label;
    Object result;
    final PluginDownloader this$0;

    public PluginDownloader$download$1(PluginDownloader downloader, Continuation completion) {
        super(completion);
        this.this$0 = downloader;
    }

    public final Object invokeSuspend(Object result) {
        this.result = result;
        this.label |= Integer.MIN_VALUE;
        return this$0.download(null, null, null, this);
    }
}
