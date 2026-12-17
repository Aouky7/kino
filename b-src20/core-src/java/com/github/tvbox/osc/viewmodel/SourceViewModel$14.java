// B2: spider detailContent worker for getDetail (6s / 25s / 30s timeouts).
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.LOG;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class SourceViewModel$14 implements Runnable {
    public final SourceViewModel this$0;
    public final boolean val$fallback;
    public final String val$id;
    public final SourceBean val$sourceBean;

    public SourceViewModel$14(SourceViewModel owner, SourceBean sourceBean, String id, boolean fallback) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$id = id;
        this.val$fallback = fallback;
    }

    public void run() {
        ExecutorService executor = Executors.newSingleThreadExecutor();
        Future future = executor.submit(new SourceViewModel$14$1(this));
        String body = null;
        try {
            try {
                long timeout;
                if (this.val$fallback) {
                    timeout = 6L;
                } else if (!this.this$0.resolvePushDetails && this.val$sourceBean.isPush()) {
                    timeout = 25L;
                } else {
                    timeout = 30L;
                }
                body = (String) future.get(timeout, TimeUnit.SECONDS);
                SourceViewModel.trace("detail", this.val$sourceBean, "\u539f\u59cb\u8fd4\u56de detailContent", body);
            } catch (TimeoutException e) {
                LOG.i("echo--getDetail--timeout");
                future.cancel(true);
            }
        } catch (Exception e) {
            LOG.i("echo--getDetail--error: " + e.getMessage());
        } catch (Throwable failure) {
            this.this$0.postDetailResponse(body, this.val$sourceBean, this.val$id, false);
            executor.shutdown();
            throw failure;
        }
        this.this$0.postDetailResponse(body, this.val$sourceBean, this.val$id, false);
        executor.shutdown();
    }
}