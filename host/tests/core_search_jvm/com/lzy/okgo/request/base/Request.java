package com.lzy.okgo.request.base;

import com.lzy.okgo.callback.AbsCallback;
import com.lzy.okgo.callback.Callback;
import com.lzy.okgo.model.Response;
import core.search.fixture.SearchBridge;
import java.util.Map;

public class Request<T extends Request> {
    private final String url;
    private Object tag;

    public Request(String url) { this.url = url; }

    public T params(String key, String value, boolean... replace) {
        SearchBridge.request("params:" + key + "=" + value);
        return (T) this;
    }

    public T params(String key, int value, boolean... replace) {
        SearchBridge.request("params:" + key + "=" + value);
        return (T) this;
    }

    public T params(Map<String, String> params, boolean... replace) {
        if (params != null) {
            for (Map.Entry<String, String> entry : params.entrySet()) {
                SearchBridge.request("params:" + entry.getKey() + "=" + entry.getValue());
            }
        }
        return (T) this;
    }

    public T tag(Object tag) {
        this.tag = tag;
        SearchBridge.request("tag:" + String.valueOf(tag));
        return (T) this;
    }

    public void execute(Callback callback) {
        SearchBridge.request("execute:" + url);
        AbsCallback target = (AbsCallback) callback;
        // OkGo only converts the body for a successful response; otherwise the callback sees onError.
        if (SearchBridge.httpThrows || SearchBridge.httpCode >= 400) {
            target.onError(new Response<Object>(null, SearchBridge.httpCode, "fixture-error", null));
            return;
        }
        try {
            okhttp3.Response raw = new okhttp3.Response(SearchBridge.httpBody);
            Object converted = target.convertResponse(raw);
            target.onSuccess(new Response<Object>(converted, SearchBridge.httpCode, "OK", null));
        } catch (Throwable failure) {
            target.onError(new Response<Object>(null, SearchBridge.httpCode, "fixture-error", failure));
        }
    }

    public okhttp3.Response execute() { return new okhttp3.Response(SearchBridge.httpBody); }
}
