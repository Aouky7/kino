// B1a: spider homeVideoContent worker for getHomeRecList (20s timeout).
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.SourceBean;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class SourceViewModel$12 implements Runnable {
    public final SourceViewModel this$0;
    public final SourceBean val$sourceBean;
    public final SourceViewModel$HomeRecCallback val$callback;

    public SourceViewModel$12(SourceViewModel owner, SourceBean sourceBean,
                              SourceViewModel$HomeRecCallback callback) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$callback = callback;
    }

    public void run() {
        ExecutorService executor = Executors.newSingleThreadExecutor();
        Future future = executor.submit(new SourceViewModel$12$1(this));
        String body = null;
        try {
            try {
                body = (String) future.get(20L, TimeUnit.SECONDS);
            } catch (TimeoutException e) {
                e.printStackTrace();
                future.cancel(true);
            } catch (InterruptedException e) {
                e.printStackTrace();
            } catch (ExecutionException e) {
                e.printStackTrace();
            }
        } catch (RuntimeException e) {
            this.val$callback.done(null);
            try {
                executor.shutdown();
            } catch (Throwable shutdownFailure) {
                shutdownFailure.printStackTrace();
            }
            throw e;
        } catch (Error e) {
            this.val$callback.done(null);
            try {
                executor.shutdown();
            } catch (Throwable shutdownFailure) {
                shutdownFailure.printStackTrace();
            }
            throw e;
        }
        if (body != null) {
            AbsXml absXml = this.this$0.json(null, body, this.val$sourceBean.getKey());
            SourceViewModel.trace("home-rec", this.val$sourceBean, "解析结果",
                    SourceViewModel.summarizeXml(absXml));
            if (absXml != null && absXml.movie != null && absXml.movie.videoList != null) {
                this.val$callback.done(absXml.movie.videoList);
            } else {
                this.val$callback.done(null);
            }
        } else {
            this.val$callback.done(null);
        }
        try {
            executor.shutdown();
        } catch (Throwable e) {
            e.printStackTrace();
        }
    }
}
