// B1a: spider homeContent callable used by the getSort worker.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.api.ApiConfig;
import java.util.concurrent.Callable;

public class SourceViewModel$2$1 implements Callable<String> {
    public final SourceViewModel$2 this$1;

    public SourceViewModel$2$1(SourceViewModel$2 owner) {
        this.this$1 = owner;
    }

    public String call() {
        String body = ApiConfig.get().getCSP(this.this$1.val$sourceBean).homeContent(true);
        SourceViewModel.trace("sort", this.this$1.val$sourceBean, "原始返回 homeContent", body);
        return body;
    }
}
