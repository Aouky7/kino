package com.github.tvbox.osc.mobile.plugins.manager;

import java.io.File;
import java.util.concurrent.CancellationException;
import java.util.concurrent.TimeUnit;
import kotlin.ResultKt;
import kotlin.coroutines.Continuation;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsJvmKt;
import kotlin.coroutines.intrinsics.IntrinsicsKt__IntrinsicsKt;
import kotlin.coroutines.jvm.internal.DebugProbesKt;
import kotlin.coroutines.jvm.internal.SpillingKt;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.BuildersKt;
import kotlinx.coroutines.CancellableContinuation;
import kotlinx.coroutines.CancellableContinuationImpl;
import kotlinx.coroutines.CompletableDeferred;
import kotlinx.coroutines.CompletableDeferredKt;
import kotlinx.coroutines.NonCancellable;
import okhttp3.Call;
import okhttp3.HttpUrl;
import okhttp3.OkHttpClient;
import okhttp3.Request;

public final class PluginDownloader {
    public static final int $stable = 8;
    static { }
    private final Call.Factory calls;
    private final long maxBytes;

    public PluginDownloader(Call.Factory calls, long maxBytes) {
        calls.getClass();
        this.calls = calls;
        this.maxBytes = maxBytes;
    }

    public PluginDownloader(Call.Factory calls, long maxBytes, int mask,
            kotlin.jvm.internal.DefaultConstructorMarker marker) {
        // Java's constructor-chain syntax must keep the default-client branch's pre-delegation check.
        this((mask & 1) != 0 ? ((calls = new OkHttpClient.Builder()
                        .connectTimeout(15L, TimeUnit.SECONDS)
                        .readTimeout(30L, TimeUnit.SECONDS)
                        .followRedirects(true).build()).getClass() != null ? calls : null) : calls,
                (mask & 2) != 0 ? 0x10000000L : maxBytes);
    }

    public static final Call.Factory access$getCalls$p(PluginDownloader self) {
        return self.calls;
    }

    public static final long access$getMaxBytes$p(PluginDownloader self) {
        return self.maxBytes;
    }

    // Method-level erasure preserves the original athrow without a production helper.
    public final <E extends Throwable> Object download(String address, File directory,
            Function1 onProgress, Continuation completion) throws E {
        PluginDownloader$download$1 resumed;
        if (completion instanceof PluginDownloader$download$1
                && (((PluginDownloader$download$1) completion).label & Integer.MIN_VALUE) != 0) {
            resumed = (PluginDownloader$download$1) completion;
            resumed.label -= Integer.MIN_VALUE;
        } else {
            resumed = new PluginDownloader$download$1(this, completion);
        }
        Object result = resumed.result;
        Object suspended = IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED();
        HttpUrl url;
        File temporary;
        CompletableDeferred finished;
        Throwable failure;

        if (resumed.label == 2) {
            failure = (Throwable) resumed.L$6;
            CompletableDeferred ignoredFinished = (CompletableDeferred) resumed.L$5;
            temporary = (File) resumed.L$4;
            HttpUrl ignoredUrl = (HttpUrl) resumed.L$3;
            Function1 ignoredProgress = (Function1) resumed.L$2;
            File ignoredDirectory = (File) resumed.L$1;
            String ignoredAddress = (String) resumed.L$0;
            ResultKt.throwOnFailure(result);
            temporary.delete();
            throw (E) failure;
        }

        if (resumed.label == 1) {
            finished = (CompletableDeferred) resumed.L$5;
            temporary = (File) resumed.L$4;
            url = (HttpUrl) resumed.L$3;
            onProgress = (Function1) resumed.L$2;
            directory = (File) resumed.L$1;
            address = (String) resumed.L$0;
            try {
                ResultKt.throwOnFailure(result);
                return result;
            } catch (Throwable error) {
                failure = error;
            }
        } else if (resumed.label == 0) {
            ResultKt.throwOnFailure(result);
            url = HttpUrl.parse(((Object) kotlin.text.StringsKt__StringsKt.trim(address)).toString());
            if (url == null) {
                coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m(
                        "请输入有效的 HTTP 或 HTTPS 下载链接");
                return null;
            }
            if (!directory.isDirectory() && !directory.mkdirs()) {
                okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("无法创建下载目录");
                return null;
            }
            temporary = File.createTempFile("plugin-", ".download", directory);
            finished = CompletableDeferredKt.CompletableDeferred$default(null, 1, null);
            try {
                resumed.L$0 = SpillingKt.nullOutSpilledVariable(address);
                resumed.L$1 = SpillingKt.nullOutSpilledVariable(directory);
                resumed.L$2 = onProgress;
                resumed.L$3 = url;
                resumed.L$4 = temporary;
                resumed.L$5 = finished;
                resumed.label = 1;
                CancellableContinuationImpl continuation = new CancellableContinuationImpl(
                        IntrinsicsKt__IntrinsicsJvmKt.intercepted(resumed), 1);
                continuation.initCancellability();
                Call call = access$getCalls$p(this).newCall(new Request.Builder().url(url).build());
                ((CancellableContinuation) continuation).invokeOnCancellation(
                        new PluginDownloader$download$4$1(call));
                call.enqueue(new PluginDownloader$download$4$2(
                        temporary, finished, continuation, this, onProgress));
                result = continuation.getResult();
                if (result == IntrinsicsKt__IntrinsicsKt.getCOROUTINE_SUSPENDED()) {
                    DebugProbesKt.probeCoroutineSuspended(resumed);
                }
                if (result == suspended) return suspended;
                return result;
            } catch (Throwable error) {
                failure = error;
            }
        } else {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "call to 'resume' before 'invoke' with coroutine");
            return null;
        }

        if (failure instanceof CancellationException) {
            NonCancellable nonCancellable = NonCancellable.INSTANCE;
            PluginDownloader$download$5 wait = new PluginDownloader$download$5(finished, null);
            resumed.L$0 = SpillingKt.nullOutSpilledVariable(address);
            resumed.L$1 = SpillingKt.nullOutSpilledVariable(directory);
            resumed.L$2 = SpillingKt.nullOutSpilledVariable(onProgress);
            resumed.L$3 = SpillingKt.nullOutSpilledVariable(url);
            resumed.L$4 = temporary;
            resumed.L$5 = SpillingKt.nullOutSpilledVariable(finished);
            resumed.L$6 = failure;
            resumed.label = 2;
            if (BuildersKt.withContext(nonCancellable, wait, resumed) == suspended) return suspended;
        }
        temporary.delete();
        throw (E) failure;
    }
}
