package com.github.tvbox.osc.bean;

/** Test double of the source descriptor: only the key read by the source-blocking seam. */
public final class SourceBean {

    private final String key;
    private final int hide;

    public SourceBean(String key, int hide) {
        this.key = key;
        this.hide = hide;
    }

    public String getKey() {
        return key;
    }

    public int getHide() {
        return hide;
    }
}
