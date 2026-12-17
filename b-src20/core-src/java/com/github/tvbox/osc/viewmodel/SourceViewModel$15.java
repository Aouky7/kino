// B2: OkGo callback for the type 0/1/4 getDetail request.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;

public class SourceViewModel$15 extends AbsCallback {
    public final SourceViewModel this$0;
    public final String val$id;
    public final SourceBean val$sourceBean;
    public final long val$startedAt;
    public final int val$type;

    public SourceViewModel$15(SourceViewModel owner, int type, SourceBean sourceBean, String id, long startedAt) {
        this.this$0 = owner;
        this.val$type = type;
        this.val$sourceBean = sourceBean;
        this.val$id = id;
        this.val$startedAt = startedAt;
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
        SourceViewModel.trace("detail", this.val$sourceBean, "\u5f02\u5e38",
                "http=" + response.code() + " elapsedMs="
                        + (System.currentTimeMillis() - this.val$startedAt));
        this.this$0.postDetailResponse("", this.val$sourceBean, this.val$id, false);
    }

    public void onSuccess(Response response) {
        if (this.val$type == 0) {
            String body = (String) response.body();
            SourceViewModel.trace("detail", this.val$sourceBean, "\u539f\u59cb\u8fd4\u56de detailContent", body);
            this.this$0.postDetailResponse(body, this.val$sourceBean, this.val$id, true);
        } else {
            String body = (String) response.body();
            SourceViewModel.trace("detail", this.val$sourceBean, "\u539f\u59cb\u8fd4\u56de detailContent", body);
            this.this$0.postDetailResponse(body, this.val$sourceBean, this.val$id, false);
        }
        SourceViewModel.trace("detail", this.val$sourceBean, "\u89e3\u6790\u5b8c\u6210",
                "elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
    }
}