package com.github.tvbox.osc.mobile.plugins.manager;

import java.util.concurrent.CancellationException;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.SuspendLambda;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlinx.coroutines.CoroutineScope;
import kotlinx.coroutines.flow.MutableStateFlow;

public final class PluginManagerViewModel$perform$2 extends SuspendLambda implements Function2 {
    final Function1 $work;
    int label;
    final PluginManagerViewModel this$0;

    public PluginManagerViewModel$perform$2(Function1 work, PluginManagerViewModel self,
            Continuation continuation) {
        super(2, continuation);
        this.$work = work;
        this.this$0 = self;
    }

    public final Continuation create(Object ignored, Continuation continuation) {
        return new PluginManagerViewModel$perform$2($work, this$0, continuation);
    }

    public Object invoke(Object scope, Object continuation) {
        return invoke((CoroutineScope) scope, (Continuation) continuation);
    }

    public final Object invoke(CoroutineScope scope, Continuation continuation) {
        return ((PluginManagerViewModel$perform$2) create(scope, continuation)).invokeSuspend(Unit.INSTANCE);
    }

    public final Object invokeSuspend(Object result) {
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        if (label == 0) {
            ResultKt.throwOnFailure(result);
        } else if (label != 1) {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        boolean waiting = false;
        try {
            if (label == 1) {
                ResultKt.throwOnFailure(result);
            } else {
                label = 1;
                if ($work.invoke(this) == suspended) {
                    waiting = true;
                    return suspended;
                }
            }
        } catch (CancellationException error) {
            MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
            Object previous;
            do {
                previous = state.getValue();
            } while (!state.compareAndSet(previous, PluginManagerState.copy$default(
                    (PluginManagerState) previous, null, false, null, null,
                    "已取消下载", false, false, null, 207, null)));
            throw error;
        } catch (Exception error) {
            MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
            Object previous;
            do {
                previous = state.getValue();
            } while (!state.compareAndSet(previous, PluginManagerState.copy$default(
                    (PluginManagerState) previous, null, false, null, null,
                    PluginManagerViewModelKt.access$installFailure(error), true, false,
                    null, 207, null)));
        } finally {
            // A suspended call retains its operation; completion always restores IDLE.
            if (!waiting) {
                MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
                Object previous;
                do {
                    previous = state.getValue();
                } while (!state.compareAndSet(previous, PluginManagerState.copy$default(
                        (PluginManagerState) previous, null, false, PluginOperation.IDLE,
                        null, null, false, false, null, 243, null)));
            }
        }
        return Unit.INSTANCE;
    }
}
