// B3: spider worker started by getPlay; resolves playerContent on spThreadPool.
package com.github.tvbox.osc.viewmodel;

import android.text.TextUtils;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.LOG;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import org.json.JSONObject;

public class SourceViewModel$21 implements Runnable {
    public final SourceViewModel this$0;
    public final String val$playFlag;
    public final String val$progressKey;
    public final JSONObject val$pushFallbackResult;
    public final SourceViewModel$PushUrl val$pushUrl;
    public final int val$requestSeq;
    public final String val$requestUrl;
    public final SourceBean val$sourceBean;
    public final long val$startedAt;
    public final String val$subtitleKey;
    public final String val$url;

    public SourceViewModel$21(SourceViewModel owner, SourceBean sourceBean, String requestUrl,
                              String playFlag, String url, SourceViewModel$PushUrl pushUrl,
                              String progressKey, String subtitleKey, int requestSeq,
                              long startedAt, JSONObject pushFallbackResult) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$requestUrl = requestUrl;
        this.val$playFlag = playFlag;
        this.val$url = url;
        this.val$pushUrl = pushUrl;
        this.val$progressKey = progressKey;
        this.val$subtitleKey = subtitleKey;
        this.val$requestSeq = requestSeq;
        this.val$startedAt = startedAt;
        this.val$pushFallbackResult = pushFallbackResult;
    }

    public void run() {
        ExecutorService executor = Executors.newSingleThreadExecutor();
        Future future = executor.submit(new SourceViewModel$21$1(this));
        try {
            String body = (String) future.get(this.val$sourceBean.getPlayTimeoutSeconds(),
                    TimeUnit.SECONDS);
            SourceViewModel.trace("play", this.val$sourceBean,
                    "\u539f\u59cb\u8fd4\u56de playerContent", body);
            if (TextUtils.isEmpty(body)) {
                this.this$0.postPlayResult(this.val$requestSeq, this.val$pushFallbackResult);
            } else {
                JSONObject result = this.this$0.normalizePlayerResult(new JSONObject(body));
                result.put("key", this.val$url);
                this.this$0.mergePushHeaders(result, this.val$pushUrl);
                result.put("proKey", this.val$progressKey);
                result.put("subtKey", this.val$subtitleKey);
                if (!result.has("flag")) {
                    result.put("flag", this.val$playFlag);
                }
                if (TextUtils.isEmpty(result.optString("url", ""))
                        && this.this$0.shouldDirectPlay(this.val$sourceBean, this.val$requestUrl)) {
                    this.this$0.postPlayResult(this.val$requestSeq,
                            this.this$0.createDirectPlayResult(this.val$url, this.val$pushUrl,
                                    this.val$progressKey, this.val$subtitleKey, this.val$playFlag));
                } else {
                    this.this$0.postPlayResult(this.val$requestSeq, result);
                }
                SourceViewModel.trace("play", this.val$sourceBean, "\u89e3\u6790\u7ed3\u679c",
                        "json=" + result.toString() + " elapsedMs="
                                + (System.currentTimeMillis() - this.val$startedAt));
            }
        } catch (TimeoutException failure) {
            LOG.i("echo--getPlay--timeout");
            future.cancel(true);
            this.this$0.postPlayResult(this.val$requestSeq, this.val$pushFallbackResult);
        } catch (Exception failure) {
            LOG.i("echo--getPlay--error: " + failure.getMessage());
            SourceViewModel.trace("play", this.val$sourceBean, "\u5f02\u5e38",
                    failure.getClass().getSimpleName() + ":"
                            + SourceViewModel.safe(failure.getMessage()) + " elapsedMs="
                            + (System.currentTimeMillis() - this.val$startedAt));
            this.this$0.postPlayResult(this.val$requestSeq, this.val$pushFallbackResult);
        } finally {
            executor.shutdown();
        }
    }
}
