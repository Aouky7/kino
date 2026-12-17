// B1a: spider categoryContent callable used by the spider getList worker.
package com.github.tvbox.osc.viewmodel;

import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.api.ApiConfig;
import java.util.concurrent.Callable;

public class SourceViewModel$6$1 implements Callable<String> {
    public final SourceViewModel$6 this$1;

    public SourceViewModel$6$1(SourceViewModel$6 owner) {
        this.this$1 = owner;
    }

    public String call() {
        Spider spider = ApiConfig.get().getCSP(this.this$1.val$homeSourceBean);
        return spider.categoryContent(this.this$1.val$sortData.id, this.this$1.val$page + "",
                true, this.this$1.val$sortData.filterSelect);
    }
}
