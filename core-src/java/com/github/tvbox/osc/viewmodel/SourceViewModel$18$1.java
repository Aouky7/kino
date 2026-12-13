// Source owner for the type-4 search callback created inside `SourceViewModel$18.run`.
//
// The build compiles this class and splices every method body into the reference
// `SourceViewModel$18$1.smali`, keeping the frozen class shell, fields and
// annotations.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.util.LOG;
import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.model.Response;

public class SourceViewModel$18$1 extends AbsCallback {

    final SourceViewModel$18 this$1;

    public SourceViewModel$18$1(SourceViewModel$18 owner) {
        this.this$1 = owner;
    }

    public String convertResponse(okhttp3.Response response) {
        if (response.body() != null) {
            return response.body().string();
        }
        LOG.i("echo-t4 search-\u7f51\u7edc\u8bf7\u6c42\u9519\u8bef");
        okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("\u7f51\u7edc\u8bf7\u6c42\u9519\u8bef");
        return null;
    }

    public void onSuccess(Response response) {
        String body = (String) response.body();
        SourceViewModel.trace("search", this$1.val$sourceBean, "\u539f\u59cb\u8fd4\u56de searchContent", body);
        this$1.this$0.json(this$1.val$result, body, this$1.val$sourceBean.getKey(), this$1.val$searchToken);
        SourceViewModel.trace("search", this$1.val$sourceBean, "\u89e3\u6790\u5b8c\u6210",
                "elapsedMs=" + (System.currentTimeMillis() - this$1.val$startedAt));
    }

    public void onError(Response response) {
        LOG.i("echo-t4 search-onError");
        SourceViewModel.trace("search", this$1.val$sourceBean, "\u5f02\u5e38",
                "http=" + response.code() + " elapsedMs=" + (System.currentTimeMillis() - this$1.val$startedAt));
        super.onError(response);
        this$1.this$0.postEmptySearchResult(this$1.val$result, this$1.val$sourceBean.getKey(),
                this$1.val$searchToken);
    }
}
