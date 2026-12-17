// B1a: okhttp callback for the type 4 getSort request with a long ext (RemoteTVBox).
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsSortXml;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.SourceBean;
import com.orhanobut.hawk.Hawk;
import java.io.IOException;
import okhttp3.Call;
import okhttp3.Response;

public class SourceViewModel$5 implements okhttp3.Callback {
    public final SourceViewModel this$0;
    public final SourceBean val$sourceBean;
    public final String val$sourceKey;

    public SourceViewModel$5(SourceViewModel owner, String sourceKey, SourceBean sourceBean) {
        this.this$0 = owner;
        this.val$sourceKey = sourceKey;
        this.val$sourceBean = sourceBean;
    }

    public void onFailure(Call call, IOException e) {
        this.this$0.postSortResult(this.val$sourceKey, null);
    }

    public void onResponse(Call call, Response response) {
        String body = response.body().string();
        AbsSortXml sortXml = this.this$0.sortJson(this.this$0.sortResult, body);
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
    }
}
