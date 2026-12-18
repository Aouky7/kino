// B3: main-thread delivery of a getPlay result, dropped when it is stale.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.util.LOG;
import org.json.JSONObject;

public class SourceViewModel$23 implements Runnable {
    public final SourceViewModel this$0;
    public final int val$requestSeq;
    public final JSONObject val$result;

    public SourceViewModel$23(SourceViewModel owner, int requestSeq, JSONObject result) {
        this.this$0 = owner;
        this.val$requestSeq = requestSeq;
        this.val$result = result;
    }

    public void run() {
        if (this.val$requestSeq != this.this$0.playRequestSeq.get()) {
            LOG.i("echo--getPlay--ignore stale result");
            return;
        }
        this.this$0.playResult.setValue(this.val$result);
    }
}
