package com.github.tvbox.osc.mobile.plugins.manager;

import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.MapsKt__MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.SuspendLambda;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.flow.MutableStateFlow;

public final class PluginManagerViewModel$remove$1 extends SuspendLambda implements Function1 {
    final String $id;
    boolean Z$0;
    int label;
    final PluginManagerViewModel this$0;

    public PluginManagerViewModel$remove$1(PluginManagerViewModel self, String id,
            Continuation continuation) {
        super(1, continuation);
        this.this$0 = self;
        this.$id = id;
    }

    public final Continuation create(Continuation continuation) {
        return new PluginManagerViewModel$remove$1(this$0, $id, continuation);
    }

    public Object invoke(Object continuation) {
        return invoke((Continuation) continuation);
    }

    public final Object invoke(Continuation continuation) {
        return ((PluginManagerViewModel$remove$1) create(continuation)).invokeSuspend(Unit.INSTANCE);
    }

    public final Object invokeSuspend(Object result) {
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        if (label == 2) {
            ResultKt.throwOnFailure(result);
            return Unit.INSTANCE;
        }
        if (label == 1) {
            ResultKt.throwOnFailure(result);
        } else if (label == 0) {
            ResultKt.throwOnFailure(result);
            kotlinx.coroutines.CoroutineDispatcher io = Dispatchers.getIO();
            PluginManagerViewModel$remove$1$removed$1 work =
                    new PluginManagerViewModel$remove$1$removed$1(this$0, $id, null);
            label = 1;
            result = BuildersKt.withContext(io, work, this);
            if (result == suspended) return suspended;
        } else {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        boolean removed = ((Boolean) result).booleanValue();
        if (!removed) {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("无法移除插件文件，请重试");
            return null;
        }
        MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
        String id = $id;
        Object previous;
        PluginManagerState next;
        do {
            previous = state.getValue();
            PluginManagerState current = (PluginManagerState) previous;
            String title = PluginManagerViewModelKt.pluginTitle(id);
            StringBuilder message = new StringBuilder();
            message.append(title);
            message.append("已移除，重新打开应用后生效");
            next = PluginManagerState.copy$default(current, null, false, null, null,
                    message.toString(), false, true,
                    MapsKt__MapsKt.minus(current.getFailures(), id), 47, null);
        } while (!state.compareAndSet(previous, next));
        Z$0 = removed;
        label = 2;
        if (PluginManagerViewModel.access$refreshInstalled(this$0, this) == suspended) return suspended;
        return Unit.INSTANCE;
    }
}
