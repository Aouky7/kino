// B2: spider detailContent callable used by the getDetail worker.
package com.github.tvbox.osc.viewmodel;

import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.util.LOG;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Callable;

public class SourceViewModel$14$1 implements Callable<String> {
    public final SourceViewModel$14 this$1;

    public SourceViewModel$14$1(SourceViewModel$14 owner) {
        this.this$1 = owner;
    }

    public String call() {
        Spider spider = ApiConfig.get().getCSP(this.this$1.val$sourceBean);
        List ids = new ArrayList();
        ids.add(this.this$1.val$id);
        try {
            SourceViewModel.trace("detail", this.this$1.val$sourceBean, "\u8bf7\u6c42 detailContent",
                    "ids=" + this.this$1.val$id);
            return spider.detailContent(ids);
        } catch (Exception e) {
            LOG.i("echo--getDetail--error: " + e.getMessage());
            return "";
        }
    }
}