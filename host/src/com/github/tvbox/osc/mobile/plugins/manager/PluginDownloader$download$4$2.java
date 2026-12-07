package com.github.tvbox.osc.mobile.plugins.manager;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import kotlin.Result;
import kotlin.ResultKt;
import kotlin.Unit;
import kotlin.coroutines.Continuation;
import kotlin.io.CloseableKt;
import kotlin.jvm.functions.Function1;
import kotlinx.coroutines.CancellableContinuation;
import kotlinx.coroutines.CompletableDeferred;
import okhttp3.Call;
import okhttp3.Callback;
import okhttp3.MediaType;
import okhttp3.Response;
import okhttp3.ResponseBody;

public final class PluginDownloader$download$4$2 implements Callback {
    final CancellableContinuation $continuation;
    final CompletableDeferred $finished;
    final Function1 $onProgress;
    final File $temporary;
    final PluginDownloader this$0;

    public PluginDownloader$download$4$2(File temporary, CompletableDeferred finished,
            CancellableContinuation continuation, PluginDownloader downloader, Function1 onProgress) {
        this.$temporary = temporary;
        this.$finished = finished;
        this.$continuation = continuation;
        this.this$0 = downloader;
        this.$onProgress = onProgress;
    }

    public void onFailure(Call call, IOException failure) {
        call.getClass();
        failure.getClass();
        $temporary.delete();
        $finished.complete(Unit.INSTANCE);
        if ($continuation.isActive()) {
            Result.Companion companion = Result.Companion;
            ((Continuation) $continuation).resumeWith(
                    Result.constructor_impl(ResultKt.createFailure(failure)));
        }
    }

    public void onResponse(Call call, Response response) {
        call.getClass();
        response.getClass();
        try {
            Throwable responseFailure = null;
            try {
                CancellableContinuation continuation = $continuation;
                PluginDownloader downloader = this$0;
                Function1 onProgress = $onProgress;
                File temporary = $temporary;
                if (!continuation.isActive()) return;
                if (!response.isSuccessful()) {
                    int code = response.code();
                    StringBuilder message = new StringBuilder("下载失败（HTTP ");
                    message.append(code);
                    message.append("）");
                    throw new IOException(message.toString());
                }
                ResponseBody body = response.body();
                if (body == null) throw new IOException("下载内容为空");
                MediaType contentType = body.contentType();
                String subtype = contentType == null ? null : contentType.subtype();
                if (subtype != null && kotlin.text.StringsKt__StringsKt.contains(subtype, "html", true)) {
                    throw new IOException("链接返回的是网页，请填写插件文件的直接下载链接");
                }
                Long total = Long.valueOf(body.contentLength());
                if (((Number) total).longValue() < 0L) total = null;
                if (total != null && total.longValue() > PluginDownloader.access$getMaxBytes$p(downloader)) {
                    throw new IOException("插件文件过大");
                }
                long received = 0L;
                onProgress.invoke(new PluginDownloadProgress(received, total));
                InputStream input = body.byteStream();
                Throwable inputFailure = null;
                try {
                    temporary.getClass();
                    FileOutputStream output = new FileOutputStream(temporary);
                    Throwable outputFailure = null;
                    try {
                        byte[] buffer = new byte[65536];
                        long lastProgress = 0L;
                        while (continuation.isActive()) {
                            int count = input.read(buffer);
                            if (count < 0) break;
                            received += count;
                            if (received > PluginDownloader.access$getMaxBytes$p(downloader)) {
                                throw new IOException("插件文件过大");
                            }
                            output.write(buffer, 0, count);
                            long now = System.nanoTime();
                            if (now - lastProgress >= 100000000L) {
                                onProgress.invoke(new PluginDownloadProgress(received, total));
                                lastProgress = now;
                            }
                        }
                        Unit ignored = Unit.INSTANCE;
                    } catch (Throwable failure) {
                        outputFailure = failure;
                        throw failure;
                    } finally {
                        CloseableKt.closeFinally(output, outputFailure);
                    }
                } catch (Throwable failure) {
                    inputFailure = failure;
                    throw failure;
                } finally {
                    CloseableKt.closeFinally(input, inputFailure);
                }
                if (!continuation.isActive()) return;
                if (received == 0L) throw new IOException("下载内容为空");
                if (total != null && received != total.longValue()) {
                    throw new IOException("下载不完整，请重试");
                }
                onProgress.invoke(new PluginDownloadProgress(received, total));
                ((Continuation) continuation).resumeWith(Result.constructor_impl(temporary));
            } catch (Throwable failure) {
                responseFailure = failure;
                throw failure;
            } finally {
                CloseableKt.closeFinally(response, responseFailure);
            }
        } catch (Exception failure) {
            if ($continuation.isActive()) {
                Result.Companion companion = Result.Companion;
                ((Continuation) $continuation).resumeWith(
                        Result.constructor_impl(ResultKt.createFailure(failure)));
            }
        } finally {
            if (!$continuation.isCompleted() || $continuation.isCancelled()) $temporary.delete();
            $finished.complete(Unit.INSTANCE);
        }
    }
}
