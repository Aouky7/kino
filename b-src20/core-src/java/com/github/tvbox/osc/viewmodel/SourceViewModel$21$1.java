// B3: spider playerContent callable used by the getPlay worker.
package com.github.tvbox.osc.viewmodel;

import android.text.TextUtils;
import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.util.LOG;
import java.util.concurrent.Callable;

public class SourceViewModel$21$1 implements Callable<String> {
    public final SourceViewModel$21 this$1;

    public SourceViewModel$21$1(SourceViewModel$21 owner) {
        this.this$1 = owner;
    }

    public String call() {
        Spider spider = ApiConfig.get().getCSP(this.this$1.val$sourceBean);
        if (TextUtils.isEmpty(this.this$1.val$requestUrl)) {
            return "";
        }
        try {
            SourceViewModel.trace("play", this.this$1.val$sourceBean, "\u8bf7\u6c42 playerContent",
                    "flag=" + this.this$1.val$playFlag + " url=" + this.this$1.val$requestUrl);
            return spider.playerContent(this.this$1.val$playFlag, this.this$1.val$requestUrl,
                    ApiConfig.get().getVipParseFlags());
        } catch (Exception failure) {
            LOG.i("echo--getPlay--error: " + failure.getMessage());
            return "";
        }
    }
}
