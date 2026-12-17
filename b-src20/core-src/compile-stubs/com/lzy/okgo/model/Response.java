// Compile-only declaration; never include in a runtime artifact.
package com.lzy.okgo.model;

public class Response<T> {
    public T body() { throw new AssertionError("compile-only"); }
    public int code() { throw new AssertionError("compile-only"); }
}
