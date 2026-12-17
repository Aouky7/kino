// B1a: OkGo callback for the getHomeRecList HTTP request.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;

public class SourceViewModel$13 extends AbsCallback {
    public final SourceViewModel this$0;
    public final SourceBean val$sourceBean;
    public final SourceViewModel$HomeRecCallback val$callback;

    public SourceViewModel$13(SourceViewModel owner, SourceBean sourceBean,
                              SourceViewModel$HomeRecCallback callback) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$callback = callback;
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
        this.val$callback.done(null);
    }

    public void onSuccess(Response response) {
        AbsXml absXml;
        String body = (String) response.body();
        if (this.val$sourceBean.getType() == 0) {
            SourceViewModel.trace("home-rec", this.val$sourceBean, "原始返回 homeVideoContent", body);
            absXml = this.this$0.xml(null, body, this.val$sourceBean.getKey());
        } else {
            SourceViewModel.trace("home-rec", this.val$sourceBean, "原始返回 homeVideoContent", body);
            absXml = this.this$0.json(null, body, this.val$sourceBean.getKey());
        }
        SourceViewModel.trace("home-rec", this.val$sourceBean, "解析结果",
                SourceViewModel.summarizeXml(absXml));
        if (absXml != null && absXml.movie != null && absXml.movie.videoList != null) {
            this.val$callback.done(absXml.movie.videoList);
        } else {
            this.val$callback.done(null);
        }
    }
}
