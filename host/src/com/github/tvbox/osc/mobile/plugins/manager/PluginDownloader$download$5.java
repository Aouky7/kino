package com.github.tvbox.osc.mobile.plugins.manager;

import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.SuspendLambda;
import kotlin.jvm.functions.Function2;
import kotlinx.coroutines.CompletableDeferred;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.Deferred;

public final class PluginDownloader$download$5 extends SuspendLambda implements Function2 {
    final CompletableDeferred $finished;
    int label;

    public PluginDownloader$download$5(CompletableDeferred finished, Continuation completion) {
        super(2, completion);
        this.$finished = finished;
    }

    public final Continuation create(Object scope, Continuation completion) {
        return new PluginDownloader$download$5($finished, completion);
    }

    public Object invoke(Object scope, Object completion) {
        return invoke((CoroutineScope) scope, (Continuation) completion);
    }

    public final Object invoke(CoroutineScope scope, Continuation completion) {
        return ((PluginDownloader$download$5) create(scope, completion)).invokeSuspend(Unit.INSTANCE);
    }

    public final Object invokeSuspend(Object result) {
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        if (label == 0) {
            ResultKt.throwOnFailure(result);
            label = 1;
            if (((Deferred) $finished).await(this) == suspended) return suspended;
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
