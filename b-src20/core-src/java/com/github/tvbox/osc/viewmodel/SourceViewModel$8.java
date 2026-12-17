// B1a: OkGo callback for the type 4 getList(SortData, page) request.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.LOG;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;

public class SourceViewModel$8 extends AbsCallback {
    public final SourceViewModel this$0;
    public final SourceBean val$homeSourceBean;
    public final long val$startedAt;

    public SourceViewModel$8(SourceViewModel owner, SourceBean homeSourceBean, long startedAt) {
        this.this$0 = owner;
        this.val$homeSourceBean = homeSourceBean;
        this.val$startedAt = startedAt;
    }

    public String convertResponse(okhttp3.Response response) {
        try {
            if (response.body() != null) {
                return response.body().string();
            }
            throw new IllegalStateException("网络请求错误，response body 为 null");
        } catch (Exception e) {
            LOG.i("echo-list: convertResponse error" + e.getMessage());
            throw e;
        }
    }

    public void onError(Response response) {
        super.onError(response);
        SourceViewModel.trace("list", this.val$homeSourceBean, "异常",
                "http=" + response.code() + " elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
        this.this$0.listResult.postValue(null);
    }

    public void onSuccess(Response response) {
        String body = (String) response.body();
        SourceViewModel.trace("list", this.val$homeSourceBean, "原始返回 categoryContent", body);
        this.this$0.json(this.this$0.listResult, body, this.val$homeSourceBean.getKey());
        SourceViewModel.trace("list", this.val$homeSourceBean, "解析完成",
                "elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
    }
}
