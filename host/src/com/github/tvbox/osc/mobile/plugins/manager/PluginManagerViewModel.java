package com.github.tvbox.osc.mobile.plugins.manager;

import android.app.Application;
import android.net.Uri;
import androidx.lifecycle.AndroidViewModel;
import androidx.lifecycle.ViewModelKt;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import com.koreplay.plugins.open.OpenPluginCatalog;
import java.util.List;
import java.util.concurrent.CancellationException;
import java.util.concurrent.atomic.AtomicInteger;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.collections.CollectionsKt__CollectionsJVMKt;
import kotlin.collections.CollectionsKt___CollectionsKt;
import kotlin.collections.MapsKt__MapsKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.SpillingKt;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.Dispatchers;
import kotlinx.coroutines.Job;
import kotlinx.coroutines.flow.FlowKt;
import kotlinx.coroutines.flow.MutableStateFlow;
import kotlinx.coroutines.flow.StateFlow;
import kotlinx.coroutines.flow.StateFlowKt;

public final class PluginManagerViewModel extends AndroidViewModel {
    public static final int $stable = 8;
    static { }
    private final Application context;
    private final PluginDownloader downloader;
    private final MutableStateFlow mutableState;
    private Job operationJob;
    private final AtomicInteger refreshVersion;
    private final StateFlow state;

    public PluginManagerViewModel(Application application) {
        // The issued constructor checks null before entering AndroidViewModel.
        super(application.getClass() == null ? null : application);
        this.context = application;
        this.downloader = new PluginDownloader(null, 0L, 3, null);
        this.mutableState = StateFlowKt.MutableStateFlow(new PluginManagerState(
                null, false, null, null, null, false, false, null, 255, null));
        this.state = FlowKt.asStateFlow(this.mutableState);
        this.refreshVersion = new AtomicInteger();
        refresh();
    }

    public static final Application access$getContext$p(PluginManagerViewModel self) {
        return self.context;
    }

    public static final PluginDownloader access$getDownloader$p(PluginManagerViewModel self) {
        return self.downloader;
    }

    public static final MutableStateFlow access$getMutableState$p(PluginManagerViewModel self) {
        return self.mutableState;
    }

    public static final Object access$installPackage(PluginManagerViewModel self, Uri uri,
            Continuation continuation) {
        return self.installPackage(uri, continuation);
    }

    public static final Object access$refreshInstalled(PluginManagerViewModel self,
            Continuation continuation) {
        return self.refreshInstalled(continuation);
    }

    public final void cancelDownload() {
        Job job;
        if (((PluginManagerState) mutableState.getValue()).getOperation()
                == PluginOperation.DOWNLOADING && (job = operationJob) != null) {
            Job.DefaultImpls.cancel$default(job, null, 1, null);
        }
    }

    public final void dismissMessage() {
        Object previous;
        do {
            previous = mutableState.getValue();
        } while (!mutableState.compareAndSet(previous, PluginManagerState.copy$default(
                (PluginManagerState) previous, null, false, null, null, null,
                false, false, null, 207, null)));
    }

    public final void download(String address) {
        address.getClass();
        perform(PluginOperation.DOWNLOADING, new PluginManagerViewModel$download$1(this, address, null));
    }

    public final StateFlow getState() {
        return state;
    }

    public final void install(Uri uri) {
        uri.getClass();
        perform(PluginOperation.INSTALLING, new PluginManagerViewModel$install$1(this, uri, null));
    }

    public final void installAll(List uris) {
        uris.getClass();
        List unique = CollectionsKt___CollectionsKt.distinct(uris);
        if (unique.size() <= 1) {
            Uri uri = (Uri) CollectionsKt___CollectionsKt.firstOrNull(unique);
            if (uri != null) install(uri);
            return;
        }
        perform(PluginOperation.INSTALLING, new PluginManagerViewModel$installAll$2(unique, this, null));
    }

    public final Object installPackage(Uri uri, Continuation continuation) {
        PluginManagerViewModel$installPackage$1 resumed;
        if (continuation instanceof PluginManagerViewModel$installPackage$1
                && (((PluginManagerViewModel$installPackage$1) continuation).label
                    & Integer.MIN_VALUE) != 0) {
            resumed = (PluginManagerViewModel$installPackage$1) continuation;
            resumed.label -= Integer.MIN_VALUE;
        } else {
            resumed = new PluginManagerViewModel$installPackage$1(this, continuation);
        }
        Object result = resumed.result;
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        if (resumed.label == 2) {
            PluginPackageInstaller.InstalledPlugin installed =
                    (PluginPackageInstaller.InstalledPlugin) resumed.L$1;
            Uri ignoredUri = (Uri) resumed.L$0;
            ResultKt.throwOnFailure(result);
            return Unit.INSTANCE;
        }
        if (resumed.label == 1) {
            uri = (Uri) resumed.L$0;
            ResultKt.throwOnFailure(result);
        } else if (resumed.label == 0) {
            ResultKt.throwOnFailure(result);
            kotlinx.coroutines.CoroutineDispatcher io = Dispatchers.getIO();
            PluginManagerViewModel$installPackage$installed$1 work =
                    new PluginManagerViewModel$installPackage$installed$1(this, uri, null);
            resumed.L$0 = SpillingKt.nullOutSpilledVariable(uri);
            resumed.label = 1;
            result = BuildersKt.withContext(io, work, resumed);
            if (result == suspended) return suspended;
        } else {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        PluginPackageInstaller.InstalledPlugin installed = (PluginPackageInstaller.InstalledPlugin) result;
        PluginManagerViewModelKt.access$rememberTitles(CollectionsKt__CollectionsJVMKt.listOf(installed));
        Object previous;
        PluginManagerState next;
        do {
            previous = mutableState.getValue();
            PluginManagerState current = (PluginManagerState) previous;
            String title = PluginManagerViewModelKt.pluginTitle(installed.getId());
            StringBuilder message = new StringBuilder();
            message.append(title);
            message.append("已安装，重新打开应用后生效");
            next = PluginManagerState.copy$default(current, null, false, null, null,
                    message.toString(), false, true,
                    MapsKt__MapsKt.minus(current.getFailures(), installed.getId()), 47, null);
        } while (!mutableState.compareAndSet(previous, next));
        resumed.L$0 = SpillingKt.nullOutSpilledVariable(uri);
        resumed.L$1 = SpillingKt.nullOutSpilledVariable(installed);
        resumed.label = 2;
        if (refreshInstalled(resumed) == suspended) return suspended;
        return Unit.INSTANCE;
    }

    public final void perform(PluginOperation operation, Function1 work) {
        if (((PluginManagerState) mutableState.getValue()).getBusy()) return;
        Object previous;
        do {
            previous = mutableState.getValue();
        } while (!mutableState.compareAndSet(previous, PluginManagerState.copy$default(
                (PluginManagerState) previous, null, false, operation, null, null,
                false, false, null, 195, null)));
        operationJob = BuildersKt.launch$default(ViewModelKt.getViewModelScope(this), null, null,
                new PluginManagerViewModel$perform$2(work, this, null), 3, null);
    }

    public final void refresh() {
        BuildersKt.launch$default(ViewModelKt.getViewModelScope(this), null, null,
                new PluginManagerViewModel$refresh$1(this, null), 3, null);
    }

    public final Object refreshInstalled(Continuation continuation) {
        PluginManagerViewModel$refreshInstalled$1 resumed;
        if (continuation instanceof PluginManagerViewModel$refreshInstalled$1
                && (((PluginManagerViewModel$refreshInstalled$1) continuation).label
                    & Integer.MIN_VALUE) != 0) {
            resumed = (PluginManagerViewModel$refreshInstalled$1) continuation;
            resumed.label -= Integer.MIN_VALUE;
        } else {
            resumed = new PluginManagerViewModel$refreshInstalled$1(this, continuation);
        }
        Object result = resumed.result;
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        int version;
        if (resumed.label == 0) {
            ResultKt.throwOnFailure(result);
            version = refreshVersion.incrementAndGet();
        } else if (resumed.label == 1) {
            version = resumed.I$0;
        } else {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }
        try {
            if (resumed.label == 1) {
                ResultKt.throwOnFailure(result);
            } else {
                kotlinx.coroutines.CoroutineDispatcher io = Dispatchers.getIO();
                PluginManagerViewModel$refreshInstalled$installed$1 work =
                        new PluginManagerViewModel$refreshInstalled$installed$1(this, null);
                resumed.I$0 = version;
                resumed.label = 1;
                result = BuildersKt.withContext(io, work, resumed);
                if (result == suspended) return suspended;
            }
            List installed = (List) result;
            PluginManagerViewModelKt.access$rememberTitles(installed);
            Object previous;
            PluginManagerState next;
            do {
                previous = mutableState.getValue();
                PluginManagerState current = (PluginManagerState) previous;
                next = version == refreshVersion.get()
                        ? PluginManagerState.copy$default(current, installed, false, null,
                            null, null, false, false,
                            OpenPluginCatalog.failures(current.getFailures()), 124, null)
                        : current;
            } while (!mutableState.compareAndSet(previous, next));
        } catch (Exception error) {
            if (error instanceof CancellationException) throw (CancellationException) error;
            Object previous;
            do {
                previous = mutableState.getValue();
            } while (!mutableState.compareAndSet(previous, PluginManagerState.copy$default(
                    (PluginManagerState) previous, null, false, null, null,
                    "无法读取已安装插件，请重试", true, false, null, 205, null)));
        }
        return Unit.INSTANCE;
    }

    public final void remove(String id) {
        id.getClass();
        perform(PluginOperation.REMOVING, new PluginManagerViewModel$remove$1(this, id, null));
    }
}
