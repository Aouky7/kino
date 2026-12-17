package com.github.tvbox.osc.cache;

import java.io.Serializable;

public class VodRecord implements Serializable {
    private int id;
    public String apiUrl;
    public String dataJson;
    public String sourceKey;
    public long updateTime;
    public String vodId;

    public VodRecord() {}

    public int getId() {
        return id;
    }

    public void setId(int id) {
        this.id = id;
    }
}
