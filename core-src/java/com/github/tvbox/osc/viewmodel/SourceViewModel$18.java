// Source owner for the type-4 search dispatch that runs on the http prepare pool.
//
// The build compiles this class and splices every method body into the reference
// `SourceViewModel$18.smali`, keeping the frozen class shell, fields and
// annotations.
package com.github.tvbox.osc.viewmodel;

import androidx.lifecycle.MutableLiveData;
import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.OkGo;
import com.lzy.okgo.request.GetRequest;
import com.lzy.okgo.request.base.Request;

public class SourceViewModel$18 implements Runnable {

    final SourceViewModel this$0;

    final SourceBean val$sourceBean;

    final String val$requestTag;

    final String val$searchWd;

    final MutableLiveData val$result;

    final String val$searchToken;

    final long val$startedAt;

    public SourceViewModel$18(SourceViewModel owner, SourceBean sourceBean, String requestTag, String searchWd,
                              MutableLiveData result, String searchToken, long startedAt) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$requestTag = requestTag;
        this.val$searchWd = searchWd;
        this.val$result = result;
        this.val$searchToken = searchToken;
        this.val$startedAt = startedAt;
    }

    public void run() {
        String ext = val$sourceBean.getExt();
        String fixUrl = this$0.getFixUrlDirect(ext);
        Request request = OkGo.get(val$sourceBean.getApi());
        request = (GetRequest) request.tag(val$requestTag);
        request = (GetRequest) request.params("wd", val$searchWd, new boolean[0]);
        request = (GetRequest) request.params("ac", "detail", new boolean[0]);
        request = (GetRequest) request.params("quick", "false", new boolean[0]);
        if (fixUrl != null && !fixUrl.isEmpty()) {
            request.params("extend", fixUrl, new boolean[0]);
        }
        request.execute(new SourceViewModel$18$1(this));
    }
}
