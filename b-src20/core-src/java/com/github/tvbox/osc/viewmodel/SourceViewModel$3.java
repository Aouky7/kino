// B1a: OkGo callback for the type 0/1 getSort request.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsSortXml;
import com.github.tvbox.osc.bean.Movie$Video;
import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;

public class SourceViewModel$3 extends AbsCallback {
    public final SourceViewModel this$0;
    public final SourceBean val$sourceBean;
    public final String val$sourceKey;
    public final long val$startedAt;
    public final int val$type;

    public SourceViewModel$3(SourceViewModel owner, int type, SourceBean sourceBean, long startedAt, String sourceKey) {
        this.this$0 = owner;
        this.val$type = type;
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
        AbsSortXml sortXml;
        if (this.val$type == 0) {
            String body = (String) response.body();
            SourceViewModel.trace("sort", this.val$sourceBean, "原始返回 homeContent", body);
            sortXml = this.this$0.sortXml(this.this$0.sortResult, body);
        } else if (this.val$type == 1) {
            String body = (String) response.body();
            SourceViewModel.trace("sort", this.val$sourceBean, "原始返回 homeContent", body);
            sortXml = this.this$0.sortJson(this.this$0.sortResult, body);
        } else {
            sortXml = null;
        }
        SourceViewModel.trace("sort", this.val$sourceBean, "解析结果",
                SourceViewModel.summarizeSort(sortXml) + " elapsedMs="
                        + (System.currentTimeMillis() - this.val$startedAt));
        SourceViewModel.attachSortSource(this.val$sourceKey, sortXml);
        if (sortXml != null && (Integer) Hawk.get("home_rec", 1) == 1 && sortXml.list != null
                && sortXml.list.videoList != null && sortXml.list.videoList.size() > 0) {
            ArrayList ids = new ArrayList();
            for (Movie$Video video : sortXml.list.videoList) {
                ids.add(video.id);
            }
            this.this$0.getHomeRecList(this.val$sourceBean, ids, new SourceViewModel$3$1(this, sortXml));
            return;
        }
        this.this$0.postSortResult(this.val$sourceKey, sortXml);
        SourceViewModel.cacheSort(this.val$sourceKey, sortXml);
    }
}
