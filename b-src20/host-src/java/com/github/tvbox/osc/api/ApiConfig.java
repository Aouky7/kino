// B4: host ApiConfig source management (16 methods).
//
// The build compiles this file and splices only the members listed in
// b_host20.B4_METHODS into the reference Smali; every other ApiConfig member,
// field and annotation stays byte-identical.  Bodies that throw AssertionError
// are compile-only stubs for methods the batch calls but does not take over.
package com.github.tvbox.osc.api;

import android.app.Activity;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import android.util.Base64;
import com.github.tvbox.osc.base.App;
import com.github.tvbox.osc.bean.IJKCode;
import com.github.tvbox.osc.bean.LiveSettingGroup;
import com.github.tvbox.osc.bean.LiveSettingItem;
import com.github.tvbox.osc.bean.ParseBean;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.player.MediaUriResolver;
import com.github.tvbox.osc.server.ControlManager;
import com.github.tvbox.osc.util.AES;
import com.github.tvbox.osc.util.AdBlocker;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.HistoryHelper;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.LocalConfigSources;
import com.github.tvbox.osc.util.M3u8;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.util.OkGoHelper;
import com.github.tvbox.osc.util.Proxy;
import com.github.tvbox.osc.util.RegexUtils;
import com.github.tvbox.osc.util.VideoParseRuler;
import com.github.tvbox.osc.util.WebSniffRules;
import com.github.tvbox.osc.viewmodel.SourceViewModel;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.orhanobut.hawk.Hawk;
import com.github.catvod.crawler.JarLoader;
import com.github.catvod.crawler.Spider;
import com.github.catvod.net.OkHttp;
import okhttp3.OkHttpClient;
import okhttp3.Request;
import okhttp3.Response;
import com.github.catvod.crawler.JsLoader;
import com.github.catvod.crawler.python.IPyLoader;
import com.github.tvbox.osc.bean.LiveChannelGroup;
import com.github.tvbox.osc.bean.LiveChannelItem;
import com.github.tvbox.osc.bean.ProxyRule;
import com.github.tvbox.osc.util.live.TxtSubscribe;
import org.json.JSONObject;
import com.github.tvbox.osc.security.ExecutionGuard;
import com.github.tvbox.osc.util.FileUtils;
import java.io.BufferedReader;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.Closeable;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.net.URLDecoder;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.ConcurrentModificationException;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ApiConfig {
    public static ApiConfig instance;

    public static String jarCache;
    public String TempKey;

    public JsonArray configLives;
    public final ExecutorService configLoadExecutor;
    public String currentLivePyKey;
    public String currentLiveSpider;
    public String currentPlaySourceKey;
    public String currentPyKey;
    public String danmaku;
    public final ExecutorService danmuSearchExecutor;
    public final SourceBean emptyHome;
    public final Gson gson;

    public List ijkCodes;
    public final ExecutorService jarLoadExecutor;

    public JarLoader jarLoader;
    public JsLoader jsLoader;
    public final List liveChannelGroupList;
    public final List liveSettingGroupList;
    public final LinkedHashMap liveSiteMap;
    public String liveSpider;
    public String loadedLiveConfigUrl;
    public String logo;

    public ParseBean mDefaultParse;
    public SourceBean mHomeSource;
    public final Handler mainHandler;

    public Map myHosts;
    public volatile NodeSpiderFactory nodeSpiderFactory;
    public final List parseBeanList;
    public IPyLoader pyLoader;
    public List searchSourceBeanList;
    public final LinkedHashMap sourceBeanList;
    public String spider;
    public final String userAgent;

    public List vipParseFlags;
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

    public interface JarLoadCallback {
        void complete(boolean ok);
    }

    public interface JarDownloadCallback {
        void complete(File cache, String message);
    }

    public interface ConfigFetchCallback {
        void success(String body);

        void error(String message);
    }

    public interface NodeSpiderFactory {
        Spider create(SourceBean bean);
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

    public final synchronized JarLoader jarLoader() {
        ExecutionGuard.require("java");
        JarLoader loader = jarLoader;
        if (loader == null) {
            loader = new JarLoader();
            jarLoader = loader;
        }
        return loader;
    }

    // The sealed method carries no Throws attribute: the shipped R8 pass stripped the
    // original `Exceptions` attribute, so the carrier restores the source-level clause and
    // stage_batch drops the annotation the reference body does not have.
    public final String readConfigFile(File file) throws java.io.IOException {
        BufferedReader reader = new BufferedReader(
                new InputStreamReader(new FileInputStream(file), "UTF-8"));
        StringBuilder text = new StringBuilder();
        while (true) {
            String line = reader.readLine();
            if (line == null) {
                reader.close();
                return text.toString();
            }
            text.append(line.concat("\n"));
        }
    }

    public final File replaceCache(File source, File cache) {
        if (cache.exists() && !cache.delete()) {
            LOG.i("echo---delete old jar cache failed:" + cache.getAbsolutePath());
        }
        if (!source.renameTo(cache)) {
            FileUtils.copyFile(source, cache);
            source.delete();
        }
        return cache;
    }

    public void loadJar(boolean useCache, String url, LoadConfigCallback callback) {
        loadJar(useCache, url, callback, 0);
    }

    public final void loadJar(boolean useCache, String name, LoadConfigCallback callback, int retry) {
        String[] parts = name.split(";md5;");
        String requestUrl = parts[0];
        boolean managedLocal = LocalConfigSources.isManaged(App.getInstance(), requestUrl);
        String md5 = parts.length > 1 ? parts[1].trim() : "";
        File cache = new File(App.getInstance().getFilesDir().getAbsolutePath() + "/csp/"
                + MD5.string2MD5(requestUrl) + ".jar");
        if (!managedLocal && (!md5.isEmpty() || useCache)) {
            if (cache.exists() && (useCache || md5.equalsIgnoreCase(MD5.getFileMd5(cache)))) {
                if (cache.exists()) {
                    loadJarAsync(cache, new JarCacheLoadCallback(callback));
                    return;
                }
                if (jarLoader().load(cache.getAbsolutePath())) {
                    callback.success();
                    return;
                }
                jarLoadWarning(callback, "\u7ad9\u6e90 Jar \u52a0\u8f7d\u5931\u8d25\uff0c"
                        + "\u5df2\u7ee7\u7eed\u52a0\u8f7d\u63a5\u53e3");
                return;
            }
        } else {
            LOG.i("echo-load jar refresh:" + requestUrl);
        }
        boolean img = requestUrl.startsWith("img+");
        String spider = requestUrl.replace("img+", "");
        LOG.i("echo-load jar start:" + spider);
        downloadJarAsync(spider, img, cache, new JarDownloadCallbackImpl(retry, cache, spider,
                name, callback, managedLocal));
    }

    // Shipped code reached the two callbacks below through the anonymous classes ApiConfig$6,
    // ApiConfig$7, ApiConfig$7$1 and ApiConfig$7$2.  A Java carrier cannot name an anonymous
    // class, so B5c1 retires those four class files and ships these named equivalents instead;
    // the batch keeps the same sealed bodies and stage_batch asserts the class-set delta.
    private final class JarCacheLoadCallback implements JarLoadCallback {
        LoadConfigCallback callback;

        JarCacheLoadCallback(LoadConfigCallback callback) {
            this.callback = callback;
        }

        public final void complete(boolean ok) {
            if (ok) {
                callback.success();
                return;
            }
            jarLoadWarning(callback, "\u7ad9\u6e90 Jar \u52a0\u8f7d\u5931\u8d25\uff0c"
                    + "\u5df2\u7ee7\u7eed\u52a0\u8f7d\u63a5\u53e3");
        }
    }

    private final class JarDownloadCallbackImpl implements JarDownloadCallback {
        int retryCount;
        File cache;
        String requestUrl;
        String name;
        LoadConfigCallback callback;
        boolean managedLocal;

        JarDownloadCallbackImpl(int retryCount, File cache, String requestUrl, String name,
                                LoadConfigCallback callback, boolean managedLocal) {
            this.retryCount = retryCount;
            this.cache = cache;
            this.requestUrl = requestUrl;
            this.name = name;
            this.callback = callback;
            this.managedLocal = managedLocal;
        }

        public final void complete(File result, String message) {
            if (result != null && result.exists()) {
                loadJarAsync(result, new JarDownloadedCallback(this));
                return;
            }
            if (!TextUtils.isEmpty(message)) {
                LOG.i("echo---jar Request failed: " + message);
            }
            if (!managedLocal && cache.exists()) {
                loadJarAsync(cache, new JarCacheFallbackCallback(this));
                return;
            }
            if (retryLoad("request_error")) {
                return;
            }
            jarLoadWarning(callback, "\u7ad9\u6e90 Jar \u52a0\u8f7d\u5931\u8d25\uff0c"
                    + "\u5df2\u7ee7\u7eed\u52a0\u8f7d\u63a5\u53e3");
        }

        final boolean retryLoad(String reason) {
            if (retryCount >= 1) {
                return false;
            }
            if (cache.exists() && !cache.delete()) {
                LOG.i("echo---delete bad jar cache failed:" + cache.getAbsolutePath());
            }
            LOG.i("echo---retry load jar reason:" + reason + " url:" + requestUrl
                    + " retry:" + (retryCount + 1));
            loadJar(false, name, callback, retryCount + 1);
            return true;
        }
    }

    private final class JarDownloadedCallback implements JarLoadCallback {
        JarDownloadCallbackImpl download;

        JarDownloadedCallback(JarDownloadCallbackImpl download) {
            this.download = download;
        }

        public final void complete(boolean ok) {
            if (ok) {
                LOG.i("echo---load-jar-success");
                download.callback.success();
                return;
            }
            LOG.e("echo---jar Loader returned false");
            if (download.retryLoad("loader_false")) {
                return;
            }
            jarLoadWarning(download.callback, "\u7ad9\u6e90 Jar \u52a0\u8f7d\u5931\u8d25\uff0c"
                    + "\u5df2\u7ee7\u7eed\u52a0\u8f7d\u63a5\u53e3");
        }
    }

    private final class JarCacheFallbackCallback implements JarLoadCallback {
        JarDownloadCallbackImpl download;

        JarCacheFallbackCallback(JarDownloadCallbackImpl download) {
            this.download = download;
        }

        public final void complete(boolean ok) {
            if (ok) {
                download.callback.success();
                return;
            }
            if (download.retryLoad("request_error")) {
                return;
            }
            jarLoadWarning(download.callback, "\u7ad9\u6e90 Jar \u52a0\u8f7d\u5931\u8d25\uff0c"
                    + "\u5df2\u7ee7\u7eed\u52a0\u8f7d\u63a5\u53e3");
        }
    }

    public final void loadJarAsync(File file, JarLoadCallback callback) {
        jarLoadExecutor.execute(new JarLoadRunnable(file, callback));
    }

    public final void downloadJarAsync(String url, boolean img, File cache,
                                       JarDownloadCallback callback) {
        jarLoadExecutor.execute(new JarDownloadRunnable(cache, url, img, callback));
    }

    public void loadLiveApi(JsonObject config) {
        try {
            LOG.i("echo-loadLiveApi");
            liveChannelGroupList.clear();
            currentLiveSpider = "";
            currentLivePyKey = "";
            String json = config.toString();
            int proxyIndex = json.indexOf("proxy://");
            String groupName;
            if (proxyIndex != -1) {
                String proxy = DefaultConfig.checkReplaceProxy(
                        json.substring(proxyIndex, json.lastIndexOf("\"")));
                String ext = Uri.parse(proxy).getQueryParameter("ext");
                if (ext != null && !ext.isEmpty()) {
                    String raw;
                    if (!ext.startsWith("http") && !ext.startsWith("clan://")) {
                        raw = new String(Base64.decode(ext, 10), "UTF-8");
                    } else {
                        raw = ext;
                    }
                    proxy = proxy.replace(ext,
                            Base64.encodeToString(raw.getBytes("UTF-8"), 10));
                }
                groupName = proxy;
            } else {
                String api = config.has("api") ? config.get("api").getAsString().trim() : "";
                String type = config.has("type") ? config.get("type").getAsString()
                        : isLiveSpiderApi(api) ? "3" : "0";
                if (!type.equals("0") && !type.equals("3")) {
                    liveChannelGroupList.clear();
                    return;
                }
                String url = config.has("url") ? config.get("url").getAsString() : "";
                if (url.isEmpty()) {
                    url = api;
                }
                LOG.i("echo-liveurl" + url);
                String proxy;
                if (url.startsWith("http://127.0.0.1")) {
                    proxy = url;
                } else {
                    if (url.startsWith("http")) {
                        url = Base64.encodeToString(url.getBytes("UTF-8"), 10);
                    }
                    proxy = "http://127.0.0.1:9978/proxy?do=live&type=txt&ext=" + url;
                }
                if (type.equals("3")) {
                    String jar = config.has("jar") ? config.get("jar").getAsString().trim() : "";
                    LOG.i("echo-liveApi1" + api);
                    if (api.contains(".py")) {
                        LOG.i("echo-pyLoader().getSpider");
                        String ext = config.has("ext")
                                && (config.get("ext").isJsonObject()
                                        || config.get("ext").isJsonArray())
                                ? config.get("ext").toString()
                                : DefaultConfig.safeJsonString(config, "ext", "");
                        currentLivePyKey = MD5.string2MD5(api);
                        currentLiveSpider = api;
                        pyLoader().getSpider(currentLivePyKey, api, ext);
                    } else if (api.contains(".js")) {
                        LOG.i("echo-jsLoader().getSpider");
                        String ext = config.has("ext")
                                && (config.get("ext").isJsonObject()
                                        || config.get("ext").isJsonArray())
                                ? config.get("ext").toString()
                                : DefaultConfig.safeJsonString(config, "ext", "");
                        currentLiveSpider = api;
                        jsLoader().getSpider(MD5.string2MD5(api), api, ext, jar);
                    }
                    if (!jar.isEmpty() && !isLiveSpiderApi(api)) {
                        jarLoader().loadLiveJar(jar);
                        if (TextUtils.isEmpty(currentLiveSpider)) {
                            currentLiveSpider = jar;
                        }
                    } else if (!liveSpider.isEmpty() && !isLiveSpiderApi(api)) {
                        jarLoader().loadLiveJar(liveSpider);
                        if (TextUtils.isEmpty(currentLiveSpider)) {
                            currentLiveSpider = liveSpider;
                        }
                    }
                }
                groupName = proxy;
            }
            if (config.has("epg")) {
                Hawk.put("epg_url", config.get("epg").getAsString());
            } else {
                Hawk.put("epg_url", "");
            }
            if (config.has("playerType")) {
                Hawk.put("live_play_type", config.get("playerType").getAsString());
            } else {
                Hawk.put("live_play_type", (Integer) Hawk.get("play_type", 2));
            }
            if (config.has("timeout")) {
                int timeout = config.get("timeout").getAsInt();
                Hawk.put("live_connect_timeout",
                        Integer.valueOf(((Math.max(5, Math.min(30, timeout)) + 4) / 5) - 1));
            }
            if (config.has("header")) {
                JsonObject headerJson = config.getAsJsonObject("header");
                HashMap header = new HashMap();
                Iterator entries = headerJson.entrySet().iterator();
                while (entries.hasNext()) {
                    Object nextEntry = entries.next();
                    Map.Entry entry = (Map.Entry) nextEntry;
                    header.put((String) entry.getKey(),
                            ((JsonElement) entry.getValue()).getAsString());
                }
                Hawk.put("live_web_header", header);
            } else if (config.has("ua")) {
                String ua = config.get("ua").getAsString();
                HashMap header = new HashMap();
                header.put("User-Agent", ua);
                Hawk.put("live_web_header", header);
            } else {
                Hawk.put("live_web_header", null);
            }
            LiveChannelGroup group = new LiveChannelGroup();
            group.setGroupName(groupName);
            liveChannelGroupList.clear();
            liveChannelGroupList.add(group);
        } catch (Throwable error) {
            error.printStackTrace();
        }
    }


    // ---- B5c2: live-config materialisation ------------------------------------

    public final void initLiveSettings() {
        ArrayList groups = new ArrayList(Arrays.asList("线路选择", "画面比例",
                "播放解码", "超时换源", "偏好设置",
                "多源切换", "配置切换"));
        ArrayList items = new ArrayList();
        ArrayList empty = new ArrayList();
        ArrayList ratios = new ArrayList(Arrays.asList("默认", "16:9", "4:3", "填充",
                "原始", "裁剪"));
        ArrayList decoders = new ArrayList(Arrays.asList("ijk硬解", "ijk软解", "exo"));
        ArrayList timeouts = new ArrayList(Arrays.asList("5s", "10s", "15s", "20s", "25s", "30s"));
        ArrayList prefs = new ArrayList(Arrays.asList("显示时间", "显示网速",
                "换台反转", "跨选分类"));
        ArrayList empty2 = new ArrayList();
        ArrayList empty3 = new ArrayList();
        items.add(empty);
        items.add(ratios);
        items.add(decoders);
        items.add(timeouts);
        items.add(prefs);
        items.add(empty2);
        items.add(empty3);
        liveSettingGroupList.clear();
        for (int i = 0; i < groups.size(); i++) {
            LiveSettingGroup group = new LiveSettingGroup();
            ArrayList groupItems = new ArrayList();
            group.setGroupIndex(i);
            group.setGroupName((String) groups.get(i));
            for (int j = 0; j < ((ArrayList) items.get(i)).size(); j++) {
                LiveSettingItem item = new LiveSettingItem();
                item.setItemIndex(j);
                item.setItemName((String) ((ArrayList) items.get(i)).get(j));
                groupItems.add(item);
            }
            group.setLiveSettingItems(groupItems);
            liveSettingGroupList.add(group);
        }
        refreshLiveApiHistoryItems();
    }

    public void refreshLiveApiHistoryItems() {
        if (liveSettingGroupList.size() < 7) {
            return;
        }
        ArrayList items = new ArrayList();
        ArrayList history = (ArrayList) Hawk.get("live_api_history", new ArrayList());
        for (int i = 0; i < history.size(); i++) {
            LiveSettingItem item = new LiveSettingItem();
            item.setItemIndex(i);
            item.setItemName((String) history.get(i));
            items.add(item);
        }
        ((LiveSettingGroup) liveSettingGroupList.get(6)).setLiveSettingItems(items);
    }

    public final void parseLiveSites(JsonObject root) {
        liveSiteMap.clear();
        if (root.has("sites") && root.get("sites").isJsonArray()) {
            Iterator sites = root.getAsJsonArray("sites").iterator();
            while (sites.hasNext()) {
                JsonElement element = (JsonElement) sites.next();
                if (element.isJsonObject()) {
                    JsonObject site = element.getAsJsonObject();
                    if (site.has("key") && site.has("api")) {
                        liveSiteMap.put(site.get("key").getAsString().trim(), site);
                    }
                }
            }
        }
    }

    public final void parseLiveJson(String url, String body) {
        liveChannelGroupList.clear();
        JsonObject root = (JsonObject) gson.fromJson(body, JsonObject.class);
        liveSpider = DefaultConfig.safeJsonString(root, "spider", "");
        parseLiveSites(root);
        initLiveSettings();
        if (root.has("lives")) {
            JsonArray lives = root.get("lives").getAsJsonArray();
            int index = getLiveGroupIndex();
            if (index > lives.size() - 1) {
                index = 0;
            }
            Hawk.put("live_group_list", lives);
            try {
                ArrayList items = new ArrayList();
                for (int i = 0; i < lives.size(); i++) {
                    JsonObject group = lives.get(i).getAsJsonObject();
                    String name = group.has("name") ? group.get("name").getAsString()
                            : "线路" + (i + 1);
                    LiveSettingItem item = new LiveSettingItem();
                    item.setItemIndex(i);
                    item.setItemName(name);
                    items.add(item);
                }
                ((LiveSettingGroup) liveSettingGroupList.get(5)).setLiveSettingItems(items);
            } catch (Exception error) {
                error.printStackTrace();
            }
            loadLiveApi(lives.get(index).getAsJsonObject());
        }
        myHosts = new HashMap();
        if (root.has("hosts")) {
            JsonArray hosts = root.getAsJsonArray("hosts");
            for (int i = 0; i < hosts.size(); i++) {
                String[] parts = hosts.get(i).getAsString().split("=", 2);
                if (parts.length == 2) {
                    myHosts.put(parts[0], parts[1]);
                }
            }
        }
        LOG.i("echo-api-live-config-----------load");
    }

    public final JsonObject liveSite(String key) {
        if (TextUtils.isEmpty(key)) {
            return null;
        }
        JsonObject site = (JsonObject) liveSiteMap.get(key);
        if (site != null) {
            return site;
        }
        for (Object entry : liveSiteMap.entrySet()) {
            Map.Entry row = (Map.Entry) entry;
            if (((String) row.getKey()).endsWith(key) || key.endsWith((String) row.getKey())) {
                return (JsonObject) row.getValue();
            }
        }
        return null;
    }

    public final boolean hasLiveConfigResult() {
        return liveChannelGroupList != null && !liveChannelGroupList.isEmpty();
    }

    public final boolean isLiveJsonContent(String text) {
        if (text == null) {
            return false;
        }
        String trimmed = text.trim();
        if (trimmed.startsWith("\ufeff")) {
            trimmed = trimmed.substring(1).trim();
        }
        return trimmed.startsWith("{");
    }

    public final boolean isLiveSpiderApi(String api) {
        return api.contains(".py") || api.contains(".js");
    }

    public int getLiveConnectTimeoutSeconds() {
        return (((Integer) Hawk.get("live_connect_timeout", 1)).intValue() + 1) * 5;
    }

    public static String getLiveGroupIndexKey() {
        String url = (String) Hawk.get("live_api_url", "");
        if (url == null || url.length() == 0) {
            return "live_group_index";
        }
        return "live_group_index_".concat(url);
    }

    public static int getLiveGroupIndex() {
        return ((Integer) Hawk.get(getLiveGroupIndexKey(), 0)).intValue();
    }

    public static void setLiveGroupIndex(int index) {
        Hawk.put(getLiveGroupIndexKey(), Integer.valueOf(index));
    }

    // ---- B6a: node config, proxy dispatch and node-site cleanup ----------------

    static final class NodeJsSourcePredicate implements java.util.function.Predicate {
        public boolean test(Object value) {
            return isNodeJsSource((SourceBean) value);
        }
    }

    public void clearNodeSites() {
        synchronized (this) {
            SourceViewModel.clearRuntimeCache();
            sourceBeanList.values().removeIf(new NodeJsSourcePredicate());
            if (isNodeJsSource(mHomeSource)) {
                mHomeSource = null;
            }
        }
    }

    public static void appendNodeSites(LinkedHashMap map, JsonElement sites) {
        if (sites == null || !sites.isJsonArray()) {
            return;
        }
        Iterator items = sites.getAsJsonArray().iterator();
        while (items.hasNext()) {
            Object next = items.next();
            JsonElement element = (JsonElement) next;
            if (!element.isJsonObject()) {
                continue;
            }
            JsonObject site = element.getAsJsonObject();
            String key = "";
            if (site.has("key") && site.get("key").isJsonPrimitive()) {
                key = site.get("key").getAsString().trim();
            }
            if (key.isEmpty()) {
                continue;
            }
            if (!site.has("type")) {
                continue;
            }
            if (!site.has("api")) {
                continue;
            }
            if (!site.get("type").isJsonPrimitive()) {
                continue;
            }
            if (!site.get("api").isJsonPrimitive()) {
                continue;
            }
            if (site.has("hide") && site.get("hide").isJsonPrimitive()
                    && site.get("hide").getAsInt() == 1) {
                SourceBean bean = new SourceBean();
                bean.setKey(key);
                bean.setApi(site.get("api").getAsString().trim());
                bean.setPush(DefaultConfig.safeJsonInt(site, "push", 0));
                if (!bean.isPush()) {
                    continue;
                }
            }
            map.put(key, site);
        }
    }

    public int applyNodeConfig(String text) {
        if (text == null || text.trim().isEmpty()) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m(
                    "node \u914d\u7f6e\u4e3a\u7a7a");
            return 0;
        }
        JsonObject root = JsonParser.parseString(text).getAsJsonObject();
        JsonObject video = (root.has("video") && root.get("video").isJsonObject())
                ? root.getAsJsonObject("video") : root;
        LinkedHashMap sites = new LinkedHashMap();
        appendNodeSites(sites, video.get("sites"));
        appendNodeSites(sites, groupSites(root, "read"));
        appendNodeSites(sites, groupSites(root, "comic"));
        appendNodeSites(sites, groupSites(root, "music"));
        appendNodeSites(sites, groupSites(root, "pan"));
        if (sites.isEmpty()) {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m(
                    "\u63a5\u53e3\u8fd4\u56de 0 \u4e2a\u7ad9\u70b9");
            return 0;
        }
        JsonArray array = new JsonArray();
        Iterator values = sites.values().iterator();
        while (values.hasNext()) {
            array.add((JsonElement) values.next());
        }
        JsonObject config = new JsonObject();
        config.add("sites", array);
        String[] names = {"parses", "flags", "logo", "spider", "wallpaper", "danmaku",
                "rules", "ads"};
        for (int i = 0; i < 8; i++) {
            String name = names[i];
            if (root.has(name)) {
                config.add(name, root.get(name));
            }
        }
        synchronized (this) {
            SourceViewModel.clearRuntimeCache();
            String homeApi = (String) Hawk.get("home_api", "");
            resetConfigData();
            parseJson("node://local", config.toString());
            if (homeApi.startsWith("nodejs_")) {
                homeApi = homeApi.substring(7);
            }
            Iterator beans = sourceBeanList.values().iterator();
            while (beans.hasNext()) {
                SourceBean bean = (SourceBean) beans.next();
                String key = bean.getKey();
                if (homeApi.isEmpty()) {
                    continue;
                }
                if (key.startsWith("nodejs_")) {
                    key = key.substring(7);
                }
                if (homeApi.equals(key)) {
                    setSourceBean(bean);
                    break;
                }
            }
            if (sourceBeanList.isEmpty()) {
                throw new IllegalStateException("\u63a5\u53e3\u7ad9\u70b9\u914d\u7f6e\u4e0d\u5b8c\u6574");
            }
            return sourceBeanList.size();
        }
    }

    public final Object[] proxyDirect(Map map) {
        try {
            String url = (String) map.get("url");
            if (TextUtils.isEmpty(url)) {
                return null;
            }
            String decoded = URLDecoder.decode(url, "UTF-8");
            if (!decoded.startsWith("http://") && !decoded.startsWith("https://")) {
                return null;
            }
            if (!DefaultConfig.isVideoFormat(decoded)) {
                return null;
            }
            if (!decoded.contains(".m3u8")) {
                return null;
            }
            map.put("url", decoded);
            map.put("go", "live");
            map.put("type", "m3u8");
            return Proxy.itv(map);
        } catch (Throwable error) {
            LOG.e("echo-proxy direct fallback error: " + error.getMessage());
            return null;
        }
    }

    public final Object[] proxyBySiteKey(SourceBean bean, String siteKey, Map map) {
        if (TextUtils.isEmpty(siteKey)) {
            return null;
        }
        String api = (bean == null || !siteKey.equals(bean.getKey()) || bean.getApi() == null)
                ? "" : bean.getApi();
        String ext = bean == null ? "" : bean.getExt();
        String jar = bean == null ? "" : bean.getJar();
        if (!isLiveSpiderApi(api)) {
            JsonObject site = liveSite(siteKey);
            if (site == null) {
                return null;
            }
            api = DefaultConfig.safeJsonString(site, "api", "");
            ext = DefaultConfig.safeJsonString(site, "ext", "");
            jar = DefaultConfig.safeJsonString(site, "jar", "");
        }
        if (!isLiveSpiderApi(api)) {
            return null;
        }
        try {
            if (api.contains(".py")) {
                pyLoader().setRecentPyKey(siteKey);
                currentLivePyKey = siteKey;
                currentLiveSpider = api;
                pyLoader().getSpider(siteKey, api, ext);
                return pyLoader().proxyInvoke(map, siteKey);
            }
            currentLiveSpider = api;
            jsLoader().getSpider(siteKey, api, ext, jar);
            return jsLoader().proxyInvoke(map);
        } catch (Throwable error) {
            LOG.e("echo-proxy siteKey spider: " + error.getMessage());
            return null;
        }
    }

    public Object[] proxyLocal(Map map) {
        SourceBean source = getCurrentProxySource(map);
        String api = source.getApi();
        String siteKey = (String) map.get("siteKey");
        String action = (String) map.get("do");
        Object[] byKey = proxyBySiteKey(source, siteKey, map);
        if (byKey != null) {
            return byKey;
        }
        boolean isJs = "js".equals(action);
        boolean isPy = "py".equals(action);
        boolean playerIsLive = ((Boolean) Hawk.get("player_is_live", Boolean.FALSE))
                .booleanValue();
        boolean containsJs = api.contains(".js");
        boolean containsPy = api.contains(".py");
        if (!TextUtils.isEmpty(siteKey) && source.getType() == 3 && !isJs && !isPy
                && !playerIsLive && !containsJs && !containsPy) {
            try {
                Object[] proxy = getCSP(source).proxy(map);
                if (proxy != null) {
                    return proxy;
                }
                Object[] invoke = jarLoader().proxyInvoke(map);
                if (invoke != null) {
                    return invoke;
                }
                Object[] direct = proxyDirect(map);
                if (direct != null) {
                    return direct;
                }
                return null;
            } catch (Throwable error) {
                LOG.e("echo-proxy siteKey error: " + error.getMessage());
                return null;
            }
        }
        if (isJs) {
            return jsLoader().proxyInvoke(map);
        }
        if (!playerIsLive) {
            if (isPy) {
                return pyLoader().proxyInvoke(map, getCurrentPyKey());
            }
            if (containsPy) {
                return pyLoader().proxyInvoke(map, getCurrentPyKey());
            }
            return jarLoader().proxyInvoke(map);
        }
        String liveSpider = currentLiveSpider;
        if (liveSpider == null) {
            liveSpider = "";
        }
        if (liveSpider.contains(".py")) {
            return pyLoader().proxyInvoke(map, currentLivePyKey);
        }
        if (liveSpider.contains(".js")) {
            return jsLoader().proxyInvoke(map);
        }
        return jarLoader().proxyInvoke(map);
    }

    // ---- B5f: async fetch and jar download runnables ---------------------------

    private final class ConfigFetchRunnable implements Runnable {
        String requestUrl;
        String apiUrl;
        String configKey;
        ConfigFetchCallback callback;

        ConfigFetchRunnable(String requestUrl, String apiUrl, String configKey,
                            ConfigFetchCallback callback) {
            this.requestUrl = requestUrl;
            this.apiUrl = apiUrl;
            this.configKey = configKey;
            this.callback = callback;
        }

        public void run() {
            String finalError = "";
            String finalResult = "";
            Response response = null;
            try {
                Request request = new Request.Builder().url(requestUrl).build();
                OkHttpClient client = OkGoHelper.getDefaultClient();
                if (client == null) {
                    client = OkHttp.client();
                }
                response = client.newCall(request).execute();
                if (!response.isSuccessful()) {
                    String status = "HTTP " + response.code();
                    if (LocalConfigSources.isManaged(App.getInstance(), apiUrl)) {
                        finalError = "\u672c\u5730\u914d\u7f6e\u8bfb\u53d6\u5931\u8d25"
                                + "\uff0c\u8bf7\u68c0\u67e5\u539f\u6587\u4ef6\u548c"
                                + "\u8bfb\u53d6\u6388\u6743\uff08" + status + "\uff09";
                    } else {
                        finalError = status;
                    }
                } else if (response.body() == null) {
                    finalError = "empty body";
                } else {
                    String text = FindResult(response.body().string(), configKey);
                    try {
                        if (apiUrl.startsWith("clan")) {
                            text = clanContentFix(clanToAddress(apiUrl), text);
                        }
                        finalResult = fixContentPath(apiUrl, text);
                    } catch (Throwable failure) {
                        String message = failure.getMessage();
                        finalError = TextUtils.isEmpty(message) ? failure.toString() : message;
                    }
                }
            } catch (Throwable failure) {
                String message = failure.getMessage();
                finalError = TextUtils.isEmpty(message) ? failure.toString() : message;
            }
            if (response != null) {
                closeQuietly(response.body());
            }
            mainHandler.post(new ConfigFetchResult(this, finalError, finalResult));
        }
    }

    private final class ConfigFetchResult implements Runnable {
        ConfigFetchRunnable owner;
        String finalError;
        String finalResult;

        ConfigFetchResult(ConfigFetchRunnable owner, String finalError, String finalResult) {
            this.owner = owner;
            this.finalError = finalError;
            this.finalResult = finalResult;
        }

        public void run() {
            if (TextUtils.isEmpty(finalError)) {
                owner.callback.success(finalResult);
                return;
            }
            owner.callback.error(finalError);
        }
    }

    private final class JarLoadRunnable implements Runnable {
        File file;
        JarLoadCallback callback;

        JarLoadRunnable(File file, JarLoadCallback callback) {
            this.file = file;
            this.callback = callback;
        }

        public void run() {
            boolean result = false;
            try {
                if (file != null && file.exists()) {
                    result = jarLoader().load(file.getAbsolutePath());
                }
            } catch (Throwable failure) {
                LOG.e("echo---jar Loader threw exception: " + failure.getMessage());
            }
            mainHandler.post(new JarLoadResult(this, result));
        }
    }

    private final class JarLoadResult implements Runnable {
        JarLoadRunnable owner;
        boolean result;

        JarLoadResult(JarLoadRunnable owner, boolean result) {
            this.owner = owner;
            this.result = result;
        }

        public void run() {
            owner.callback.complete(result);
        }
    }

    private final class JarDownloadRunnable implements Runnable {
        File cache;
        String url;
        boolean isJarInImg;
        JarDownloadCallback callback;

        JarDownloadRunnable(File cache, String url, boolean isJarInImg,
                            JarDownloadCallback callback) {
            this.cache = cache;
            this.url = url;
            this.isJarInImg = isJarInImg;
            this.callback = callback;
        }

        public void run() {
            File tmp = new File(cache.getAbsolutePath() + ".tmp");
            File result = null;
            String error = "";
            Response response = null;
            try {
                File parent = cache.getParentFile();
                if (parent != null && !parent.exists()) {
                    parent.mkdirs();
                }
                if (tmp.exists()) {
                    tmp.delete();
                }
                Request request = new Request.Builder().url(url)
                        .header("User-Agent", "okhttp/3.15").build();
                OkHttpClient client = OkGoHelper.getDefaultClient();
                if (client == null) {
                    client = OkHttp.client();
                }
                response = client.newCall(request).execute();
                if (!response.isSuccessful()) {
                    error = "HTTP " + response.code();
                } else if (response.body() == null) {
                    error = "empty body";
                } else if (isJarInImg) {
                    String text = response.body().string();
                    LOG.i("echo---jar Response: " + text);
                    byte[] data = getImgJar(text);
                    if (data == null || data.length == 0) {
                        error = "empty img jar";
                    } else {
                        FileOutputStream out = new FileOutputStream(tmp);
                        try {
                            out.write(data);
                            out.flush();
                        } finally {
                            closeQuietly(out);
                        }
                        result = replaceCache(tmp, cache);
                    }
                } else {
                    InputStream in = response.body().byteStream();
                    try {
                        FileOutputStream out = new FileOutputStream(tmp);
                        try {
                            byte[] buffer = new byte[16384];
                            int read;
                            while ((read = in.read(buffer)) != -1) {
                                out.write(buffer, 0, read);
                            }
                            out.flush();
                        } finally {
                            closeQuietly(out);
                        }
                        result = replaceCache(tmp, cache);
                    } finally {
                        closeQuietly(in);
                    }
                }
            } catch (Throwable failure) {
                error = failure.getMessage();
            } finally {
                if (response != null) {
                    closeQuietly(response.body());
                }
                if (result == null && tmp.exists()) {
                    tmp.delete();
                }
            }
            mainHandler.post(new JarDownloadResult(this, result, error));
        }
    }

    private final class JarDownloadResult implements Runnable {
        JarDownloadRunnable owner;
        File finalResult;
        String finalError;

        JarDownloadResult(JarDownloadRunnable owner, File finalResult, String finalError) {
            this.owner = owner;
            this.finalResult = finalResult;
            this.finalError = finalError;
        }

        public void run() {
            owner.callback.complete(finalResult, finalError);
        }
    }

    // ---- B5e: config loading flow and spider selection ------------------------

    public void loadConfig(boolean allowCached, LoadConfigCallback callback, Activity activity) {
        String apiUrl = (String) Hawk.get("api_url", "");
        if (apiUrl.isEmpty()) {
            callback.error("-1");
            return;
        }
        boolean allowCachedConfig = !("clan://localhost/KoreOwn_/peekpro_sources/sources.json"
                .equals(apiUrl) || LocalConfigSources.isManaged(App.getInstance(), apiUrl));
        File cache = new File(App.getInstance().getFilesDir().getAbsolutePath() + "/"
                + MD5.encode(apiUrl));
        if (allowCached && allowCachedConfig && cache.exists()) {
            try {
                String text = readConfigFile(cache);
                if (switchApiCollectionIfNeeded(apiUrl, text)) {
                    loadConfig(false, callback, activity);
                    return;
                }
                clearApiLinesIfUnmatched(apiUrl);
                parseJson(apiUrl, text);
                callback.success();
                return;
            } catch (Throwable error) {
                error.printStackTrace();
            }
        }
        fetchConfigAsync(apiUrl, configUrl(apiUrl), TempKey,
                new ConfigLoadCallbackImpl(apiUrl, callback, cache, activity, allowCachedConfig));
    }

    public void loadLiveConfig(boolean allowCached, LoadConfigCallback callback) {
        String url = (String) Hawk.get("live_api_url", "");
        if (url.isEmpty()) {
            url = (String) Hawk.get("api_url", "");
        }
        String liveApiUrl = url;
        if (liveApiUrl.isEmpty()) {
            callback.error("-1");
            return;
        }
        boolean managedLocal = LocalConfigSources.isManaged(App.getInstance(), liveApiUrl);
        String requestUrl = configUrl(liveApiUrl);
        String configKey = TempKey;
        File liveCache = new File(App.getInstance().getFilesDir().getAbsolutePath() + "/"
                + MD5.encode(liveApiUrl));
        LOG.i("echo-load live config ".concat(liveApiUrl));
        if (allowCached && !managedLocal && liveCache.exists()) {
            try {
                parseLiveConfigContent(liveApiUrl, liveCache);
                if (hasLiveConfigResult()) {
                    loadedLiveConfigUrl = liveApiUrl;
                    callback.success();
                    return;
                }
            } catch (Throwable error) {
                error.printStackTrace();
            }
        }
        fetchConfigAsync(liveApiUrl, requestUrl, configKey,
                new LiveConfigLoadCallbackImpl(liveApiUrl, callback, liveCache, managedLocal));
    }

    public Spider getCSP(SourceBean bean) {
        if (nodeSpiderFactory != null && isNodeJsSource(bean)) {
            currentPyKey = "";
            return nodeSpiderFactory.create(bean);
        }
        if (bean.getApi().endsWith(".js") || bean.getApi().contains(".js?")) {
            currentPyKey = "";
            return jsLoader().getSpider(bean.getKey(), bean.getApi(), bean.getExt(),
                    bean.getJar());
        }
        if (bean.getApi().contains(".py")) {
            currentPyKey = bean.getKey();
            pyLoader().setRecentPyKey(currentPyKey);
            return pyLoader().getSpider(bean.getKey(), bean.getApi(), bean.getExt());
        }
        currentPyKey = "";
        return jarLoader().getSpider(bean.getKey(), bean.getApi(), bean.getExt(), bean.getJar());
    }

    public Spider getPyCSP(String api) {
        currentLivePyKey = MD5.string2MD5(api);
        currentLiveSpider = api;
        return pyLoader().getSpider(currentLivePyKey, api, "");
    }

    public Spider getJsCSP(String api) {
        currentLiveSpider = api;
        return jsLoader().getSpider(MD5.string2MD5(api), api, "", "");
    }

    public Spider getLiveCSP(String api) {
        if (api.contains(".js")) {
            return getJsCSP(api);
        }
        return getPyCSP(api);
    }

    public void setNodeSpiderFactory(NodeSpiderFactory factory) {
        nodeSpiderFactory = factory;
    }

    public List getParseBeanList() {
        return parseBeanList;
    }

    public final void fetchConfigAsync(String apiUrl, String requestUrl, String configKey,
                                       ConfigFetchCallback callback) {
        configLoadExecutor.execute(new ConfigFetchRunnable(requestUrl, apiUrl, configKey,
                callback));
    }

    private final class ConfigLoadCallbackImpl implements ConfigFetchCallback {
        String apiUrl;
        LoadConfigCallback callback;
        File cache;
        Activity activity;
        boolean allowCachedConfig;

        ConfigLoadCallbackImpl(String apiUrl, LoadConfigCallback callback, File cache,
                               Activity activity, boolean allowCachedConfig) {
            this.apiUrl = apiUrl;
            this.callback = callback;
            this.cache = cache;
            this.activity = activity;
            this.allowCachedConfig = allowCachedConfig;
        }

        public void success(String body) {
            if (!apiUrl.equals(Hawk.get("api_url", ""))) {
                callback.error("\u63a5\u53e3\u5df2\u5207\u6362");
                return;
            }
            try {
                if (switchApiCollectionIfNeeded(apiUrl, body)) {
                    FileUtils.saveCache(cache, body);
                    loadConfig(false, callback, activity);
                } else {
                    clearApiLinesIfUnmatched(apiUrl);
                    parseJson(apiUrl, body);
                    FileUtils.saveCache(cache, body);
                    callback.success();
                }
            } catch (Throwable error) {
                error.printStackTrace();
                callback.error("\u914d\u7f6e\u89e3\u6790\u5931\u8d25");
            }
        }

        public void error(String message) {
            if (!apiUrl.equals(Hawk.get("api_url", ""))) {
                callback.error("\u63a5\u53e3\u5df2\u5207\u6362");
                return;
            }
            if (allowCachedConfig && cache.exists()) {
                try {
                    String text = readConfigFile(cache);
                    if (switchApiCollectionIfNeeded(apiUrl, text)) {
                        loadConfig(false, callback, activity);
                        return;
                    }
                    clearApiLinesIfUnmatched(apiUrl);
                    parseJson(apiUrl, text);
                    callback.success();
                    return;
                } catch (Throwable error) {
                    error.printStackTrace();
                }
            }
            callback.error("\u62c9\u53d6\u914d\u7f6e\u5931\u8d25\n" + message);
        }
    }

    private final class LiveConfigLoadCallbackImpl implements ConfigFetchCallback {
        String liveApiUrl;
        LoadConfigCallback callback;
        File liveCache;
        boolean managedLocal;

        LiveConfigLoadCallbackImpl(String liveApiUrl, LoadConfigCallback callback, File liveCache,
                                   boolean managedLocal) {
            this.liveApiUrl = liveApiUrl;
            this.callback = callback;
            this.liveCache = liveCache;
            this.managedLocal = managedLocal;
        }

        public void success(String body) {
            try {
                parseLiveConfigContent(liveApiUrl, body);
                if (!hasLiveConfigResult()) {
                    callback.error("\u76f4\u64ad\u914d\u7f6e\u89e3\u6790\u5931\u8d25");
                    return;
                }
                loadedLiveConfigUrl = liveApiUrl;
                FileUtils.saveCache(liveCache, body);
                callback.success();
            } catch (Throwable error) {
                error.printStackTrace();
                callback.error("\u76f4\u64ad\u914d\u7f6e\u89e3\u6790\u5931\u8d25");
            }
        }

        public void error(String message) {
            if (!managedLocal && liveCache.exists()) {
                try {
                    parseLiveConfigContent(liveApiUrl, liveCache);
                    if (hasLiveConfigResult()) {
                        loadedLiveConfigUrl = liveApiUrl;
                        callback.success();
                        return;
                    }
                } catch (Throwable error) {
                    error.printStackTrace();
                }
            }
            callback.error("\u76f4\u64ad\u914d\u7f6e\u62c9\u53d6\u5931\u8d25\n" + message);
        }
    }

    // ---- B5d: live text, loader/spider accessors and small helpers -----------

    public final synchronized IPyLoader pyLoader() {
        ExecutionGuard.require("python");
        IPyLoader loader = pyLoader;
        if (loader == null) {
            loader = new com.github.catvod.crawler.pyLoader();
            pyLoader = loader;
        }
        return loader;
    }

    public final synchronized JsLoader jsLoader() {
        ExecutionGuard.require("quickjs");
        JsLoader loader = jsLoader;
        if (loader == null) {
            loader = new JsLoader();
            jsLoader = loader;
        }
        return loader;
    }

    public void clearLoader() {
        JarLoader jar = jarLoader;
        if (jar != null) {
            jar.clear();
        }
        IPyLoader py = pyLoader;
        if (py != null) {
            py.clear();
        }
        JsLoader js = jsLoader;
        if (js != null) {
            js.clear();
        }
        synchronized (warmedSearchSpiderKeys) {
            warmedSearchSpiderKeys.clear();
        }
    }

    public void clearSpiderCache() {
        currentPyKey = "";
        currentLivePyKey = "";
        currentLiveSpider = "";
        clearLoader();
    }

    public final void addSuperParse() {
        ParseBean bean = new ParseBean();
        bean.setName("\u8d85\u7ea7\u89e3\u6790");
        bean.setUrl("SuperParse");
        bean.setExt("");
        bean.setType(4);
        parseBeanList.add(0, bean);
    }

    public void setDefaultParse(ParseBean parse) {
        ParseBean previous = mDefaultParse;
        if (previous != null) {
            previous.setDefault(false);
        }
        mDefaultParse = parse;
        Hawk.put("parse_default", parse.getName());
        parse.setDefault(true);
    }

    public final void loadProxyRules(JsonObject config) {
        if (!config.has("proxy")) {
            OkGoHelper.setProxyList((List) null);
            return;
        }
        try {
            OkGoHelper.setProxyList(ProxyRule.arrayFrom(config.get("proxy")));
        } catch (Throwable error) {
            error.printStackTrace();
            OkGoHelper.setProxyList((List) null);
        }
    }

    public String getDanmaku() {
        String value = danmaku;
        return value == null ? "" : value;
    }

    public JSONObject jsonExt(String url, LinkedHashMap headers, String flag) {
        return jarLoader().jsonExt(url, headers, flag);
    }

    public JSONObject jsonExtMix(String url, String a, String b, LinkedHashMap headers,
                                 String flag) {
        return jarLoader().jsonExtMix(url, a, b, headers, flag);
    }

    public IJKCode getIJKCodec(String name) {
        for (Object item : ijkCodes) {
            IJKCode codec = (IJKCode) item;
            if (codec.getName().equals(name)) {
                return codec;
            }
        }
        return (IJKCode) ijkCodes.get(0);
    }

    public IJKCode getCurrentIJKCode() {
        String name = (String) Hawk.get("ijk_codec", "\u786c\u89e3\u7801");
        return getIJKCodec(name);
    }

    public static byte[] getImgJar(String text) {
        Matcher matcher = RegexUtils.getPattern("[A-Za-z0-9]{8}\\*\\*").matcher(text);
        if (matcher.find()) {
            return Base64.decode(text.substring(text.indexOf(matcher.group()) + 10), 0);
        }
        return "".getBytes();
    }

    public List getChannelGroupList() {
        return liveChannelGroupList;
    }

    public JsonArray getConfigLives() {
        return configLives;
    }

    public ParseBean getDefaultParse() {
        return mDefaultParse;
    }

    public List getIjkCodes() {
        return ijkCodes;
    }

    public Map getMyHost() {
        return myHosts;
    }

    public String getSpider() {
        return spider;
    }

    public List getVipParseFlags() {
        return vipParseFlags;
    }

    public final void parseLiveText(String url, String text) {
        liveChannelGroupList.clear();
        liveSiteMap.clear();
        liveSpider = "";
        currentLiveSpider = "";
        currentLivePyKey = "";
        initLiveSettings();
        Hawk.put("live_group_list", new JsonArray());
        Hawk.put("epg_url", extractLiveTextEpg(text));
        Hawk.put("live_play_type", (Integer) Hawk.get("play_type", 2));
        Hawk.put("live_web_header", null);
        loadLives(TxtSubscribe.parseToJsonArray(text));
        LOG.i("echo-live-text-config-----------load:" + url);
    }

    public void setLiveJar(String url) {
        if (url.contains(".py")) {
            currentLivePyKey = MD5.string2MD5(url);
            pyLoader().getSpider(currentLivePyKey, url, "");
            pyLoader().setRecentPyKey(currentLivePyKey);
        } else if (url.contains(".js")) {
            jsLoader().getSpider(MD5.string2MD5(url), url, "", "");
        } else {
            jarLoader().setRecentJarKey(MD5.string2MD5(!url.isEmpty() ? url : liveSpider));
        }
        currentLiveSpider = url;
    }

    public final String getCurrentPyKey() {
        SourceBean source = getCurrentProxySource(new HashMap());
        if (source.getApi().contains(".py")) {
            if (!source.getKey().equals(currentPyKey)) {
                currentPyKey = source.getKey();
                pyLoader().getSpider(currentPyKey, source.getApi(), source.getExt());
                pyLoader().setRecentPyKey(currentPyKey);
            }
            return currentPyKey;
        }
        return currentPyKey;
    }

    public final LiveChannelItem findLiveChannel(ArrayList list, String name) {
        int size = list.size();
        int index = 0;
        while (index < size) {
            Object item = list.get(index);
            index++;
            LiveChannelItem channel = (LiveChannelItem) item;
            if (name != null && name.equals(channel.getChannelName())) {
                return channel;
            }
        }
        return null;
    }

    public static JsonElement groupSites(JsonObject config, String key) {
        if (config.has(key) && config.get(key).isJsonObject()) {
            return config.getAsJsonObject(key).get("sites");
        }
        return null;
    }

    public final boolean mergeLiveChannel(ArrayList list, LiveChannelItem channel) {
        LiveChannelItem existing = findLiveChannel(list, channel.getChannelName());
        if (existing == null) {
            list.add(channel);
            return true;
        }
        mergeLiveChannelUrls(existing, channel);
        return false;
    }

    public final void mergeLiveChannelUrls(LiveChannelItem target, LiveChannelItem source) {
        ArrayList urls = target.getChannelUrls();
        ArrayList names = target.getChannelSourceNames();
        if (urls == null) {
            urls = new ArrayList();
            target.setChannelUrls(urls);
        }
        if (names == null) {
            names = new ArrayList();
            target.setChannelSourceNames(names);
        }
        while (names.size() < urls.size()) {
            names.add("\u6e90" + Integer.toString(names.size() + 1));
        }
        ArrayList sourceUrls = source.getChannelUrls();
        ArrayList sourceNames = source.getChannelSourceNames();
        if (sourceUrls == null) {
            return;
        }
        for (int i = 0; i < sourceUrls.size(); i++) {
            String url = (String) sourceUrls.get(i);
            if (!urls.contains(url)) {
                urls.add(url);
                boolean named = sourceNames != null && i < sourceNames.size();
                if (named) {
                    names.add((String) sourceNames.get(i));
                }
                if (!named) {
                    names.add("\u6e90" + Integer.toString(names.size() + 1));
                }
            }
        }
        target.setChannelUrls(urls);
        target.setChannelSourceNames(names);
    }

    public final String extractLiveTextEpg(String text) {
        if (text == null) {
            return "";
        }
        String[] lines = text.replace("\r\n", "\n").replace('\r', '\n').split("\n");
        for (int i = 0; i < lines.length; i++) {
            String line = lines[i].trim();
            if (line.startsWith("\ufeff")) {
                line = line.substring(1).trim();
            }
            if (line.startsWith("#EXTM3U")) {
                String epg = extractQuotedAttr(line, "x-tvg-url");
                if (epg.isEmpty()) {
                    epg = extractQuotedAttr(line, "tvg-url");
                }
                return epg.isEmpty() ? extractQuotedAttr(line, "url-tvg") : epg;
            }
        }
        return "";
    }

    public List getPySiteKeys() {
        LinkedHashSet keys = new LinkedHashSet();
        for (Object item : getSourceBeanList()) {
            SourceBean bean = (SourceBean) item;
            String api = bean.getApi();
            if (api != null && api.contains(".py")) {
                keys.add(bean.getKey());
            }
        }
        for (Object entry : liveSiteMap.entrySet()) {
            Map.Entry row = (Map.Entry) entry;
            if (DefaultConfig.safeJsonString((JsonObject) row.getValue(), "api", "")
                    .contains(".py")) {
                keys.add((String) row.getKey());
            }
        }
        return new ArrayList(keys);
    }

    public final void parseLiveConfigContent(String url, File file) throws java.io.IOException {
        BufferedReader reader = new BufferedReader(
                new InputStreamReader(new FileInputStream(file), "UTF-8"));
        StringBuilder text = new StringBuilder();
        while (true) {
            String line = reader.readLine();
            if (line != null) {
                text.append(line.concat("\n"));
            } else {
                reader.close();
                parseLiveConfigContent(url, text.toString());
                return;
            }
        }
    }

    public final void parseLiveConfigContent(String url, String content) {
        String trimmed = trimJsonObject(content);
        if (!TextUtils.isEmpty(trimmed)) {
            try {
                JsonObject root = (JsonObject) gson.fromJson(trimmed, JsonObject.class);
                if (root != null && root.has("lives")) {
                    parseLiveJson(url, trimmed);
                    return;
                }
            } catch (Throwable ignored) {
            }
        }
        if (isLiveJsonContent(content)) {
            parseLiveJson(url, trimmed);
        } else {
            parseLiveText(url, content);
        }
    }

    public void loadLives(JsonArray lives) {
        liveChannelGroupList.clear();
        Iterator groups = lives.iterator();
        int groupIndex = 0;
        int channelNum = 0;
        while (groups.hasNext()) {
            Object nextGroup = groups.next();
            JsonElement groupElement = (JsonElement) nextGroup;
            LiveChannelGroup group = new LiveChannelGroup();
            group.setLiveChannels(new ArrayList());
            int nextGroupIndex = groupIndex + 1;
            group.setGroupIndex(groupIndex);
            JsonObject groupJson = (JsonObject) groupElement;
            String[] parts = groupJson.get("group").getAsString().trim().split("_", 2);
            group.setGroupName(parts[0]);
            if (parts.length > 1) {
                group.setGroupPassword(parts[1]);
            } else {
                group.setGroupPassword("");
            }
            Iterator channels = groupJson.get("channels").getAsJsonArray().iterator();
            int channelIndex = 0;
            while (channels.hasNext()) {
                Object nextChannel = channels.next();
                JsonObject channelJson = (JsonObject) (JsonElement) nextChannel;
                LiveChannelItem item = new LiveChannelItem();
                item.setChannelName(channelJson.get("name").getAsString().trim());
                item.setChannelLogo(DefaultConfig.safeJsonString(channelJson, "logo", ""));
                item.setChannelEpg(DefaultConfig.safeJsonString(channelJson, "epg", ""));
                item.setChannelUa(DefaultConfig.safeJsonString(channelJson, "ua", ""));
                item.setChannelClick(DefaultConfig.safeJsonString(channelJson, "click", ""));
                item.setChannelFormat(DefaultConfig.safeJsonString(channelJson, "format", ""));
                item.setChannelOrigin(DefaultConfig.safeJsonString(channelJson, "origin", ""));
                item.setChannelReferer(DefaultConfig.safeJsonString(channelJson, "referer", ""));
                item.setChannelTvgId(DefaultConfig.safeJsonString(channelJson, "tvg-id", ""));
                item.setChannelTvgName(DefaultConfig.safeJsonString(channelJson, "tvg-name", ""));
                if (channelJson.has("parse")) {
                    try {
                        item.setChannelParse(Integer.valueOf(channelJson.get("parse").getAsInt()));
                    } catch (Throwable ignored) {
                    }
                }
                if (channelJson.has("catchup")) {
                    JsonObject catchup = new JsonObject();
                    if (channelJson.get("catchup").isJsonObject()) {
                        catchup = channelJson.getAsJsonObject("catchup");
                    } else {
                        catchup.addProperty("type", channelJson.get("catchup").getAsString());
                        if (channelJson.has("catchup-source")) {
                            catchup.addProperty("source",
                                    channelJson.get("catchup-source").getAsString());
                        }
                        if (channelJson.has("catchup-replace")) {
                            catchup.addProperty("replace",
                                    channelJson.get("catchup-replace").getAsString());
                        }
                    }
                    item.setChannelCatchup(catchup);
                }
                if (channelJson.has("header") && channelJson.get("header").isJsonObject()) {
                    JsonObject headerJson = channelJson.getAsJsonObject("header");
                    HashMap header = new HashMap();
                    Iterator entries = headerJson.entrySet().iterator();
                    while (entries.hasNext()) {
                        Object nextEntry = entries.next();
                        Map.Entry entry = (Map.Entry) nextEntry;
                        header.put((String) entry.getKey(),
                                ((JsonElement) entry.getValue()).getAsString());
                    }
                    item.setChannelHeader(header);
                }
                ArrayList urls = DefaultConfig.safeJsonStringList(channelJson, "urls");
                ArrayList names = new ArrayList();
                ArrayList urlList = new ArrayList();
                int size = urls.size();
                int nameIndex = 1;
                int i = 0;
                while (i < size) {
                    Object nextUrl = urls.get(i);
                    i++;
                    String url = (String) nextUrl;
                    String[] split = url.split("\\$", 2);
                    urlList.add(split[0]);
                    if (split.length > 1) {
                        names.add(split[1]);
                    } else {
                        names.add("\u6e90" + Integer.toString(nameIndex));
                    }
                    nameIndex++;
                }
                item.setChannelSourceNames(names);
                item.setChannelUrls(urlList);
                if (mergeLiveChannel(group.getLiveChannels(), item)) {
                    item.setChannelIndex(channelIndex);
                    channelNum++;
                    item.setChannelNum(channelNum);
                    channelIndex++;
                }
            }
            liveChannelGroupList.add(group);
            groupIndex = nextGroupIndex;
        }
    }

    public final void loadDefaultConfig() {
        JsonObject config = (JsonObject) gson.fromJson("{\"ijk\":[{\"options\":[{\"name\":\"opensles\",\"category\":4,\"value\":\"0\"},{\"name\":\"framedrop\",\"category\":4,\"value\":\"1\"},{\"name\":\"soundtouch\",\"category\":4,\"value\":\"1\"},{\"name\":\"start-on-prepared\",\"category\":4,\"value\":\"1\"},{\"name\":\"fflags\",\"category\":1,\"value\":\"fastseek\"},{\"name\":\"skip_loop_filter\",\"category\":2,\"value\":\"48\"},{\"name\":\"reconnect\",\"category\":1,\"value\":\"1\"},{\"name\":\"enable-accurate-seek\",\"category\":4,\"value\":\"0\"},{\"name\":\"mediacodec\",\"category\":4,\"value\":\"0\"},{\"name\":\"mediacodec-all-videos\",\"category\":4,\"value\":\"0\"},{\"name\":\"mediacodec-auto-rotate\",\"category\":4,\"value\":\"0\"},{\"name\":\"mediacodec-handle-resolution-change\",\"category\":4,\"value\":\"0\"},{\"name\":\"mediacodec-hevc\",\"category\":4,\"value\":\"0\"},{\"name\":\"max-buffer-size\",\"category\":4,\"value\":\"15728640\"}],\"group\":\"软解码\"},{\"options\":[{\"name\":\"opensles\",\"category\":4,\"value\":\"0\"},{\"name\":\"framedrop\",\"category\":4,\"value\":\"1\"},{\"name\":\"soundtouch\",\"category\":4,\"value\":\"1\"},{\"name\":\"start-on-prepared\",\"category\":4,\"value\":\"1\"},{\"name\":\"fflags\",\"category\":1,\"value\":\"fastseek\"},{\"name\":\"skip_loop_filter\",\"category\":2,\"value\":\"48\"},{\"name\":\"reconnect\",\"category\":1,\"value\":\"1\"},{\"name\":\"enable-accurate-seek\",\"category\":4,\"value\":\"0\"},{\"name\":\"mediacodec\",\"category\":4,\"value\":\"1\"},{\"name\":\"mediacodec-all-videos\",\"category\":4,\"value\":\"1\"},{\"name\":\"mediacodec-auto-rotate\",\"category\":4,\"value\":\"1\"},{\"name\":\"mediacodec-handle-resolution-change\",\"category\":4,\"value\":\"1\"},{\"name\":\"mediacodec-hevc\",\"category\":4,\"value\":\"1\"},{\"name\":\"max-buffer-size\",\"category\":4,\"value\":\"15728640\"}],\"group\":\"硬解码\"}],\"ads\":[\"mimg.0c1q0l.cn\",\"www.googletagmanager.com\",\"www.google-analytics.com\",\"mc.usihnbcq.cn\",\"mg.g1mm3d.cn\",\"mscs.svaeuzh.cn\",\"cnzz.hhttm.top\",\"tp.vinuxhome.com\",\"cnzz.mmstat.com\",\"www.baihuillq.com\",\"s23.cnzz.com\",\"z3.cnzz.com\",\"c.cnzz.com\",\"stj.v1vo.top\",\"z12.cnzz.com\",\"img.mosflower.cn\",\"tips.gamevvip.com\",\"ehwe.yhdtns.com\",\"xdn.cqqc3.com\",\"www.jixunkyy.cn\",\"sp.chemacid.cn\",\"hm.baidu.com\",\"s9.cnzz.com\",\"z6.cnzz.com\",\"um.cavuc.com\",\"mav.mavuz.com\",\"wofwk.aoidf3.com\",\"z5.cnzz.com\",\"xc.hubeijieshikj.cn\",\"tj.tianwenhu.com\",\"xg.gars57.cn\",\"k.jinxiuzhilv.com\",\"cdn.bootcss.com\",\"ppl.xunzhuo123.com\",\"xomk.jiangjunmh.top\",\"img.xunzhuo123.com\",\"z1.cnzz.com\",\"s13.cnzz.com\",\"xg.huataisangao.cn\",\"z7.cnzz.com\",\"xg.huataisangao.cn\",\"z2.cnzz.com\",\"s96.cnzz.com\",\"q11.cnzz.com\",\"thy.dacedsfa.cn\",\"xg.whsbpw.cn\",\"s19.cnzz.com\",\"z8.cnzz.com\",\"s4.cnzz.com\",\"f5w.as12df.top\",\"ae01.alicdn.com\",\"www.92424.cn\",\"k.wudejia.com\",\"vivovip.mmszxc.top\",\"qiu.xixiqiu.com\",\"cdnjs.hnfenxun.com\",\"cms.qdwght.com\"]}", JsonObject.class);
        if (AdBlocker.isEmpty()) {
            for (Object item : config.getAsJsonArray("ads")) {
                AdBlocker.addAdHost(((JsonElement) item).getAsString());
            }
        }
        if (ijkCodes == null) {
            ijkCodes = new ArrayList();
            String selected = (String) Hawk.get("ijk_codec", "\u786c\u89e3\u7801");
            Iterator codecs = config.get("ijk").getAsJsonArray().iterator();
            boolean matched = false;
            while (codecs.hasNext()) {
                JsonObject codec = (JsonObject) (JsonElement) codecs.next();
                String name = codec.get("group").getAsString();
                LinkedHashMap options = new LinkedHashMap();
                Iterator items = codec.get("options").getAsJsonArray().iterator();
                while (items.hasNext()) {
                    JsonObject option = (JsonObject) (JsonElement) items.next();
                    options.put(option.get("category").getAsString() + "|"
                            + option.get("name").getAsString(), option.get("value").getAsString());
                }
                IJKCode code = new IJKCode();
                code.setName(name);
                code.setOption(options);
                if (name.equals(selected) || TextUtils.isEmpty(selected)) {
                    code.selected(true);
                    matched = true;
                    selected = name;
                } else {
                    code.selected(false);
                }
                ijkCodes.add(code);
            }
            if (!matched && ijkCodes.size() > 0) {
                ((IJKCode) ijkCodes.get(0)).selected(true);
            }
        }
        LOG.i("echo-default-config-----------load");
    }

    public final void parseJson(String url, String body) {
        resetConfigData();
        JsonObject root = (JsonObject) gson.fromJson(body, JsonObject.class);
        SourceBean home = null;
        WebSniffRules.load(root.has("rules") && root.get("rules").isJsonArray()
                ? root.getAsJsonArray("rules") : null,
                root.has("ads") && root.get("ads").isJsonArray()
                        ? root.getAsJsonArray("ads") : null);
        spider = DefaultConfig.safeJsonString(root, "spider", "");
        jarCache = DefaultConfig.safeJsonString(root, "jarCache", "true");
        danmaku = DefaultConfig.safeJsonString(root, "danmaku", "");
        configLives = root.has("lives") && root.get("lives").isJsonArray()
                ? root.getAsJsonArray("lives") : null;
        wallpaper = DefaultConfig.safeJsonString(root, "wallpaper", "");
        logo = DefaultConfig.safeJsonString(root, "logo", "");
        for (Object entry : root.get("sites").getAsJsonArray()) {
            JsonObject site = (JsonObject) entry;
            if (site.has("key") && site.has("type") && site.has("api")) {
                SourceBean bean = new SourceBean();
                String key = site.get("key").getAsString().trim();
                bean.setKey(key);
                bean.setName(site.has("name") ? site.get("name").getAsString().trim() : key);
                bean.setType(site.get("type").getAsInt());
                bean.setApi(site.get("api").getAsString().trim());
                bean.setSearchable(DefaultConfig.safeJsonInt(site, "searchable", 1));
                bean.setQuickSearch(DefaultConfig.safeJsonInt(site, "quickSearch", 1));
                bean.setPush(DefaultConfig.safeJsonInt(site, "push", 0));
                bean.setIndexs(DefaultConfig.safeJsonInt(site, "indexs", 0));
                bean.setChangeable(DefaultConfig.safeJsonInt(site, "changeable", 1));
                if (key.startsWith("py_")) {
                    bean.setFilterable(1);
                } else {
                    bean.setFilterable(DefaultConfig.safeJsonInt(site, "filterable", 1));
                }
                bean.setPlayerUrl(DefaultConfig.safeJsonString(site, "playUrl", ""));
                bean.setExt(DefaultConfig.safeJsonString(site, "ext", ""));
                bean.setJar(DefaultConfig.safeJsonString(site, "jar", ""));
                bean.setPlayerType(DefaultConfig.safeJsonInt(site, "playerType", -1));
                bean.setCategories(DefaultConfig.safeJsonStringList(site, "categories"));
                bean.setTimeout(DefaultConfig.safeJsonInt(site, "timeout", 0));
                bean.setClickSelector(DefaultConfig.safeJsonString(site, "click", ""));
                bean.setStyle(DefaultConfig.safeJsonString(site, "style", ""));
                bean.setCategory(DefaultConfig.safeJsonString(site, "category", ""));
                bean.setGenre(DefaultConfig.safeJsonString(site, "genre", ""));
                bean.setHide(DefaultConfig.safeJsonInt(site, "hide", 0));
                bean.setHeader(DefaultConfig.safeJsonString(site, "header", ""));
                if (home == null || (home.getHide() == 1 && bean.getHide() != 1)) {
                    home = bean;
                }
                sourceBeanList.put(key, bean);
            } else {
                LOG.i("echo-skip incomplete site config: " + site);
            }
        }
        if (sourceBeanList.size() > 0) {
            SourceBean stored = getSource((String) Hawk.get("home_api", ""));
            if (stored == null) {
                setSourceBean(home);
            } else {
                setSourceBean(stored);
            }
        }
        vipParseFlags = DefaultConfig.safeJsonStringList(root, "flags");
        parseBeanList.clear();
        if (root.has("parses")) {
            Iterator parses = root.get("parses").getAsJsonArray().iterator();
            while (parses.hasNext()) {
                JsonObject parse = (JsonObject) (JsonElement) parses.next();
                ParseBean bean = new ParseBean();
                bean.setName(parse.get("name").getAsString().trim());
                bean.setUrl(parse.get("url").getAsString().trim());
                bean.setClick(DefaultConfig.safeJsonString(parse, "click", ""));
                bean.setExt(parse.has("ext") ? parse.get("ext").getAsJsonObject().toString() : "");
                bean.setType(DefaultConfig.safeJsonInt(parse, "type", 0));
                parseBeanList.add(bean);
            }
            if (!parseBeanList.isEmpty()) {
                addSuperParse();
            }
        }
        if (parseBeanList.size() > 0) {
            String defaultParse = (String) Hawk.get("parse_default", "");
            if (!TextUtils.isEmpty(defaultParse)) {
                for (Object item : parseBeanList) {
                    ParseBean bean = (ParseBean) item;
                    if (bean.getName().equals(defaultParse)) {
                        setDefaultParse(bean);
                    }
                }
            }
            if (mDefaultParse == null) {
                setDefaultParse((ParseBean) parseBeanList.get(0));
            }
        }
        String liveUrl = (String) Hawk.get("live_api_url", "");
        if (liveUrl.isEmpty() || url.equals(liveUrl)) {
            LOG.i("echo-load-config_live");
            initLiveSettings();
            if (root.has("lives")) {
                JsonArray lives = root.get("lives").getAsJsonArray();
                int index = getLiveGroupIndex();
                if (index > lives.size() - 1) {
                    index = 0;
                }
                Hawk.put("live_group_list", lives);
                try {
                    ArrayList items = new ArrayList();
                    for (int i = 0; i < lives.size(); i++) {
                        JsonObject group = lives.get(i).getAsJsonObject();
                        String name = group.has("name")
                                ? group.get("name").getAsString() : "\u7ebf\u8def" + (i + 1);
                        LiveSettingItem item = new LiveSettingItem();
                        item.setItemIndex(i);
                        item.setItemName(name);
                        items.add(item);
                    }
                    ((LiveSettingGroup) liveSettingGroupList.get(5)).setLiveSettingItems(items);
                } catch (Exception error) {
                    error.printStackTrace();
                }
                loadLiveApi(lives.get(index).getAsJsonObject());
            }
        }
        myHosts = new HashMap();
        if (root.has("hosts")) {
            JsonArray hosts = root.getAsJsonArray("hosts");
            for (int i = 0; i < hosts.size(); i++) {
                String[] parts = hosts.get(i).getAsString().split("=", 2);
                if (parts.length == 2) {
                    myHosts.put(parts[0], parts[1]);
                }
            }
        }
        loadProxyRules(root);
        if (root.has("rules")) {
            VideoParseRuler.clearRule();
        }
        if (root.has("rules") && root.get("rules").isJsonArray()) {
            Iterator groups = root.getAsJsonArray("rules").iterator();
            while (groups.hasNext()) {
                JsonObject group = (JsonObject) (JsonElement) groups.next();
                if (group.isJsonObject()) {
                    if (group.has("host") && group.get("host").isJsonPrimitive()) {
                        String host = group.get("host").getAsString();
                        if (group.has("rule") && group.get("rule").isJsonArray()) {
                            ArrayList rules = new ArrayList();
                            Iterator ruleItems = group.getAsJsonArray("rule").iterator();
                            while (ruleItems.hasNext()) {
                                JsonElement rule = (JsonElement) ruleItems.next();
                                if (rule.isJsonPrimitive()) {
                                    rules.add(rule.getAsString());
                                }
                            }
                            if (rules.size() > 0) {
                                VideoParseRuler.addHostRule(host, rules);
                            }
                        }
                        if (group.has("filter") && group.get("filter").isJsonArray()) {
                            ArrayList filters = new ArrayList();
                            Iterator filterItems = group.getAsJsonArray("filter").iterator();
                            while (filterItems.hasNext()) {
                                JsonElement filter = (JsonElement) filterItems.next();
                                if (filter.isJsonPrimitive()) {
                                    filters.add(filter.getAsString());
                                }
                            }
                            if (filters.size() > 0) {
                                VideoParseRuler.addHostFilter(host, filters);
                            }
                        }
                    }
                    if (group.has("hosts") && group.get("hosts").isJsonArray()
                            && group.has("regex") && group.get("regex").isJsonArray()) {
                        ArrayList regexRules = new ArrayList();
                        ArrayList regexAd = new ArrayList();
                        Iterator regexItems = group.getAsJsonArray("regex").iterator();
                        while (regexItems.hasNext()) {
                            JsonElement regex = (JsonElement) regexItems.next();
                            if (regex.isJsonPrimitive()) {
                                String text = regex.getAsString();
                                if (M3u8.isAd(text)) {
                                    regexAd.add(text);
                                } else {
                                    regexRules.add(text);
                                }
                            }
                        }
                        Iterator hostItems = group.getAsJsonArray("hosts").iterator();
                        while (hostItems.hasNext()) {
                            JsonElement hostCell = (JsonElement) hostItems.next();
                            if (hostCell.isJsonPrimitive()) {
                                String host = hostCell.getAsString();
                                VideoParseRuler.addHostRule(host, regexRules);
                                VideoParseRuler.addHostRegex(host, regexAd);
                            }
                        }
                    }
                    if (group.has("hosts") && group.get("hosts").isJsonArray()
                            && group.has("script") && group.get("script").isJsonArray()) {
                        ArrayList scripts = new ArrayList();
                        Iterator scriptItems = group.getAsJsonArray("script").iterator();
                        while (scriptItems.hasNext()) {
                            JsonElement script = (JsonElement) scriptItems.next();
                            if (script.isJsonPrimitive()) {
                                scripts.add(script.getAsString());
                            }
                        }
                        Iterator hostItems = group.getAsJsonArray("hosts").iterator();
                        while (hostItems.hasNext()) {
                            JsonElement hostCell = (JsonElement) hostItems.next();
                            if (hostCell.isJsonPrimitive()) {
                                VideoParseRuler.addHostScript(hostCell.getAsString(), scripts);
                            }
                        }
                    }
                }
            }
        }
        if (root.has("doh")) {
            String doh = root.getAsJsonArray("doh").toString();
            if (!((String) Hawk.get("doh_json", "")).equals(doh)) {
                Hawk.put("doh_url", 0);
                Hawk.put("doh_json", doh);
            }
        } else {
            Hawk.put("doh_json", "");
        }
        OkGoHelper.setDnsList();
        LOG.i("echo-api-config-----------load");
        if (root.has("ads") && root.get("ads").isJsonArray()) {
            Iterator ads = root.getAsJsonArray("ads").iterator();
            while (ads.hasNext()) {
                JsonElement ad = (JsonElement) ads.next();
                if (ad.isJsonPrimitive() && !AdBlocker.hasHost(ad.getAsString())) {
                    AdBlocker.addAdHost(ad.getAsString());
                }
            }
        }
    }
}
