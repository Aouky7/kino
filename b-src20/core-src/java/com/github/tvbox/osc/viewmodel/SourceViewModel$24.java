// B3: extend (source config) loader used by getFixUrl's bounded wait.
package com.github.tvbox.osc.viewmodel;

import com.github.catvod.net.OkHttp;
import com.github.tvbox.osc.util.FileUtils;
import java.util.concurrent.Callable;

public class SourceViewModel$24 implements Callable<String> {
    public final SourceViewModel this$0;
    public final String val$extend;
    public final String val$key;

    public SourceViewModel$24(SourceViewModel owner, String extend, String key) {
        this.this$0 = owner;
        this.val$extend = extend;
        this.val$key = key;
    }

    public String call() {
        String extend = this.val$extend;
        boolean local = extend.startsWith("http://127.0.0.1");
        String url = this.val$extend;
        if (local) {
            String path = url.replaceAll("^http.+/file/", FileUtils.getRootPath() + "/")
                    .replaceAll("localhost/", "/");
            String content = this.this$0.tryMinifyJson(FileUtils.readFileToString(path, "UTF-8"));
            SourceViewModel.extendCache.putIfAbsent(this.val$key, content);
            return content;
        }
        if (url.startsWith("http")) {
            String body = OkHttp.string(url, null);
            if (!body.isEmpty()) {
                body = this.this$0.tryMinifyJson(body);
                if (body.length() > 2500) {
                    body = this.val$extend;
                }
                SourceViewModel.extendCache.putIfAbsent(this.val$key, body);
            }
            return body;
        }
        return url;
    }
}
