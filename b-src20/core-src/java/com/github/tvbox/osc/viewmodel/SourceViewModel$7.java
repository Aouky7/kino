// B1a: OkGo callback for the type 0/1 getList(SortData, page) request.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;

public class SourceViewModel$7 extends AbsCallback {
    public final SourceViewModel this$0;
    public final SourceBean val$homeSourceBean;
    public final long val$startedAt;
    public final int val$type;

    public SourceViewModel$7(SourceViewModel owner, int type, SourceBean homeSourceBean, long startedAt) {
        this.this$0 = owner;
        this.val$type = type;
        this.val$homeSourceBean = homeSourceBean;
        this.val$startedAt = startedAt;
    }

    public String convertResponse(okhttp3.Response response) {
        if (response.body() != null) {
            return response.body().string();
        }
        okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("网络请求错误");
        return null;
    }

    public void onError(Response response) {
        super.onError(response);
        SourceViewModel.trace("list", this.val$homeSourceBean, "异常",
                "http=" + response.code() + " elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
        this.this$0.listResult.postValue(null);
    }

    public void onSuccess(Response response) {
        if (this.val$type == 0) {
            String body = (String) response.body();
            SourceViewModel.trace("list", this.val$homeSourceBean, "原始返回 categoryContent", body);
            this.this$0.xml(this.this$0.listResult, body, this.val$homeSourceBean.getKey());
        } else {
            String body = (String) response.body();
            SourceViewModel.trace("list", this.val$homeSourceBean, "原始返回 categoryContent", body);
            this.this$0.json(this.this$0.listResult, body, this.val$homeSourceBean.getKey());
        }
        SourceViewModel.trace("list", this.val$homeSourceBean, "解析完成",
                "elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
    }
}
