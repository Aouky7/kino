package com.github.tvbox.osc.mobile.plugins.manager;

import android.net.Uri;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CancellationException;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt__CollectionsJVMKt;
import kotlin.collections.CollectionsKt___CollectionsKt;
import kotlin.collections.MapsKt__MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.Boxing;
import kotlin.coroutines.jvm.internal.SpillingKt;
import kotlin.coroutines.jvm.internal.SuspendLambda;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.internal.Ref;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.flow.MutableStateFlow;

public final class PluginManagerViewModel$installAll$2 extends SuspendLambda implements Function1 {
    final List $unique;
    int I$0;
    int I$1;
    Object L$0;
    Object L$1;
    Object L$2;
    Object L$3;
    Object L$4;
    Object L$5;
    int label;
    final PluginManagerViewModel this$0;

    public static CharSequence $r8$lambda$pgWUq4HUZcwl7xaGUviOE6doYoM(String id) {
        return invokeSuspend$lambda$2$0$0(id);
    }

    public PluginManagerViewModel$installAll$2(List unique, PluginManagerViewModel self,
            Continuation continuation) {
        super(1, continuation);
        this.$unique = unique;
        this.this$0 = self;
    }

    public static final CharSequence invokeSuspend$lambda$2$0$0(String id) {
        return PluginManagerViewModelKt.pluginTitle(id);
    }

    public final Continuation create(Continuation continuation) {
        return new PluginManagerViewModel$installAll$2($unique, this$0, continuation);
    }

    public Object invoke(Object continuation) {
        return invoke((Continuation) continuation);
    }

    public final Object invoke(Continuation continuation) {
        return ((PluginManagerViewModel$installAll$2) create(continuation)).invokeSuspend(Unit.INSTANCE);
    }

    public final Object invokeSuspend(Object result) {
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        List remaining;
        List installedIds;
        Ref.ObjectRef failures;
        LinkedHashMap roundFailures = null;
        Iterator iterator = null;
        Uri uri = null;
        int nextIndex = 0;
        boolean resuming = false;
        if (label == 2) {
            Ref.ObjectRef ignoredFailures = (Ref.ObjectRef) L$2;
            List ignoredInstalled = (List) L$1;
            List ignoredRemaining = (List) L$0;
            ResultKt.throwOnFailure(result);
            return Unit.INSTANCE;
        } else if (label == 1) {
            nextIndex = I$0;
            uri = (Uri) L$5;
            iterator = (Iterator) L$4;
            roundFailures = (LinkedHashMap) L$3;
            failures = (Ref.ObjectRef) L$2;
            installedIds = (List) L$1;
            remaining = (List) L$0;
            resuming = true;
        } else if (label == 0) {
            ResultKt.throwOnFailure(result);
            remaining = $unique;
            installedIds = new ArrayList();
            failures = new Ref.ObjectRef();
            failures.element = MapsKt__MapsKt.emptyMap();
        } else {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        while (resuming || !((java.util.Collection) remaining).isEmpty()) {
            if (!resuming) {
                roundFailures = new LinkedHashMap();
                iterator = ((Iterable) remaining).iterator();
                nextIndex = 0;
            }
            while (resuming || iterator.hasNext()) {
                int index = nextIndex;
                if (!resuming) {
                    index = nextIndex + 1;
                    uri = (Uri) iterator.next();
                    MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
                    List unique = $unique;
                    Object previous;
                    do {
                        previous = state.getValue();
                    } while (!state.compareAndSet(previous, PluginManagerState.copy$default(
                            (PluginManagerState) previous, null, false, null,
                            new PluginDownloadProgress((long) (installedIds.size() + nextIndex + 1),
                                    Boxing.boxLong((long) unique.size())),
                            null, false, false, null, 247, null)));
                }
                try {
                    if (resuming) {
                        resuming = false;
                        ResultKt.throwOnFailure(result);
                    } else {
                        kotlinx.coroutines.CoroutineDispatcher io = Dispatchers.getIO();
                        PluginManagerViewModel$installAll$2$installed$1 work =
                                new PluginManagerViewModel$installAll$2$installed$1(this$0, uri, null);
                        L$0 = remaining;
                        L$1 = installedIds;
                        L$2 = failures;
                        L$3 = roundFailures;
                        L$4 = iterator;
                        L$5 = uri;
                        I$0 = index;
                        I$1 = nextIndex;
                        label = 1;
                        result = BuildersKt.withContext(io, work, this);
                        if (result == suspended) return suspended;
                    }
                    PluginPackageInstaller.InstalledPlugin installed =
                            (PluginPackageInstaller.InstalledPlugin) result;
                    PluginManagerViewModelKt.access$rememberTitles(
                            CollectionsKt__CollectionsJVMKt.listOf(installed));
                    ((java.util.Collection) installedIds).add(installed.getId());
                    MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
                    Object previous;
                    PluginManagerState next;
                    do {
                        previous = state.getValue();
                        PluginManagerState current = (PluginManagerState) previous;
                        next = PluginManagerState.copy$default(current, null, false, null,
                                null, null, false, false,
                                MapsKt__MapsKt.minus(current.getFailures(), installed.getId()), 127, null);
                    } while (!state.compareAndSet(previous, next));
                } catch (CancellationException error) {
                    throw error;
                } catch (Exception error) {
                    ((Map) roundFailures).put(uri, PluginManagerViewModelKt.access$installFailure(error));
                }
                nextIndex = index;
            }
            failures.element = roundFailures;
            if (((java.util.AbstractMap) roundFailures).size() == remaining.size()) break;
            java.util.Set failedUris = roundFailures.keySet();
            failedUris.getClass();
            remaining = CollectionsKt___CollectionsKt.toList(failedUris);
        }
        MutableStateFlow state = PluginManagerViewModel.access$getMutableState$p(this$0);
        Object previous;
        PluginManagerState next;
        do {
            previous = state.getValue();
            PluginManagerState current = (PluginManagerState) previous;
            StringBuilder message = new StringBuilder();
            if (!((java.util.Collection) installedIds).isEmpty()) {
                message.append("已安装 ");
                message.append(CollectionsKt___CollectionsKt.joinToString$default(
                        CollectionsKt___CollectionsKt.distinct(installedIds), "、", null,
                        null, 0, null,
                        new $$ExternalSynthetic$kp$5fe12945d17a9525e3afdb75227552d1(), 30, null));
            }
            if (!((Map) failures.element).isEmpty()) {
                if (((CharSequence) message).length() > 0) message.append("；");
                message.append(((Map) failures.element).size());
                message.append(" 个未安装：");
                message.append(CollectionsKt___CollectionsKt.joinToString$default(
                        CollectionsKt___CollectionsKt.distinct(((Map) failures.element).values()),
                        "；", null, null, 0, null, null, 62, null));
            }
            if (!((java.util.Collection) installedIds).isEmpty()) message.append("。重新打开应用后生效");
            String text = message.toString();
            boolean error = installedIds.isEmpty();
            boolean restartRequired = current.getRestartRequired()
                    || !((java.util.Collection) installedIds).isEmpty();
            next = PluginManagerState.copy$default(current, null, false, null, null,
                    text, error, restartRequired, null, 143, null);
        } while (!state.compareAndSet(previous, next));
        L$0 = SpillingKt.nullOutSpilledVariable(remaining);
        L$1 = SpillingKt.nullOutSpilledVariable(installedIds);
        L$2 = SpillingKt.nullOutSpilledVariable(failures);
        L$3 = null;
        L$4 = null;
        L$5 = null;
        label = 2;
        if (PluginManagerViewModel.access$refreshInstalled(this$0, this) == suspended) return suspended;
        return Unit.INSTANCE;
    }
}
