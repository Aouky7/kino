package com.lzy.okgo.model;

public class Response<T> {
    private final T body;
    private final int code;
    private final String message;
    private final Throwable throwable;

    public Response(T body, int code, String message, Throwable throwable) {
        this.body = body;
        this.code = code;
        this.message = message;
        this.throwable = throwable;
    }

    public T body() { return body; }
    public int code() { return code; }
    public String message() { return message; }
    public Throwable getException() { return throwable; }
    public boolean isSuccessful() { return throwable == null && code >= 200 && code < 300; }
}
