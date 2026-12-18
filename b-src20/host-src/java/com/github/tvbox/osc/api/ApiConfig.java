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
import android.util.Base64;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.player.MediaUriResolver;
import com.github.tvbox.osc.server.ControlManager;
import com.github.tvbox.osc.util.AES;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.HistoryHelper;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.util.RegexUtils;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.orhanobut.hawk.Hawk;
import java.io.Closeable;
import java.util.ArrayList;
import java.util.ConcurrentModificationException;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ApiConfig {
    public static ApiConfig instance;
    public String TempKey;

    public JsonArray configLives;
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

    // ---- B5a: config text parsing and address helpers -------------------------

    public interface LoadConfigCallback {
        void notice(String text);

        void success();

        void error(String text);
    }

    public final void closeQuietly(Closeable stream) {
        if (stream == null) {
            return;
        }
        try {
            stream.close();
        } catch (Throwable ignored) {
        }
    }

    public final void jarLoadWarning(LoadConfigCallback callback, String message) {
        LOG.i("echo---jar ignored: " + message);
        callback.notice(message);
        callback.success();
    }

    public String clanContentFix(String url, String content) {
        String base = url.substring(0, url.indexOf("/file/") + 6);
        String replaced = content.replace("clan://localhost/", base);
        return replaced.replace("file://", base);
    }

    public final String trimJsonObject(String text) {
        if (text == null) {
            return "";
        }
        String value = text.trim();
        int start = value.indexOf("{");
        int end = value.lastIndexOf("}");
        if (start >= 0 && end > start) {
            value = value.substring(start, end + 1);
        }
        return value;
    }

    public final void resetConfigData() {
        clearSpiderCache();
        String empty = "";
        currentPlaySourceKey = empty;
        logo = empty;
        sourceBeanList.clear();
        liveChannelGroupList.clear();
        parseBeanList.clear();
        searchSourceBeanList = new ArrayList();
        configLives = null;
        Hawk.put("live_group_list", new JsonArray());
    }

    public final String extractQuotedAttr(String text, String attr) {
        String token = attr + "=\"";
        int start = text.indexOf(token);
        if (start < 0) {
            return "";
        }
        start += token.length();
        int end = text.indexOf("\"", start);
        if (end < 0) {
            return "";
        }
        return text.substring(start, end).trim();
    }

    public final void clearApiLinesIfUnmatched(String url) {
        ArrayList lines = (ArrayList) Hawk.get("api_line_list", new ArrayList());
        if (lines.isEmpty()) {
            return;
        }
        int size = lines.size();
        int index = 0;
        while (index < size) {
            String line = (String) lines.get(index);
            index++;
            if (url.equals(HistoryHelper.getApiLineUrl(line))) {
                return;
            }
        }
        HistoryHelper.clearApiLineList();
    }

    public String clanToAddress(String url) {
        if (url.startsWith("clan://localhost/")) {
            return url.replace("clan://localhost/",
                    ControlManager.get().getAddress(true) + "file/");
        }
        String rest = url.substring(7);
        int slash = rest.indexOf('/');
        return "http://" + rest.substring(0, slash) + "/file/" + rest.substring(slash + 1);
    }

    public String fixContentPath(String url, String content) {
        if (!content.contains("\"./") && !content.contains("\"../")) {
            return content;
        }
        String base = url.replace("file://", "clan://localhost/");
        if (!base.startsWith("http") && !base.startsWith("clan://")) {
            base = "http://" + base;
        }
        if (base.startsWith("clan://")) {
            base = clanToAddress(base);
        }
        String replaced = content.replace("../", MediaUriResolver.resolve(base, "../"));
        return replaced.replace("./", MediaUriResolver.resolve(base, "./"));
    }

    public final boolean switchApiCollectionIfNeeded(String currentUrl, String body) {
        ArrayList lines = parseApiCollection(body);
        if (lines.isEmpty()) {
            return false;
        }
        String lineUrl = HistoryHelper.getApiLineUrl((String) lines.get(0));
        if (TextUtils.isEmpty(lineUrl) || lineUrl.equals(currentUrl)) {
            return false;
        }
        ArrayList stored = (ArrayList) Hawk.get("api_line_list", new ArrayList());
        Hawk.put("api_line_list", HistoryHelper.mergeApiLines(stored, lines));
        Hawk.put("api_line_source", currentUrl);
        Hawk.put("api_url", lineUrl);
        HistoryHelper.setApiHistory(currentUrl);
        String liveUrl = (String) Hawk.get("live_api_url", "");
        if (TextUtils.isEmpty(liveUrl) || liveUrl.equals(currentUrl)) {
            Hawk.put("live_api_url", lineUrl);
            HistoryHelper.setLiveApiHistory(lineUrl);
        }
        return true;
    }

    public final String configUrl(String url) {
        TempKey = null;
        String value = url.replace("file://", "clan://localhost/");
        if (value.contains(";pk;")) {
            String[] parts = value.split(";pk;");
            TempKey = parts[1];
            if (value.startsWith("clan")) {
                return clanToAddress(parts[0]);
            }
            if (value.startsWith("http")) {
                return parts[0];
            }
            return "http://" + parts[0];
        }
        if (value.startsWith("clan")) {
            return clanToAddress(value);
        }
        if (!value.startsWith("http")) {
            return "http://" + value;
        }
        return value;
    }

    public final ArrayList parseApiCollection(String text) {
        String urls = "urls";
        ArrayList lines = new ArrayList();
        try {
            String json = trimJsonObject(text);
            if (TextUtils.isEmpty(json)) {
                return lines;
            }
            JsonObject root = (JsonObject) gson.fromJson(json, JsonObject.class);
            if (root == null) {
                return lines;
            }
            if (root.has("sites") || !root.has(urls) || !root.get(urls).isJsonArray()) {
                return lines;
            }
            Iterator items = root.get(urls).getAsJsonArray().iterator();
            while (items.hasNext()) {
                JsonElement element = (JsonElement) items.next();
                String name = "";
                String url;
                if (element.isJsonObject()) {
                    JsonObject object = element.getAsJsonObject();
                    name = DefaultConfig.safeJsonString(object, "name", "");
                    url = DefaultConfig.safeJsonString(object, "url", "");
                    if (TextUtils.isEmpty(url)) {
                        url = DefaultConfig.safeJsonString(object, "api", "");
                    }
                } else if (element.isJsonPrimitive()) {
                    url = element.getAsString();
                } else {
                    url = "";
                }
                if (!TextUtils.isEmpty(url)) {
                    lines.add(HistoryHelper.buildApiLine(name, url));
                }
            }
        } catch (Throwable ignored) {
        }
        return lines;
    }

    public static String FindResult(String content, String key) {
        String zero = "0";
        try {
            if (AES.isJson(content)) {
                return content;
            }
            Pattern pattern = RegexUtils.getPattern("[A-Za-z0-9]{8}\\*\\*");
            Matcher matcher = pattern.matcher(content);
            String body;
            if (matcher.find()) {
                int start = content.indexOf(matcher.group()) + 10;
                body = new String(Base64.decode(content.substring(start), 0));
            } else {
                body = content;
            }
            String trimmed = body.trim();
            if (trimmed.startsWith("2423")) {
                String compact = trimmed.replaceAll("\\s+", "");
                String cipher = compact.substring(compact.indexOf("2324") + 4,
                        compact.length() - 26);
                String hex = new String(AES.toBytes(compact)).toLowerCase();
                String iv = AES.rightPadding(
                        hex.substring(hex.indexOf("$#") + 2, hex.indexOf("#$")), zero, 16);
                String secret = AES.rightPadding(hex.substring(hex.length() - 13), zero, 16);
                return AES.CBC(cipher, iv, secret);
            }
            if (key != null && !AES.isJson(trimmed)) {
                return AES.ECB(trimmed, key);
            }
            return trimmed;
        } catch (Exception error) {
            error.printStackTrace();
            return content;
        }
    }

    public void clearSpiderCache() {
        throw new AssertionError("compile-only");
    }

    public void clearLoader() {
        throw new AssertionError("compile-only");
    }

    public final void loadDefaultConfig() {
        throw new AssertionError("compile-only");
    }
}
