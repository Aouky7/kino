package com.github.tvbox.osc.api;

/** Callback contract the host config/jar loads report through. */
public interface ApiConfig$LoadConfigCallback {

    void success();

    void error(String message);

    void notice(String message);
}
