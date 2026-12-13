package com.lzy.okgo;

import com.lzy.okgo.request.GetRequest;
import core.search.fixture.SearchBridge;

public class OkGo {
    private static final OkGo INSTANCE = new OkGo();
    public static OkGo getInstance() { return INSTANCE; }

    public static GetRequest get(String url) {
        SearchBridge.request("GET:" + url);
        return new GetRequest(url);
    }

    public static void cancelTag(Object tag) {
        SearchBridge.request("cancelTag:" + String.valueOf(tag));
    }
}
