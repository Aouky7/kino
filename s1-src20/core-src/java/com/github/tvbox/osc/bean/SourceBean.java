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
    public ArrayList getCategories() { return categories; }
    public String getCategory() { return safeString(category); }
    public String getClickSelector() { return safeString(clickSelector); }
    public String getExt() { return safeString(ext); }
    public String getGenre() { return safeString(genre); }
    public String getHeader() { return safeString(header); }
    public int getHide() { return hide; }
    public int getIndexs() { return indexs; }
    public String getJar() { return safeString(jar); }
    public String getKey() { return safeString(key); }
    public String getName() { return safeString(name); }
    public int getPlayTimeoutSeconds() {
        return timeout <= 0 ? 15 : Math.max(5, Math.min(60, timeout));
    }
    public String getPlayerUrl() { return safeString(playerUrl); }
    public String getStyle() { return safeString(style); }
    public int getType() { return type; }
    // build.20: nodejs push sources under /spider/ are push sources as well.
    public boolean isPush() {
        return push == 1 || "push_agent".equals(getKey())
                || (getApi().startsWith("/spider/")
                    && ("nodejs_push".equals(getKey()) || "nodejs_push_agent".equals(getKey())));
    }
    public boolean isSearchable() { return searchable != 0; }
    public final String safeString(String value) { return value == null ? "" : value; }
    public void setApi(String value) { api = safeString(value); }
    public void setCategories(ArrayList value) { categories = value; }
    public void setCategory(String value) { category = safeString(value); }
    public void setChangeable(int value) { changeable = value; }
    public void setClickSelector(String value) { clickSelector = safeString(value); }
    public void setExt(String value) { ext = safeString(value); }
    public void setFilterable(int value) { filterable = value; }
    public void setGenre(String value) { genre = safeString(value); }
    public void setHeader(String value) { header = safeString(value); }
    public void setHide(int value) { hide = value; }
    public void setIndexs(int value) { indexs = value; }
    public void setJar(String value) { jar = safeString(value); }
    public void setKey(String value) { key = safeString(value); }
    public void setName(String value) { name = safeString(value); }
    public void setPlayerType(int value) { playerType = value; }
    public void setPlayerUrl(String value) { playerUrl = safeString(value); }
    public void setPush(int value) { push = value; }
    public void setQuickSearch(int value) { quickSearch = value; }
    public void setSearchable(int value) { searchable = value; }
    public void setStyle(String value) { style = safeString(value); }
    public void setTimeout(int value) { timeout = value; }
    public void setType(int value) { type = value; }
}
