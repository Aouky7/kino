package com.github.tvbox.osc.cache;

import java.io.Serializable;

public class VodCollect implements Serializable {
    private int id;
    public String name;
    public String pic;
    public String sourceKey;
    public long updateTime;
    public String vodId;

    public VodCollect() {}

    public int getId() {
        return id;
    }

    public void setId(int id) {
        this.id = id;
    }
}
