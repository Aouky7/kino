// B1a: spider categoryContent worker for getList(String, String, int, Map).
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.SourceBean;
import java.util.HashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

public class SourceViewModel$9 implements Runnable {
    public final SourceViewModel this$0;
    public final HashMap val$extendParams;
    public final String val$id;
    public final int val$pg;
    public final SourceBean val$sourceBean;
    public final long val$startedAt;

    public SourceViewModel$9(SourceViewModel owner, SourceBean sourceBean, String id, int pg,
                             HashMap extendParams, long startedAt) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$id = id;
        this.val$pg = pg;
        this.val$extendParams = extendParams;
        this.val$startedAt = startedAt;
    }

    public void run() {
        ExecutorService executor = Executors.newSingleThreadExecutor();
        Future future = executor.submit(new SourceViewModel$9$1(this));
        String body = null;
        try {
            body = (String) future.get(this.val$sourceBean.getPlayTimeoutSeconds(), TimeUnit.SECONDS);
        } catch (Throwable t) {
            future.cancel(true);
            executor.shutdown();
            this.this$0.listResult.postValue(null);
            return;
        }
        executor.shutdown();
        if (body != null) {
            SourceViewModel.trace("list", this.val$sourceBean, "原始返回 categoryContent", body);
            this.this$0.json(this.this$0.listResult, body, this.val$sourceBean.getKey());
            SourceViewModel.trace("list", this.val$sourceBean, "解析完成",
                    "elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
            return;
        }
        this.this$0.listResult.postValue(null);
    }
}
