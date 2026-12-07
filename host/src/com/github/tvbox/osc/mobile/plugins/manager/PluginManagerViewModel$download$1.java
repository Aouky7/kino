package com.github.tvbox.osc.mobile.plugins.manager;

import android.content.Context;
import android.net.Uri;
import java.io.File;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.SuspendLambda;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.JobKt;
import kotlinx.coroutines.flow.MutableStateFlow;

public final class PluginManagerViewModel$download$1 extends SuspendLambda implements Function1 {
    final String $address;
    Object L$0;
    int label;
    final PluginManagerViewModel this$0;

    // The backend restores the single '-' in the issued R8 method identity.
    public static Unit $r8$lambda$viFaIv_uGJtl18m2oTL1VJ5iMo4(
            PluginManagerViewModel self, PluginDownloadProgress progress) {
        MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(self);
        Object previous;
        do {
            previous = state.getValue();
        } while (!state.compareAndSet(previous, PluginManagerState.copy$default(
                (PluginManagerState) previous, null, false, null, progress, null,
                false, false, null, 247, null)));
        return Unit.INSTANCE;
    }

    public PluginManagerViewModel$download$1(PluginManagerViewModel self, String address,
            Continuation continuation) {
        super(1, continuation);
        this.this$0 = self;
        this.$address = address;
    }

    public final Continuation create(Continuation continuation) {
        return new PluginManagerViewModel$download$1(this$0, $address, continuation);
    }

    public Object invoke(Object continuation) {
        return invoke((Continuation) continuation);
    }

    public final Object invoke(Continuation continuation) {
        return ((PluginManagerViewModel$download$1) create(continuation)).invokeSuspend(Unit.INSTANCE);
    }

    public final Object invokeSuspend(Object result) {
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        File file = null;
        int resumedLabel = label;
        if (resumedLabel == 0) {
            ResultKt.throwOnFailure(result);
        } else if (resumedLabel == 2) {
            file = (File) L$0;
        } else if (resumedLabel != 1) {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        try {
            if (resumedLabel == 2) {
                ResultKt.throwOnFailure(result);
            } else {
                if (resumedLabel == 1) {
                    ResultKt.throwOnFailure(result);
                } else {
                    PluginDownloader downloader = PluginManagerViewModel.access$getDownloader$p(this$0);
                    String address = $address;
                    File directory = new File(((Context) PluginManagerViewModel.access$getContext$p(this$0))
                            .getCacheDir(), "plugin-downloads");
                    $$ExternalSynthetic$kp$d63479d191aaa0bce7afd4885be9136d callback =
                            new $$ExternalSynthetic$kp$d63479d191aaa0bce7afd4885be9136d(this$0);
                    label = 1;
                    result = downloader.download(address, directory, callback, this);
                    if (result == suspended) return suspended;
                }
                file = (File) result;
                JobKt.ensureActive(((Continuation) this).getContext());
                MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
                Object previous;
                do {
                    previous = state.getValue();
                } while (!state.compareAndSet(previous, PluginManagerState.copy$default(
                        (PluginManagerState) previous, null, false, PluginOperation.INSTALLING,
                        null, null, false, false, null, 243, null)));
                Uri uri = Uri.fromFile(file);
                uri.getClass();
                L$0 = file;
                label = 2;
                if (PluginManagerViewModel.access$installPackage(this$0, uri, this) == suspended)
                    return suspended;
            }
        } catch (Throwable error) {
            if (file != null) Boxing.boxBoolean(file.delete());
            throw error;
        }
        if (file != null) Boxing.boxBoolean(file.delete());
        return Unit.INSTANCE;
    }
}
