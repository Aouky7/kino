package com.github.tvbox.osc.bean;

/** Desk-JVM port of the shipped source descriptor: key, display name and the searchable flag. */
public class SourceBean {
    public final String key;
    public final String name;
    public final boolean searchable;

    public SourceBean(String key, String name, boolean searchable) {
        this.key = key;
        this.name = name;
        this.searchable = searchable;
    }

    public String getKey() {
        return key;
    }

    public String getName() {
        return name;
    }

    public boolean isSearchable() {
        return searchable;
    }

    @Override
    public String toString() {
        return key + "/" + name + "/" + searchable;
    }
}
