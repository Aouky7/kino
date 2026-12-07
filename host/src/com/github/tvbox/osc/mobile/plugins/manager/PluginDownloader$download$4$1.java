package com.github.tvbox.osc.mobile.plugins.manager;

import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import okhttp3.Call;

public final class PluginDownloader$download$4$1 implements Function1 {
    final Call $call;

    public PluginDownloader$download$4$1(Call call) { this.$call = call; }

    public Object invoke(Object failure) {
        invoke((Throwable) failure);
        return Unit.INSTANCE;
    }

    public final void invoke(Throwable failure) { $call.cancel(); }
}
