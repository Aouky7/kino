// B1a: OkGo callback for the type 4 getSort request (short ext).
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsSortXml;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;
import com.orhanobut.hawk.Hawk;

public class SourceViewModel$4 extends AbsCallback {
    public final SourceViewModel this$0;
    public final SourceBean val$sourceBean;
    public final String val$sourceKey;
    public final long val$startedAt;

    public SourceViewModel$4(SourceViewModel owner, SourceBean sourceBean, long startedAt, String sourceKey) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$startedAt = startedAt;
        this.val$sourceKey = sourceKey;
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
        SourceViewModel.trace("sort", this.val$sourceBean, "异常",
                "http=" + response.code() + " elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
        this.this$0.postSortResult(this.val$sourceKey, null);
    }

    public void onSuccess(Response response) {
        String body = (String) response.body();
        SourceViewModel.trace("sort", this.val$sourceBean, "原始返回 homeContent", body);
        if (body != null) {
            AbsSortXml sortXml = this.this$0.sortJson(this.this$0.sortResult, body);
            SourceViewModel.trace("sort", this.val$sourceBean, "解析结果",
                    SourceViewModel.summarizeSort(sortXml) + " elapsedMs="
                            + (System.currentTimeMillis() - this.val$startedAt));
            SourceViewModel.attachSortSource(this.val$sourceKey, sortXml);
            if (sortXml != null && (Integer) Hawk.get("home_rec", 1) == 1) {
                AbsXml absXml = this.this$0.json(null, body, this.val$sourceBean.getKey());
                if (absXml != null && absXml.movie != null && absXml.movie.videoList != null
                        && absXml.movie.videoList.size() > 0) {
                    sortXml.videoList = absXml.movie.videoList;
                }
            }
            this.this$0.postSortResult(this.val$sourceKey, sortXml);
            SourceViewModel.cacheSort(this.val$sourceKey, sortXml);
            return;
        }
        this.this$0.postSortResult(this.val$sourceKey, null);
    }
}
