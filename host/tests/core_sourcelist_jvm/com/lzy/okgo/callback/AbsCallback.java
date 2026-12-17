package com.lzy.okgo.callback;

import com.lzy.okgo.model.Response;

public abstract class AbsCallback<T> implements Callback {
    public abstract T convertResponse(okhttp3.Response response) throws Throwable;
    public void onSuccess(Response<T> response) { }
    public void onError(Response<T> response) { }
    public void onStart() { }
    public void onFinish() { }
    public void onCacheSuccess(Response<T> response) { }
}
