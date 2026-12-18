// B3: OkGo callback for the type 4 getPlay request.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;
import org.json.JSONObject;

public class SourceViewModel$22 extends AbsCallback {
    public final SourceViewModel this$0;
    public final String val$playFlag;
    public final String val$progressKey;
    public final JSONObject val$pushFallbackResult;
    public final SourceViewModel$PushUrl val$pushUrl;
    public final int val$requestSeq;
    public final SourceBean val$sourceBean;
    public final long val$startedAt;
    public final String val$subtitleKey;
    public final String val$url;

    public SourceViewModel$22(SourceViewModel owner, SourceBean sourceBean, String url,
                              SourceViewModel$PushUrl pushUrl, String progressKey,
                              String subtitleKey, String playFlag, int requestSeq,
                              long startedAt, JSONObject pushFallbackResult) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$url = url;
        this.val$pushUrl = pushUrl;
        this.val$progressKey = progressKey;
        this.val$subtitleKey = subtitleKey;
        this.val$playFlag = playFlag;
        this.val$requestSeq = requestSeq;
        this.val$startedAt = startedAt;
        this.val$pushFallbackResult = pushFallbackResult;
    }

    public String convertResponse(okhttp3.Response response) {
        if (response.body() != null) {
            return response.body().string();
        }
        okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("\u7f51\u7edc\u8bf7\u6c42\u9519\u8bef");
        return null;
    }

    public void onError(Response response) {
        super.onError(response);
        SourceViewModel.trace("play", this.val$sourceBean, "\u5f02\u5e38",
                "http=" + response.code() + " elapsedMs="
                        + (System.currentTimeMillis() - this.val$startedAt));
        this.this$0.postPlayResult(this.val$requestSeq, this.val$pushFallbackResult);
    }

    public void onSuccess(Response response) {
        String body = (String) response.body();
        SourceViewModel.trace("play", this.val$sourceBean, "\u539f\u59cb\u8fd4\u56de playerContent", body);
        try {
            JSONObject result = this.this$0.normalizePlayerResult(new JSONObject(body));
            result.put("key", this.val$url);
            this.this$0.mergePushHeaders(result, this.val$pushUrl);
            result.put("proKey", this.val$progressKey);
            result.put("subtKey", this.val$subtitleKey);
            if (!result.has("flag")) {
                result.put("flag", this.val$playFlag);
            }
            this.this$0.postPlayResult(this.val$requestSeq, result);
            SourceViewModel.trace("play", this.val$sourceBean, "\u89e3\u6790\u7ed3\u679c",
                    result.toString() + " elapsedMs="
                            + (System.currentTimeMillis() - this.val$startedAt));
        } catch (Throwable failure) {
            failure.printStackTrace();
            this.this$0.postPlayResult(this.val$requestSeq, this.val$pushFallbackResult);
        }
    }
}
