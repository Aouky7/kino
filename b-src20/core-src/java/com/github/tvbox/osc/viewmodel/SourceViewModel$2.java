// B1a: spider homeContent worker for getSort (30s timeout, home recommendation merge).
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsSortXml;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.LOG;
import com.orhanobut.hawk.Hawk;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class SourceViewModel$2 implements Runnable {
    public final SourceViewModel this$0;
    public final SourceBean val$sourceBean;
    public final String val$sourceKey;
    public final long val$startedAt;

    public SourceViewModel$2(SourceViewModel owner, SourceBean sourceBean, long startedAt, String sourceKey) {
        this.this$0 = owner;
        this.val$sourceBean = sourceBean;
        this.val$startedAt = startedAt;
        this.val$sourceKey = sourceKey;
    }

    public void run() {
        ExecutorService executor = Executors.newSingleThreadExecutor();
        Future future = executor.submit(new SourceViewModel$2$1(this));
        String body = null;
        try {
            try {
                body = (String) future.get(30L, TimeUnit.SECONDS);
            } catch (ExecutionException e) {
                Throwable cause = e.getCause();
                StringBuilder detail = new StringBuilder("echo--getSort-error--");
                detail.append(this.val$sourceBean.getKey()).append("--")
                        .append(e.getClass().getSimpleName()).append("--");
                if (cause != null) {
                    detail.append(cause.getClass().getSimpleName()).append(":")
                            .append(cause.getMessage());
                } else {
                    detail.append(e.getMessage());
                }
                LOG.i(detail.toString());
                e.printStackTrace();
            } catch (TimeoutException e) {
                LOG.i("echo--getSort-timeout--" + this.val$sourceBean.getKey());
                e.printStackTrace();
                future.cancel(true);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } finally {
                if (!Thread.currentThread().isInterrupted()) {
                    if (body != null) {
                        AbsSortXml sortXml = this.this$0.sortJson(this.this$0.sortResult, body);
                        SourceViewModel.trace("sort", this.val$sourceBean, "解析结果",
                                SourceViewModel.summarizeSort(sortXml) + " elapsedMs="
                                        + (System.currentTimeMillis() - this.val$startedAt));
                        SourceViewModel.attachSortSource(this.val$sourceKey, sortXml);
                        if (sortXml != null && (Integer) Hawk.get("home_rec", 1) == 1) {
                            AbsXml absXml = this.this$0.json(null, body, this.val$sourceBean.getKey());
                            if (absXml != null && absXml.movie != null && absXml.movie.videoList != null
                                    && absXml.movie.videoList.size() > 0) {
                                sortXml.videoList = absXml.movie.videoList;
                                this.this$0.postSortResult(this.val$sourceKey, sortXml);
                                SourceViewModel.cacheSort(this.val$sourceKey, sortXml);
                            } else {
                                this.this$0.getHomeRecList(this.val$sourceBean, null,
                                        new SourceViewModel$2$2(this, sortXml));
                            }
                        } else {
                            this.this$0.postSortResult(this.val$sourceKey, sortXml);
                            SourceViewModel.cacheSort(this.val$sourceKey, sortXml);
                        }
                    } else {
                        SourceViewModel.trace("sort", this.val$sourceBean, "结束",
                                "result=null elapsedMs=" + (System.currentTimeMillis() - this.val$startedAt));
                        this.this$0.postSortResult(this.val$sourceKey, null);
                    }
                }
            }
        } finally {
            try {
                executor.shutdownNow();
            } catch (Throwable e) {
                e.printStackTrace();
            }
        }
    }
}
