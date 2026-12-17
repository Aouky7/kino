package com.lzy.okgo;

import com.lzy.okgo.request.GetRequest;
import core.sourcelist.fixture.ListBridge;

public class OkGo {
    private static final OkGo INSTANCE = new OkGo();
    public static OkGo getInstance() { return INSTANCE; }

    public static GetRequest get(String url) {
        ListBridge.request("GET:" + url);
        return new GetRequest(url);
    }

    public void cancelTag(Object tag) {
        ListBridge.request("cancelTag:" + String.valueOf(tag));
    }
}
