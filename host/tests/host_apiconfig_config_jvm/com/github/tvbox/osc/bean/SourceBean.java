// B5a harness double: mirrors the shipped SourceBean (Core S1 takeover) semantics.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class SourceBean {
    public String api;
    public ArrayList categories;
    public String category;
    public int changeable;
    public String clickSelector;
    public String ext;
    public int filterable;
    public String genre;
    public String header;
    public int hide;
    public int indexs;
    public String jar;
    public String key;
    public String name;
    public int playerType;
    public String playerUrl;
    public int push;
    public int quickSearch;
    public int searchable;
    public String style;
    public int timeout;
    public int type;

    public SourceBean() {
        changeable = 1;
        categories = null;
    }

    public String getApi() { return safeString(api); }
    public String getKey() { return safeString(key); }
    public String getName() { return safeString(name); }
    public int getType() { return type; }
    public boolean isPush() {
        return push == 1 || "push_agent".equals(getKey())
                || (getApi().startsWith("/spider/")
                    && ("nodejs_push".equals(getKey()) || "nodejs_push_agent".equals(getKey())));
    }
    public final String safeString(String value) { return value == null ? "" : value; }
    public void setApi(String value) { api = safeString(value); }
    public void setKey(String value) { key = safeString(value); }
    public void setName(String value) { name = safeString(value); }
    public void setPlayerType(int value) { playerType = value; }
    public void setPush(int value) { push = value; }
    public void setType(int value) { type = value; }
}
