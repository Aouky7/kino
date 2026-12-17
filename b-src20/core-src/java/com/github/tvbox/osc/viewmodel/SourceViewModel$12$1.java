// B1a: spider homeVideoContent callable used by the getHomeRecList worker.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.api.ApiConfig;
import java.util.concurrent.Callable;

public class SourceViewModel$12$1 implements Callable<String> {
    public final SourceViewModel$12 this$1;

    public SourceViewModel$12$1(SourceViewModel$12 owner) {
        this.this$1 = owner;
    }

    public String call() {
        String body = ApiConfig.get().getCSP(this.this$1.val$sourceBean).homeVideoContent();
        SourceViewModel.trace("home-rec", this.this$1.val$sourceBean, "原始返回 homeVideoContent", body);
        return body;
    }
}
