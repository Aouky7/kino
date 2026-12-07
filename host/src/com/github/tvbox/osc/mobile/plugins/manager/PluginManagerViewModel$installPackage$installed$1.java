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

public final class PluginManagerViewModel$installPackage$installed$1 extends SuspendLambda implements Function2 {
    final Uri $uri;
    int label;
    final PluginManagerViewModel this$0;

    public PluginManagerViewModel$installPackage$installed$1(PluginManagerViewModel self, Uri $uri, Continuation continuation) {
        super(2, continuation);
        this.this$0 = self;
        this.$uri = $uri;
    }

    public final Continuation create(Object ignored, Continuation continuation) {
        return new PluginManagerViewModel$installPackage$installed$1(this$0, $uri, continuation);
    }

    public Object invoke(Object scope, Object continuation) {
        return invoke((CoroutineScope) scope, (Continuation) continuation);
    }

    public final Object invoke(CoroutineScope scope, Continuation continuation) {
        return ((PluginManagerViewModel$installPackage$installed$1) create(scope, continuation)).invokeSuspend(Unit.INSTANCE);
    }

    public final Object invokeSuspend(Object result) {
        IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        if (label == 0) {
            ResultKt.throwOnFailure(result);
            return PluginPackageInstaller.INSTANCE.install((Context) PluginManagerViewModel.access$getContext$p(this$0), $uri);
        }
        okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                "call to 'resume' before 'invoke' with coroutine");
        return null;
    }
}
