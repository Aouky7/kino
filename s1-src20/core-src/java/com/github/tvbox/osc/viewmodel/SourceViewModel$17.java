// Source owner for the search callback that OkGo invokes for type 0/1 sources.
//
// The build compiles this class and splices every method body into the reference
// `SourceViewModel$17.smali`, keeping the frozen class shell, fields and
// annotations. The class is a named top-level class so javac emits the same
// binary name as the shipped anonymous class.
package com.github.tvbox.osc.viewmodel;

import androidx.lifecycle.MutableLiveData;
import com.github.tvbox.osc.bean.SourceBean;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;

public class SourceViewModel$17 extends AbsCallback {

    final SourceViewModel this$0;

    final int val$type;

    final SourceBean val$sourceBean;

    final MutableLiveData val$result;

    final String val$searchToken;

    final long val$startedAt;

    public SourceViewModel$17(SourceViewModel owner, int type, SourceBean sourceBean,
                              MutableLiveData result, String searchToken, long startedAt) {
        this.this$0 = owner;
        this.val$type = type;
        this.val$sourceBean = sourceBean;
        this.val$result = result;
        this.val$searchToken = searchToken;
        this.val$startedAt = startedAt;
    }

    public String convertResponse(okhttp3.Response response) {
        if (response.body() != null) {
            return response.body().string();
        }
        okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("\u7f51\u7edc\u8bf7\u6c42\u9519\u8bef");
        return null;
    }

    public void onSuccess(Response response) {
        String body = (String) response.body();
        SourceViewModel.trace("search", val$sourceBean, "\u539f\u59cb\u8fd4\u56de searchContent", body);
        if (val$type == 0) {
            this$0.xml(val$result, body, val$sourceBean.getKey(), val$searchToken);
        } else {
            this$0.json(val$result, body, val$sourceBean.getKey(), val$searchToken);
        }
        SourceViewModel.trace("search", val$sourceBean, "\u89e3\u6790\u5b8c\u6210",
                "elapsedMs=" + (System.currentTimeMillis() - val$startedAt));
    }

    public void onError(Response response) {
        super.onError(response);
        SourceViewModel.trace("search", val$sourceBean, "\u5f02\u5e38",
                "http=" + response.code() + " elapsedMs=" + (System.currentTimeMillis() - val$startedAt));
        this$0.postEmptySearchResult(val$result, val$sourceBean.getKey(), val$searchToken);
    }
}
