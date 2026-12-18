// B4: host ApiConfig source management (16 methods).
//
// The build compiles this file and splices only the members listed in
// b_host20.B4_METHODS into the reference Smali; every other ApiConfig member,
// field and annotation stays byte-identical.  Bodies that throw AssertionError
// are compile-only stubs for methods the batch calls but does not take over.
package com.github.tvbox.osc.api;

import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import java.util.ConcurrentModificationException;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class ApiConfig {
    public static ApiConfig instance;
    public String TempKey;
    public final ExecutorService configLoadExecutor;
    public String currentLivePyKey;
    public String currentPlaySourceKey;
    public String currentPyKey;
    public String danmaku;
    public final ExecutorService danmuSearchExecutor;
    public final SourceBean emptyHome;
    public final Gson gson;
    public final ExecutorService jarLoadExecutor;
    public final List liveChannelGroupList;
    public final List liveSettingGroupList;
    public final LinkedHashMap liveSiteMap;
    public String liveSpider;
    public String loadedLiveConfigUrl;
    public String logo;
    public SourceBean mHomeSource;
    public final Handler mainHandler;
    public final List parseBeanList;
    public List searchSourceBeanList;
    public final LinkedHashMap sourceBeanList;
    public String spider;
    public final String userAgent;
    public String wallpaper;
    public final Set warmedSearchSpiderKeys;

    static { }

    public ApiConfig() {
        this.spider = null;
        this.currentPyKey = "";
        this.currentLivePyKey = "";
        this.currentPlaySourceKey = "";
        this.loadedLiveConfigUrl = "";
        this.wallpaper = "";
        this.logo = "";
        this.danmaku = "";
        this.emptyHome = new SourceBean();
        this.mainHandler = new Handler(Looper.getMainLooper());
        this.configLoadExecutor = Executors.newSingleThreadExecutor();
        this.jarLoadExecutor = Executors.newSingleThreadExecutor();
        this.danmuSearchExecutor = Executors.newSingleThreadExecutor();
        this.warmedSearchSpiderKeys = new HashSet();
        this.userAgent = "okhttp/3.15";
        this.TempKey = null;
        this.liveSpider = "";
        this.liveSiteMap = new LinkedHashMap();
        this.liveSettingGroupList = new ArrayList();
        clearLoader();
        this.sourceBeanList = new LinkedHashMap();
        this.liveChannelGroupList = new ArrayList();
        this.parseBeanList = new ArrayList();
        this.searchSourceBeanList = new ArrayList();
        this.gson = new Gson();
        Hawk.put("live_group_list", new JsonArray());
        loadDefaultConfig();
    }

    public static ApiConfig get() {
        if (instance == null) {
            synchronized (ApiConfig.class) {
                if (instance == null) {
                    instance = new ApiConfig();
                }
            }
        }
        return instance;
    }

    public SourceBean getSource(String key) {
        if (!sourceBeanList.containsKey(key)) {
            if (!"push_agent".equals(key) && !"push_fallback".equals(key)) {
                return null;
            }
            SourceBean bean = new SourceBean();
            bean.setKey(key);
            bean.setName("push_fallback".equals(key) ? "直接播放 / 网页嗅探" : "推送");
            bean.setType(-1);
            bean.setPlayerType(-1);
            return bean;
        }
        return (SourceBean) sourceBeanList.get(key);
    }

    public List getSourceBeanList() {
        return copySources();
    }

    public SourceBean getHomeSourceBean() {
        if (mHomeSource == null) {
            return emptyHome;
        }
        return mHomeSource;
    }

    public SourceBean getPushSourceBean() {
        SourceBean bean = (SourceBean) sourceBeanList.get("push_agent");
        if (bean != null) {
            return bean;
        }
        List list = getPushSourceBeanList();
        if (list.isEmpty()) {
            return getSource("push_agent");
        }
        return (SourceBean) list.get(0);
    }

    public List getPushSourceBeanList() {
        List list = new ArrayList();
        for (Object item : sourceBeanList.values()) {
            SourceBean bean = (SourceBean) item;
            if (bean.isPush()) {
                list.add(bean);
            }
        }
        return list;
    }

    public List getSwitchSourceBeanList() {
        return copySources();
    }

    public final List copySources() {
        for (int attempt = 0; attempt < 4; attempt++) {
            try {
                return new ArrayList(sourceBeanList.values());
            } catch (ConcurrentModificationException e) {
                Thread.yield();
            } catch (ArrayIndexOutOfBoundsException e) {
                Thread.yield();
            } catch (NullPointerException e) {
                Thread.yield();
            }
        }
        return new ArrayList();
    }

    public void clearAllSources() {
        synchronized (this) {
            SourceViewModel.clearRuntimeCache();
            sourceBeanList.clear();
            searchSourceBeanList = new ArrayList();
            mHomeSource = null;
        }
    }

    public boolean removeSource(String key) {
        if (key == null || key.isEmpty()) {
            return false;
        }
        synchronized (this) {
            SourceBean bean = (SourceBean) sourceBeanList.remove(key);
            if (bean == null) {
                return false;
            }
            searchSourceBeanList = new ArrayList();
            if (mHomeSource != null && key.equals(mHomeSource.getKey())) {
                mHomeSource = null;
            }
            return true;
        }
    }

    public boolean reorderSources(List order) {
        if (order == null || order.isEmpty()) {
            return false;
        }
        synchronized (this) {
            if (sourceBeanList.size() <= 1) {
                return false;
            }
            LinkedHashMap map = new LinkedHashMap(sourceBeanList.size());
            for (Object item : order) {
                String key = (String) item;
                SourceBean bean = (SourceBean) sourceBeanList.get(key);
                if (bean != null && !map.containsKey(key)) {
                    map.put(key, bean);
                }
            }
            for (Object item : sourceBeanList.entrySet()) {
                Map.Entry entry = (Map.Entry) item;
                if (!map.containsKey(entry.getKey())) {
                    map.put((String) entry.getKey(), (SourceBean) entry.getValue());
                }
            }
            List oldKeys = new ArrayList(sourceBeanList.keySet());
            List newKeys = new ArrayList(map.keySet());
            if (oldKeys.equals(newKeys)) {
                return false;
            }
            sourceBeanList.clear();
            sourceBeanList.putAll(map);
            searchSourceBeanList = new ArrayList();
            return true;
        }
    }

    public void setSourceBean(SourceBean bean) {
        mHomeSource = bean;
        Hawk.put("home_api", bean.getKey());
        String url = (String) Hawk.get("api_url", "");
        if (url != null && !url.isEmpty()) {
            Hawk.put("api_home_" + MD5.string2MD5(url), bean.getKey());
        }
    }

    public final SourceBean getCurrentProxySource(Map map) {
        String key = (String) map.get("siteKey");
        if (TextUtils.isEmpty(key)) {
            key = currentPlaySourceKey;
            if (!TextUtils.isEmpty(key)) {
                map.put("siteKey", key);
            }
        }
        SourceBean bean = TextUtils.isEmpty(key) ? null : getSource(key);
        if (bean == null) {
            bean = ApiConfig.get().getHomeSourceBean();
        }
        return bean;
    }

    public static boolean isNodeJsSource(SourceBean bean) {
        String api = bean == null ? "" : bean.getApi();
        return api.startsWith("/spider/") && !api.contains("://");
    }

    public void clearLoader() {
        throw new AssertionError("compile-only");
    }

    public final void loadDefaultConfig() {
        throw new AssertionError("compile-only");
    }
}
