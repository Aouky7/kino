// B1a: spider categoryContent worker for getList(SortData, page).
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.MovieSort$SortData;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.LOG;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class SourceViewModel$6 implements Runnable {
    public final SourceViewModel this$0;
    public final SourceBean val$homeSourceBean;
    public final int val$page;
    public final MovieSort$SortData val$sortData;
    public final long val$startedAt;

    public SourceViewModel$6(SourceViewModel owner, SourceBean homeSourceBean, MovieSort$SortData sortData,
                             int page, long startedAt) {
        this.this$0 = owner;
        this.val$homeSourceBean = homeSourceBean;
        this.val$sortData = sortData;
        this.val$page = page;
        this.val$startedAt = startedAt;
    }

    public void run() {
        ExecutorService executor = Executors.newSingleThreadExecutor();
        Future future = executor.submit(new SourceViewModel$6$1(this));
        String body = null;
        try {
            try {
                body = (String) future.get(this.val$homeSourceBean.getPlayTimeoutSeconds(), TimeUnit.SECONDS);
            } catch (ExecutionException e) {
                Throwable cause = e.getCause();
                StringBuilder detail = new StringBuilder("echo--getList-error--");
                detail.append(this.val$homeSourceBean.getKey()).append("--")
                        .append(e.getClass().getSimpleName()).append("--");
                if (cause != null) {
                    detail.append(cause.getClass().getSimpleName()).append(":")
                            .append(cause.getMessage());
                } else {
                    detail.append(e.getMessage());
                }
                LOG.i(detail.toString());
                e.printStackTrace();
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } catch (TimeoutException e) {
                LOG.i("echo--getList-timeout--" + this.val$homeSourceBean.getKey());
                e.printStackTrace();
                future.cancel(true);
            } finally {
                executor.shutdownNow();
            }
        } finally {
            if (!Thread.currentThread().isInterrupted()) {
                if (body != null) {
                    SourceViewModel.trace("list", this.val$homeSourceBean, "原始返回 categoryContent", body);
                    this.this$0.json(this.this$0.listResult, body, this.val$homeSourceBean.getKey());
                    SourceViewModel.trace("list", this.val$homeSourceBean, "解析完成",
                            "elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
                } else {
                    this.this$0.listResult.postValue(null);
                }
            }
        }
    }
}
