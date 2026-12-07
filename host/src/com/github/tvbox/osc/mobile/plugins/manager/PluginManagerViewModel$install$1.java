package com.github.tvbox.osc.mobile.plugins.manager;

import android.content.Context;
import android.net.Uri;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.SuspendLambda;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlinx.coroutines.CoroutineScope;

public final class PluginManagerViewModel$install$1 extends SuspendLambda implements Function1 {
    final Uri $uri;
    int label;
    final PluginManagerViewModel this$0;

    public PluginManagerViewModel$install$1(PluginManagerViewModel self, Uri $uri, Continuation continuation) {
        super(1, continuation);
        this.this$0 = self;
        this.$uri = $uri;
    }

    public final Continuation create(Continuation continuation) {
        return new PluginManagerViewModel$install$1(this$0, $uri, continuation);
    }

    public Object invoke(Object continuation) {
        return invoke((Continuation) continuation);
    }

    public final Object invoke(Continuation continuation) {
        return ((PluginManagerViewModel$install$1) create(continuation)).invokeSuspend(Unit.INSTANCE);
    }

    public final Object invokeSuspend(Object result) {
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        if (label == 0) {
            ResultKt.throwOnFailure(result);
            label = 1;
            if (PluginManagerViewModel.access$installPackage(this$0, $uri, this) == suspended) return suspended;
        } else if (label == 1) {
            ResultKt.throwOnFailure(result);
        } else {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                        "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        return Unit.INSTANCE;
    }
}
