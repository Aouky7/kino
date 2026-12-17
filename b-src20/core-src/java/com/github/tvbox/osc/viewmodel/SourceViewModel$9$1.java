// B1a: spider categoryContent callable used by the spider getList(String, String, int, Map) worker.
package com.github.tvbox.osc.viewmodel;

import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.api.ApiConfig;
import java.util.concurrent.Callable;

public class SourceViewModel$9$1 implements Callable<String> {
    public final SourceViewModel$9 this$1;

    public SourceViewModel$9$1(SourceViewModel$9 owner) {
        this.this$1 = owner;
    }

    public String call() {
        Spider spider = ApiConfig.get().getCSP(this.this$1.val$sourceBean);
        return spider.categoryContent(this.this$1.val$id, String.valueOf(this.this$1.val$pg),
                true, this.this$1.val$extendParams);
    }
}
