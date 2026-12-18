// Partial owner source for the S1-4b search entry and the S1-6 callback/parse chain.
//
// The build compiles this file and splices only the members listed in
// patch_core13.SEARCH_METHODS into the reference Smali; every other
// SourceViewModel member, field and annotation stays byte-identical. The
// hasPlayableDetail body compiles here as well but is spliced only after all
// existing stages (including VodInfo), per patch_core13.PLAYABLEDETAIL_METHODS.
// Declarations
// whose bodies throw AssertionError are compile-only stubs so javac can check the
// migrated bodies against the fixed ABI of the shipped class.
package com.github.tvbox.osc.viewmodel;

import android.os.Handler;
import android.os.Looper;
import android.text.TextUtils;
import androidx.lifecycle.MutableLiveData;
import androidx.lifecycle.ViewModel;
import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.base.App;
import android.util.Base64;
import com.github.catvod.net.OkHttp;
import com.github.tvbox.osc.bean.AbsJson;
import com.github.tvbox.osc.bean.AbsSortJson;
import com.github.tvbox.osc.bean.AbsSortXml;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.bean.Movie$Video;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean;
import com.github.tvbox.osc.bean.MovieSort$SortData;
import com.github.tvbox.osc.bean.MovieSort$SortFilter;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.event.RefreshEvent;
import com.github.tvbox.osc.player.thirdparty.RemoteTVBox;
import com.github.tvbox.osc.util.DefaultConfig;
import com.github.tvbox.osc.util.FileUtils;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.MD5;
import com.github.tvbox.osc.util.thunder.Thunder;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.reflect.TypeToken;
import com.lzy.okgo.OkGo;
import com.lzy.okgo.request.GetRequest;
import com.lzy.okgo.request.base.Request;
import com.orhanobut.hawk.Hawk;
import com.thoughtworks.xstream.XStream;
import com.thoughtworks.xstream.io.xml.DomDriver;
import java.io.UnsupportedEncodingException;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executor;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.greenrobot.eventbus.EventBus;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

public class SourceViewModel extends ViewModel {

    public Gson gson = new Gson();

    public MutableLiveData actionResult = new MutableLiveData();

    public MutableLiveData detailFallbackSearchResult = new MutableLiveData();

    public MutableLiveData detailResult = new MutableLiveData();

    public MutableLiveData listResult = new MutableLiveData();

    public MutableLiveData playResult = new MutableLiveData();

    public MutableLiveData quickSearchResult = new MutableLiveData();

    public MutableLiveData searchResult = new MutableLiveData();

    public MutableLiveData sortResult = new MutableLiveData();

    public final Handler mainHandler = new Handler(Looper.getMainLooper());

    public static final ExecutorService httpPrepareThreadPool = Executors.newFixedThreadPool(3);

    public static final ConcurrentHashMap extendCache = new ConcurrentHashMap();

    public static final Map sortCache = new SourceViewModel$1(5, 0.75f, true);

    public static final ExecutorService spThreadPool = Executors.newSingleThreadExecutor();

    public final Map listTasks = new ConcurrentHashMap();

    public final Map sortTasks = new ConcurrentHashMap();

    public final AtomicInteger playRequestSeq = new AtomicInteger();

    public boolean resolvePushDetails = true;

    public final AbsXml json(MutableLiveData result, String body, String sourceKey) {
        return json(result, body, sourceKey, "");
    }

    public final AbsXml json(MutableLiveData result, String body, String sourceKey, String searchToken) {
        try {
            TypeToken<AbsJson> token = new SourceViewModel$27(this);
            AbsJson parsed = gson.fromJson(body, token.getType());
            AbsXml absXml = parsed.toAbsXml();
            absXml(absXml, sourceKey, searchToken);
            trace("parse", ApiConfig.get().getSource(sourceKey), "JSON\u89e3\u6790\u7ed3\u679c", summarizeXml(absXml));
            if (searchResult == result) {
                EventBus.getDefault().post(new RefreshEvent(6, absXml));
                return absXml;
            }
            if (quickSearchResult == result) {
                postSearchResult(result, absXml);
                EventBus.getDefault().post(new RefreshEvent(7, absXml));
                return absXml;
            }
            if (result != null) {
                if (result == detailResult) {
                    AbsXml checked = checkPush(absXml);
                    checkThunder(checked, 0);
                    return checked;
                }
                postSearchResult(result, absXml);
            }
            return absXml;
        } catch (Throwable failure) {
            LOG.trace("parse", sourceKey, null, "JSON\u89e3\u6790\u5f02\u5e38",
                    failure.getClass().getSimpleName() + ":" + safe(failure.getMessage()));
            if (searchResult == result || quickSearchResult == result || detailFallbackSearchResult == result) {
                postEmptySearchResult(result, sourceKey, searchToken);
            } else if (result != null) {
                if (result == detailResult) {
                    AbsXml empty = new AbsXml();
                    empty.sourceKey = sourceKey;
                    result.postValue(empty);
                } else {
                    result.postValue(null);
                }
            }
            return null;
        }
    }

    public final AbsXml xml(MutableLiveData result, String body, String sourceKey) {
        return xml(result, body, sourceKey, "");
    }

    public final AbsXml xml(MutableLiveData result, String body, String sourceKey, String searchToken) {
        try {
            XStream xStream = new XStream(new DomDriver());
            xStream.autodetectAnnotations(true);
            xStream.processAnnotations(AbsXml.class);
            xStream.ignoreUnknownElements();
            String payload = body;
            if (payload.contains("<year></year>")) {
                payload = payload.replace("<year></year>", "<year>0</year>");
            }
            if (payload.contains("<state></state>")) {
                payload = payload.replace("<state></state>", "<state>0</state>");
            }
            AbsXml absXml = (AbsXml) xStream.fromXML(payload);
            absXml(absXml, sourceKey, searchToken);
            trace("parse", ApiConfig.get().getSource(sourceKey), "XML\u89e3\u6790\u7ed3\u679c", summarizeXml(absXml));
            if (searchResult == result) {
                EventBus.getDefault().post(new RefreshEvent(6, absXml));
                return absXml;
            }
            if (quickSearchResult == result) {
                postSearchResult(result, absXml);
                EventBus.getDefault().post(new RefreshEvent(7, absXml));
                return absXml;
            }
            if (result != null) {
                if (result == detailResult) {
                    AbsXml checked = checkPush(absXml);
                    checkThunder(checked, 0);
                    return checked;
                }
                postSearchResult(result, absXml);
            }
            return absXml;
        } catch (Throwable failure) {
            LOG.trace("parse", sourceKey, null, "XML\u89e3\u6790\u5f02\u5e38",
                    failure.getClass().getSimpleName() + ":" + safe(failure.getMessage()));
            if (searchResult == result || quickSearchResult == result || detailFallbackSearchResult == result) {
                postEmptySearchResult(result, sourceKey, searchToken);
            } else if (result != null) {
                if (result == detailResult) {
                    AbsXml empty = new AbsXml();
                    empty.sourceKey = sourceKey;
                    result.postValue(empty);
                } else {
                    result.postValue(null);
                }
            }
            return null;
        }
    }

    public final void absXml(AbsXml absXml, String sourceKey, String searchToken) {
        absXml.sourceKey = sourceKey;
        absXml.searchToken = searchToken;
        Movie movie = absXml.movie;
        if (movie != null && movie.videoList != null) {
            for (Movie$Video video : movie.videoList) {
                Movie$Video$UrlBean urlBean = video.urlBean;
                if (urlBean != null && urlBean.infoList != null) {
                    for (Movie$Video$UrlBean$UrlInfo urlInfo : urlBean.infoList) {
                        String[] parts = urlInfo.urls.contains("#")
                                ? urlInfo.urls.split("#") : new String[]{urlInfo.urls};
                        List<Movie$Video$UrlBean$UrlInfo$InfoBean> beans = new ArrayList<>();
                        for (String part : parts) {
                            String[] fields = part.split("\\$", 2);
                            if (fields.length >= 2) {
                                beans.add(new Movie$Video$UrlBean$UrlInfo$InfoBean(fields[0], fields[1]));
                            } else if (fields.length > 0) {
                                beans.add(new Movie$Video$UrlBean$UrlInfo$InfoBean(
                                        String.valueOf(beans.size() + 1), fields[0]));
                            }
                        }
                        urlInfo.beanList = beans;
                    }
                }
                video.sourceKey = sourceKey;
            }
        }
    }

    public final String tryMinifyJson(String body) {
        String text = body;
        try {
            text = body.trim();
            JsonElement element = JsonParser.parseString(text);
            return gson.toJson(element);
        } catch (Throwable failure) {
            return text;
        }
    }

    public final void postSearchResult(MutableLiveData result, AbsXml absXml) {
        if (result == detailFallbackSearchResult) {
            mainHandler.post(new SourceViewModel$28(this, result, absXml));
            return;
        }
        result.postValue(absXml);
    }

    public final void postEmptySearchResult(MutableLiveData result, String sourceKey, String searchToken) {
        AbsXml empty = new AbsXml();
        empty.sourceKey = sourceKey;
        empty.searchToken = searchToken;
        if (searchResult == result) {
            EventBus.getDefault().post(new RefreshEvent(6, empty));
            return;
        }
        if (quickSearchResult == result) {
            postSearchResult(result, empty);
            EventBus.getDefault().post(new RefreshEvent(7, empty));
            return;
        }
        if (result != null) {
            postSearchResult(result, empty);
        }
    }

    public final boolean hasPlayableDetail(AbsXml absXml) {
        if (absXml != null && absXml.movie != null && absXml.movie.videoList != null
                && !absXml.movie.videoList.isEmpty()) {
            Movie$Video video = (Movie$Video) absXml.movie.videoList.get(0);
            if (video != null && video.urlBean != null && video.urlBean.infoList != null) {
                for (Movie$Video$UrlBean$UrlInfo urlInfo : video.urlBean.infoList) {
                    if (urlInfo != null && urlInfo.beanList != null) {
                        for (Movie$Video$UrlBean$UrlInfo$InfoBean bean : urlInfo.beanList) {
                            if (bean != null && !TextUtils.isEmpty(bean.url)) {
                                return true;
                            }
                        }
                    }
                }
            }
        }
        return false;
    }

    // ---- B1a: list / sort / home recommendation chain ----

    public void getSort(String sourceKey) {
        long startedAt = System.currentTimeMillis();
        LOG.trace("sort", sourceKey, null, "开始", "method=homeContent sourceKey=" + sourceKey);
        if (sourceKey == null) {
            LOG.trace("sort", null, null, "结束",
                    "reason=sourceKey-null elapsedMs=" + (System.currentTimeMillis() - startedAt));
            postSortResult(null, null);
            return;
        }
        cancelSort(sourceKey);
        SourceBean sourceBean = ApiConfig.get().getSource(sourceKey);
        if (sourceBean == null) {
            LOG.i("echo--getSort-source-null--".concat(sourceKey));
            postSortResult(sourceKey, null);
            trace("sort", null, "结束",
                    "reason=source-null elapsedMs=" + (System.currentTimeMillis() - startedAt));
            return;
        }
        trace("sort", sourceBean, "开始",
                "type=" + sourceBean.getType() + " api=" + safe(sourceBean.getApi()));
        if (sourceBean.getName().length() <= 3 && sourceBean.getName().endsWith("搜")) {
            postSortResult(sourceKey, null);
            return;
        }
        if (!shouldBypassSortCache(sourceKey, sourceBean)) {
            AbsSortXml cached = (AbsSortXml) sortCache.get(sourceKey);
            if (cached != null) {
                boolean usable;
                if (((Integer) Hawk.get("home_rec", 1)).intValue() == 1) {
                    usable = cached.videoList != null && !cached.videoList.isEmpty();
                } else {
                    usable = true;
                }
                if (usable) {
                    attachSortSource(sourceKey, cached);
                    postSortResult(sourceKey, cached);
                    trace("sort", sourceBean, "缓存",
                            summarizeSort(cached) + " elapsedMs="
                                    + (System.currentTimeMillis() - startedAt));
                    return;
                }
            }
        }
        int type = sourceBean.getType();
        if (usesSpider(sourceBean)) {
            Future future = httpPrepareThreadPool.submit(
                    new SourceViewModel$2(this, sourceBean, startedAt, sourceKey));
            sortTasks.put(sourceKey, future);
            return;
        }
        if (type == 0 || type == 1) {
            Request request = OkGo.get(sourceBean.getApi());
            request = request.tag(sourceBean.getKey() + "_sort");
            request.execute(new SourceViewModel$3(this, type, sourceBean, startedAt, sourceKey));
            return;
        }
        if (type == 4) {
            String ext = sourceBean.getExt();
            String fixUrl = getFixUrl(ext);
            if (URLEncoder.encode(fixUrl).length() < 1000) {
                Request request = OkGo.get(sourceBean.getApi());
                request = request.tag(sourceBean.getKey() + "_sort");
                request = request.params("filter", "true", new boolean[0]);
                if (fixUrl != null && !fixUrl.isEmpty()) {
                    request = request.params("extend", fixUrl, new boolean[0]);
                }
                request.execute(new SourceViewModel$4(this, sourceBean, startedAt, sourceKey));
                return;
            }
            try {
                HashMap map = new HashMap();
                map.put("filter", "true");
                if (fixUrl != null && !fixUrl.isEmpty()) {
                    map.put("extend", fixUrl);
                }
                RemoteTVBox.post(sourceBean.getApi(), map,
                        new SourceViewModel$5(this, sourceKey, sourceBean));
            } catch (Exception e) {
                postSortResult(sourceKey, null);
            }
            return;
        }
        postSortResult(sourceKey, null);
    }

    public void getList(MovieSort$SortData sortData, int page) {
        long startedAt = System.currentTimeMillis();
        if (sortData == null) {
            LOG.i("echo-getList-sortData-null");
            listResult.postValue(null);
            return;
        }
        SourceBean sourceBean = ApiConfig.get().getHomeSourceBean();
        if (sourceBean != null) {
            cancelList(sourceBean.getKey());
        }
        trace("list", sourceBean, "开始",
                "method=categoryContent id=" + safe(sortData.id) + " page=" + page
                        + " filters=" + sortData.filterSelect);
        int type = sourceBean.getType();
        if (usesSpider(sourceBean)) {
            Future future = spThreadPool.submit(
                    new SourceViewModel$6(this, sourceBean, sortData, page, startedAt));
            listTasks.put(sourceBean.getKey(), future);
            return;
        }
        if (type == 0 || type == 1) {
            Request request = OkGo.get(sourceBean.getApi());
            request = request.tag(sourceBean.getKey() + "_list");
            request = request.params("ac", type == 0 ? "videolist" : "detail", new boolean[0]);
            request = request.params("t", sortData.id, new boolean[0]);
            request = request.params("pg", page, new boolean[0]);
            request = request.params(sortData.filterSelect, new boolean[0]);
            String f = "";
            if (sortData.filterSelect != null && sortData.filterSelect.size() > 0) {
                f = new JSONObject(sortData.filterSelect).toString();
            }
            request = request.params("f", f, new boolean[0]);
            request.execute(new SourceViewModel$7(this, type, sourceBean, startedAt));
            return;
        }
        if (type == 4) {
            String ext = sourceBean.getExt();
            String fixUrl = getFixUrl(ext);
            String ext64 = "";
            if (sortData.filterSelect != null && sortData.filterSelect.size() > 0) {
                try {
                    ext64 = Base64.encodeToString(
                            new JSONObject(sortData.filterSelect).toString().getBytes("UTF-8"), 2);
                } catch (UnsupportedEncodingException e) {
                    e.printStackTrace();
                }
            } else {
                ext64 = Base64.encodeToString("{}".getBytes(), 2);
            }
            Request request = OkGo.get(sourceBean.getApi());
            request = request.tag(sourceBean.getKey() + "_list");
            request = request.params("ac", "detail", new boolean[0]);
            request = request.params("filter", "true", new boolean[0]);
            request = request.params("t", sortData.id, new boolean[0]);
            request = request.params("pg", page, new boolean[0]);
            request = request.params("ext", ext64, new boolean[0]);
            if (fixUrl != null && !fixUrl.isEmpty()) {
                request = request.params("extend", fixUrl, new boolean[0]);
            }
            request.execute(new SourceViewModel$8(this, sourceBean, startedAt));
            return;
        }
        listResult.postValue(null);
    }

    public void getList(String sourceKey, String sortId) {
        getList(sourceKey, sortId, 1, null);
    }

    public void getList(String sourceKey, String sortId, int page, Map filters) {
        long startedAt = System.currentTimeMillis();
        SourceBean sourceBean = ApiConfig.get().getSource(sourceKey);
        if (sourceBean == null || TextUtils.isEmpty(sortId)) {
            listResult.postValue(null);
            return;
        }
        page = Math.max(page, 1);
        HashMap params;
        if (filters == null) {
            params = new HashMap();
        } else {
            params = new HashMap(filters);
        }
        int type = sourceBean.getType();
        trace("list", sourceBean, "开始",
                "method=categoryContent id=" + sortId + " page=" + page + " filters=" + params);
        if (usesSpider(sourceBean)) {
            spThreadPool.execute(new SourceViewModel$9(this, sourceBean, sortId, page, params, startedAt));
            return;
        }
        if (type == 0 || type == 1) {
            Request request = OkGo.get(sourceBean.getApi());
            request = request.tag(sourceBean.getKey() + "_folder");
            request = request.params("ac", type == 0 ? "videolist" : "detail", new boolean[0]);
            request = request.params("t", sortId, new boolean[0]);
            request = request.params("pg", page, new boolean[0]);
            request = request.params(params, new boolean[0]);
            if (!params.isEmpty()) {
                request = request.params("f", new JSONObject(params).toString(), new boolean[0]);
            }
            request.execute(new SourceViewModel$10(this, sourceBean, type, startedAt));
            return;
        }
        if (type == 4) {
            String fixUrl = getFixUrl(sourceBean.getExt());
            String ext64;
            try {
                ext64 = Base64.encodeToString(new JSONObject(params).toString().getBytes("UTF-8"), 2);
            } catch (UnsupportedEncodingException e) {
                ext64 = Base64.encodeToString("{}".getBytes(), 2);
            }
            Request request = OkGo.get(sourceBean.getApi());
            request = request.tag(sourceBean.getKey() + "_folder");
            request = request.params("ac", "detail", new boolean[0]);
            request = request.params("filter", "true", new boolean[0]);
            request = request.params("t", sortId, new boolean[0]);
            request = request.params("pg", page, new boolean[0]);
            request = request.params("ext", ext64, new boolean[0]);
            if (!TextUtils.isEmpty(fixUrl)) {
                request = request.params("extend", fixUrl, new boolean[0]);
            }
            request.execute(new SourceViewModel$11(this, sourceBean, startedAt));
            return;
        }
        listResult.postValue(null);
    }

    public void getHomeRecList(SourceBean sourceBean, ArrayList ids,
                               SourceViewModel$HomeRecCallback callback) {
        int type = sourceBean.getType();
        if (usesSpider(sourceBean)) {
            spThreadPool.execute(new SourceViewModel$12(this, sourceBean, callback));
            return;
        }
        if (type != 0 && type != 1) {
            callback.done(null);
            return;
        }
        Request request = OkGo.get(sourceBean.getApi());
        request = request.tag("detail");
        request = request.params("ac", type == 0 ? "videolist" : "detail", new boolean[0]);
        request = request.params("ids", TextUtils.join(",", ids), new boolean[0]);
        request.execute(new SourceViewModel$13(this, sourceBean, callback));
    }

    public final MovieSort$SortFilter getSortFilter(JsonObject json) {
        String key = json.get("key").getAsString();
        String name = json.get("name").getAsString();
        JsonArray value = json.getAsJsonArray("value");
        LinkedHashMap values = new LinkedHashMap();
        Iterator iterator = value.iterator();
        while (iterator.hasNext()) {
            JsonElement item = (JsonElement) iterator.next();
            JsonObject obj = item.getAsJsonObject();
            String n = obj.has("n") ? obj.get("n").getAsString() : "";
            String v = obj.has("v") ? obj.get("v").getAsString() : "";
            values.put(n, v);
        }
        MovieSort$SortFilter filter = new MovieSort$SortFilter();
        filter.key = key;
        filter.name = name;
        filter.values = values;
        return filter;
    }

    public final AbsSortXml sortJson(MutableLiveData result, String body) {
        try {
            if (TextUtils.isEmpty(body)) {
                return new AbsSortJson().toAbsSortXml();
            }
            JsonObject json = JsonParser.parseString(body).getAsJsonObject();
            AbsSortJson parsed = (AbsSortJson) gson.fromJson(json,
                    new SourceViewModel$25(this).getType());
            AbsSortXml sortXml = parsed.toAbsSortXml();
            try {
                if (json.has("filters")) {
                    LinkedHashMap map = new LinkedHashMap();
                    JsonObject filters = json.getAsJsonObject("filters");
                    Iterator keys = filters.keySet().iterator();
                    while (keys.hasNext()) {
                        String key = (String) keys.next();
                        ArrayList list = new ArrayList();
                        JsonElement element = filters.get(key);
                        if (element.isJsonObject()) {
                            list.add(getSortFilter(element.getAsJsonObject()));
                        } else {
                            Iterator array = element.getAsJsonArray().iterator();
                            while (array.hasNext()) {
                                list.add(getSortFilter(((JsonElement) array.next()).getAsJsonObject()));
                            }
                        }
                        map.put(key, list);
                    }
                    if (sortXml.classes != null && sortXml.classes.sortList != null) {
                        for (MovieSort$SortData sortData : sortXml.classes.sortList) {
                            if (map.containsKey(sortData.id) && map.get(sortData.id) != null) {
                                sortData.filters = (ArrayList) map.get(sortData.id);
                            }
                        }
                    }
                }
            } catch (Throwable ignored) {
            }
            return sortXml;
        } catch (Exception e) {
            return null;
        }
    }

    public final AbsSortXml sortXml(MutableLiveData result, String body) {
        try {
            XStream xStream = new XStream(new DomDriver());
            xStream.autodetectAnnotations(true);
            xStream.processAnnotations(AbsSortXml.class);
            xStream.ignoreUnknownElements();
            AbsSortXml sortXml = (AbsSortXml) xStream.fromXML(body);
            for (MovieSort$SortData sortData : sortXml.classes.sortList) {
                if (sortData.filters == null) {
                    sortData.filters = new ArrayList();
                }
            }
            return sortXml;
        } catch (Exception e) {
            return null;
        }
    }

    public final void postSortResult(String sourceKey, AbsSortXml sortXml) {
        if (sortXml == null) {
            sortXml = new AbsSortXml();
            sortXml.requestFailed = true;
        }
        sortResult.postValue(attachSortSource(sourceKey, sortXml));
    }

    public static AbsSortXml attachSortSource(String sourceKey, AbsSortXml sortXml) {
        if (sortXml != null) {
            sortXml.sourceKey = sourceKey;
        }
        return sortXml;
    }

    public static void cacheSort(String sourceKey, AbsSortXml sortXml) {
        if (sortXml == null || sortXml.requestFailed || sortXml.recommendFailed) {
            return;
        }
        attachSortSource(sourceKey, sortXml);
        SourceBean sourceBean = ApiConfig.get().getSource(sourceKey);
        if (((Integer) Hawk.get("home_rec", 1)).intValue() == 1 && !hasHomeRecVideos(sortXml)) {
            return;
        }
        if (!shouldBypassSortCache(sourceKey, sourceBean) && !hasActionSort(sortXml)) {
            sortCache.put(sourceKey, sortXml);
        }
    }

    public static void clearSortCache(String sourceKey) {
        sortCache.remove(sourceKey);
    }

    public static void clearRuntimeCache() {
        sortCache.clear();
        extendCache.clear();
    }

    public void cancelSort(String sourceKey) {
        if (TextUtils.isEmpty(sourceKey)) {
            return;
        }
        OkGo.getInstance().cancelTag(sourceKey + "_sort");
        Future future = (Future) sortTasks.remove(sourceKey);
        if (future != null) {
            future.cancel(true);
        }
    }

    public void cancelList(String sourceKey) {
        if (TextUtils.isEmpty(sourceKey)) {
            return;
        }
        OkGo.getInstance().cancelTag(sourceKey + "_list");
        Future future = (Future) listTasks.remove(sourceKey);
        if (future != null) {
            future.cancel(true);
        }
    }

    public void cancelHomeRequests(String sourceKey) {
        cancelSort(sourceKey);
        cancelList(sourceKey);
    }

    // ---- B2: detail / push / Thunder chain ----

    public void getDetail(String sourceKey, String id) {
        getDetail(sourceKey, id, false);
    }

    public void getDetail(String sourceKey, String id, boolean fallback) {
        long startedAt = System.currentTimeMillis();
        LOG.trace("detail", sourceKey, null, "\u5f00\u59cb",
                "method=detailContent id=" + safe(id) + " fallback=" + fallback);
        if (TextUtils.isEmpty(id)) {
            postDetailError(sourceKey, "\u63a8\u9001\u6216\u8be6\u60c5\u5730\u5740\u4e3a\u7a7a");
            return;
        }
        String detailId = id;
        String targetKey = sourceKey;
        if (id.startsWith("push://")) {
            try {
                detailId = decodePushUrl(id);
            } catch (Exception e) {
                postDetailError(sourceKey, "\u63a8\u9001\u5730\u5740\u7f16\u7801\u65e0\u6548");
                return;
            }
            SourceBean pushBean = ApiConfig.get().getSource(sourceKey);
            if (isCastPushUrl(detailId)) {
                targetKey = "push_fallback";
            } else if (!"push_fallback".equals(sourceKey)
                    && (pushBean == null || !pushBean.isPush())) {
                targetKey = ApiConfig.get().getPushSourceBean().getKey();
            }
        } else if ("push_agent".equals(sourceKey) && isCastPushUrl(id)) {
            targetKey = "push_fallback";
        }
        SourceBean sourceBean = ApiConfig.get().getSource(targetKey);
        if (sourceBean == null || TextUtils.isEmpty(detailId)) {
            postDetailError(targetKey, sourceBean == null
                    ? "\u63a8\u9001\u7ad9\u70b9\u5df2\u5931\u6548\uff0c\u8bf7\u68c0\u67e5\u63a5\u53e3\u914d\u7f6e\u540e\u91cd\u8bd5"
                    : "\u63a8\u9001\u5730\u5740\u4e3a\u7a7a");
            return;
        }
        if (isPushFallback(targetKey, sourceBean)) {
            trace("detail", sourceBean, "\u7ed3\u675f", "push-fallback elapsedMs="
                    + (System.currentTimeMillis() - startedAt));
            AbsXml pushXml = createPushDetail(detailId, "push_fallback");
            pushXml.sourceKey = targetKey;
            detailResult.postValue(pushXml);
            return;
        }
        trace("detail", sourceBean, "\u5f00\u59cb", "type=" + sourceBean.getType()
                + " id=" + safe(detailId));
        int type = sourceBean.getType();
        if (usesSpider(sourceBean)) {
            spThreadPool.execute(new SourceViewModel$14(this, sourceBean, detailId, fallback));
            return;
        }
        if (type != 0 && type != 1 && type != 4) {
            AbsXml empty = new AbsXml();
            empty.sourceKey = targetKey;
            detailResult.postValue(empty);
            return;
        }
        String ext = sourceBean.getExt();
        ext = fallback ? getFixUrl(ext, 6L) : getFixUrl(ext);
        Request request = OkGo.get(sourceBean.getApi());
        request = request.tag("detail");
        request = request.params("ac", type == 0 ? "videolist" : "detail", new boolean[0]);
        request = request.params("ids", detailId, new boolean[0]);
        if (ext != null && !ext.isEmpty()) {
            request.params("extend", ext, new boolean[0]);
        }
        request.execute(new SourceViewModel$15(this, type, sourceBean, detailId, startedAt));
    }

    public final void postDetailError(String sourceKey, String message) {
        AbsXml empty = new AbsXml();
        empty.sourceKey = sourceKey;
        empty.msg = message;
        detailResult.postValue(empty);
    }

    public final void postDetailResponse(String body, SourceBean sourceBean, String id, boolean useXml) {
        AbsXml absXml = useXml
                ? xml(null, body, sourceBean.getKey())
                : json(null, body, sourceBean.getKey());
        if (!hasPlayableDetail(absXml) && sourceBean.isPush() && containsHttpPushUrl(id)) {
            absXml = createPushDetail(id, "push_fallback");
            absXml.sourceKey = sourceBean.getKey();
        }
        if (absXml == null) {
            absXml = new AbsXml();
            absXml.sourceKey = sourceBean.getKey();
        }
        if (sourceBean.isPush() && absXml.movie != null && absXml.movie.videoList != null
                && !absXml.movie.videoList.isEmpty()) {
            ((Movie$Video) absXml.movie.videoList.get(0)).id = id;
        }
        spThreadPool.execute(
                new $$ExternalSynthetic$kp$79f61f8f3ec496a323c07c17a1e6f3e0(this, absXml));
    }

    public final AbsXml resolvePushDetail(String url, String sourceKey) {
        if (TextUtils.isEmpty(url)) {
            return null;
        }
        SourceBean sourceBean = ApiConfig.get().getSource(sourceKey);
        if (sourceBean == null || !sourceBean.isPush()) {
            sourceBean = ApiConfig.get().getPushSourceBean();
        }
        if (isCastPushUrl(url) || isPushFallback(sourceBean.getKey(), sourceBean)) {
            return createPushDetail(url, "push_fallback");
        }
        AbsXml absXml = null;
        try {
            if (usesSpider(sourceBean)) {
                List ids = new ArrayList();
                ids.add(url);
                absXml = json(null, ApiConfig.get().getCSP(sourceBean).detailContent(ids),
                        sourceBean.getKey());
            } else if (sourceBean.getType() == 0 || sourceBean.getType() == 1
                    || sourceBean.getType() == 4) {
                Request request = OkGo.get(sourceBean.getApi());
                request = request.params("ac",
                        sourceBean.getType() == 0 ? "videolist" : "detail", new boolean[0]);
                request = request.params("ids", url, new boolean[0]);
                if (!TextUtils.isEmpty(sourceBean.getExt())) {
                    request.params("extend", getFixUrlDirect(sourceBean.getExt()), new boolean[0]);
                }
                try (okhttp3.Response response = request.execute()) {
                    String body = response.body() == null ? "" : response.body().string();
                    absXml = sourceBean.getType() == 0
                            ? xml(null, body, sourceBean.getKey())
                            : json(null, body, sourceBean.getKey());
                }
            }
        } catch (Exception e) {
            if (!containsHttpPushUrl(url)) {
                throw e;
            }
        }
        if (!hasPlayableDetail(absXml) && containsHttpPushUrl(url)) {
            return createPushDetail(url, "push_fallback");
        }
        return absXml;
    }

    public final AbsXml checkPush(AbsXml absXml) {
        if (absXml.movie == null || absXml.movie.videoList == null || absXml.movie.videoList.isEmpty()) {
            return absXml;
        }
        Movie$Video video = (Movie$Video) absXml.movie.videoList.get(0);
        if (video == null || video.urlBean == null || video.urlBean.infoList == null) {
            return absXml;
        }
        for (int index = 0; index < video.urlBean.infoList.size(); index++) {
            Movie$Video$UrlBean$UrlInfo urlInfo =
                    (Movie$Video$UrlBean$UrlInfo) video.urlBean.infoList.get(index);
            if (urlInfo == null || urlInfo.beanList == null) {
                continue;
            }
            Iterator beans = urlInfo.beanList.iterator();
            while (beans.hasNext()) {
                Movie$Video$UrlBean$UrlInfo$InfoBean bean =
                        (Movie$Video$UrlBean$UrlInfo$InfoBean) beans.next();
                String url = bean.url;
                if (url == null || !url.startsWith("push://")) {
                    continue;
                }
                ExecutorService executor = Executors.newSingleThreadExecutor();
                Future future = executor.submit(
                        new $$ExternalSynthetic$kp$8355ecb3942a8f1c4f5ccb9d7f0f36b5(this, bean, absXml));
                try {
                    AbsXml resolved = (AbsXml) future.get(15L, TimeUnit.SECONDS);
                    Movie$Video detailVideo = null;
                    if (resolved != null && resolved.movie != null
                            && resolved.movie.videoList != null
                            && !resolved.movie.videoList.isEmpty()) {
                        detailVideo = (Movie$Video) resolved.movie.videoList.get(0);
                    }
                    if (detailVideo != null && detailVideo.urlBean != null
                            && detailVideo.urlBean.infoList != null
                            && !detailVideo.urlBean.infoList.isEmpty()) {
                        if (urlInfo.beanList.size() == 1) {
                            video.urlBean.infoList.remove(index);
                        } else {
                            urlInfo.beanList.remove(bean);
                        }
                        video.urlBean.infoList.addAll(detailVideo.urlBean.infoList);
                        video.sourceKey = detailVideo.sourceKey;
                        video.id = decodePushUrl(bean.url);
                        future.cancel(true);
                        executor.shutdownNow();
                        return absXml;
                    }
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    future.cancel(true);
                    executor.shutdownNow();
                    return absXml;
                } catch (Exception e) {
                    LOG.i("echo--push-detail--error: " + e.getMessage());
                } catch (Throwable failure) {
                    future.cancel(true);
                    executor.shutdownNow();
                    throw failure;
                }
                future.cancel(true);
                executor.shutdownNow();
                bean.name = "\u89e3\u6790\u5931\u8d25 >>> " + bean.name;
            }
        }
        return absXml;
    }

    public void checkThunder(AbsXml absXml, int position) {
        if (absXml.movie != null && absXml.movie.videoList != null
                && absXml.movie.videoList.size() == 1) {
            Movie$Video video = (Movie$Video) absXml.movie.videoList.get(0);
            if (video != null && video.urlBean != null && video.urlBean.infoList != null) {
                for (int index = 0; index < video.urlBean.infoList.size(); index++) {
                    Movie$Video$UrlBean$UrlInfo urlInfo =
                            (Movie$Video$UrlBean$UrlInfo) video.urlBean.infoList.get(index);
                    Iterator beans = urlInfo.beanList.iterator();
                    while (beans.hasNext()) {
                        Movie$Video$UrlBean$UrlInfo$InfoBean bean =
                                (Movie$Video$UrlBean$UrlInfo$InfoBean) beans.next();
                        if (Thunder.isSupportUrl(bean.url)) {
                            Thunder.parse(App.getInstance(), video.urlBean,
                                    new SourceViewModel$26(this, video, absXml));
                            return;
                        }
                    }
                }
            }
        }
        if (position == 0) {
            detailResult.postValue(absXml);
        }
    }

    // ---- B3: playback result and push URL resolution ----

    public void getPlay(String sourceKey, String playFlag, String proKey, String url, String subtKey) {
        long startedAt = System.currentTimeMillis();
        int requestSeq = playRequestSeq.incrementAndGet();
        if (!resolvePushDetails && url != null && url.startsWith("push://")) {
            try {
                JSONObject directResult = new JSONObject();
                directResult.put("url", url);
                directResult.put("parse", 0);
                directResult.put("flag", playFlag);
                postPlayResult(requestSeq, directResult);
                return;
            } catch (JSONException failure) {
                postPlayResult(requestSeq, null);
                return;
            }
        }
        SourceBean sourceBean = ApiConfig.get().getSource(sourceKey);
        LOG.trace("play", sourceKey, null, "\u5f00\u59cb",
                "method=playerContent flag=" + safe(playFlag) + " url=" + safe(url)
                        + " seq=" + requestSeq);
        boolean fallback = isPushFallback(sourceKey, sourceBean);
        SourceViewModel$PushUrl pushUrl = fallback ? parsePushUrl(url) : createPushUrl(url);
        String requestUrl = pushUrl.url;
        if (fallback) {
            trace("play", sourceBean, "\u7ed3\u675f", "push-fallback elapsedMs="
                    + (System.currentTimeMillis() - startedAt));
            postPlayResult(requestSeq,
                    createPushPlayResult(url, pushUrl, proKey, subtKey, playFlag));
            return;
        }
        if (sourceBean == null) {
            postPlayResult(requestSeq, null);
            return;
        }
        JSONObject direct = null;
        if (sourceBean.isPush() && isDirectPushVideo(requestUrl)) {
            direct = createDirectPlayResult(url, pushUrl, proKey, subtKey, playFlag);
        }
        int type = sourceBean.getType();
        if (usesSpider(sourceBean)) {
            spThreadPool.execute(new SourceViewModel$21(this, sourceBean, requestUrl, playFlag, url,
                    pushUrl, proKey, subtKey, requestSeq, startedAt, direct));
            return;
        }
        if (type == 0 || type == 1) {
            JSONObject result = new JSONObject();
            try {
                result.put("key", url);
                String playUrl = sourceBean.getPlayerUrl().trim();
                if (DefaultConfig.isVideoFormat(requestUrl) && playUrl.isEmpty()) {
                    result.put("parse", 0);
                    result.put("url", requestUrl);
                } else {
                    result.put("parse", 1);
                    result.put("url", requestUrl);
                }
                mergePushHeaders(result, pushUrl);
                result.put("proKey", proKey);
                result.put("subtKey", subtKey);
                result.put("playUrl", playUrl);
                result.put("flag", playFlag);
                postPlayResult(requestSeq, result);
            } catch (Throwable failure) {
                failure.printStackTrace();
                postPlayResult(requestSeq, direct);
            }
            return;
        }
        if (type == 4) {
            String extend = getFixUrl(sourceBean.getExt());
            Request request = OkGo.get(sourceBean.getApi()).tag("play");
            request = request.params("play", requestUrl, new boolean[0]);
            request = request.params("flag", playFlag, new boolean[0]);
            if (extend != null && !extend.isEmpty()) {
                request.params("extend", extend, new boolean[0]);
            }
            request.execute(new SourceViewModel$22(this, sourceBean, url, pushUrl, proKey,
                    subtKey, playFlag, requestSeq, startedAt, direct));
            return;
        }
        postPlayResult(requestSeq, direct);
    }

    public final void postPlayResult(int requestSeq, JSONObject result) {
        mainHandler.post(new SourceViewModel$23(this, requestSeq, result));
    }

    public final JSONObject createDirectPlayResult(String url, SourceViewModel$PushUrl pushUrl,
                                                   String proKey, String subtKey, String playFlag) {
        try {
            JSONObject result = new JSONObject();
            result.put("key", url);
            result.put("proKey", proKey);
            result.put("subtKey", subtKey);
            result.put("flag", playFlag);
            result.put("parse", 0);
            result.put("jx", 0);
            result.put("url", pushUrl.url);
            mergePushHeaders(result, pushUrl);
            LOG.i("echo--getPlay--direct:" + pushUrl.url);
            return result;
        } catch (Throwable failure) {
            failure.printStackTrace();
            return null;
        }
    }

    public final JSONObject createPushPlayResult(String url, SourceViewModel$PushUrl pushUrl,
                                                 String proKey, String subtKey, String playFlag) {
        try {
            JSONObject result = new JSONObject();
            result.put("key", url);
            result.put("proKey", proKey);
            result.put("subtKey", subtKey);
            result.put("flag", playFlag);
            int parse;
            if (!"\u55c5\u63a2".equals(playFlag) && ("\u76f4\u8fde".equals(playFlag)
                    || !shouldSniffPushUrl(url))) {
                parse = 0;
            } else {
                parse = 1;
            }
            result.put("parse", parse);
            result.put("url", pushUrl.url);
            mergePushHeaders(result, pushUrl);
            return result;
        } catch (Throwable failure) {
            failure.printStackTrace();
            return null;
        }
    }

    public final SourceViewModel$PushUrl createPushUrl(String url) {
        SourceViewModel$PushUrl pushUrl = new SourceViewModel$PushUrl();
        pushUrl.url = url == null ? "" : url;
        return pushUrl;
    }

    public final SourceViewModel$PushUrl parsePushUrl(String url) {
        SourceViewModel$PushUrl pushUrl = createPushUrl(url);
        parseMarkedHeaders(pushUrl);
        return pushUrl;
    }

    public final String decodePushUrl(String url) throws UnsupportedEncodingException {
        String value = url.substring(7);
        if (value.startsWith("b64:")) {
            String encoded = value.substring(4).replace('-', '+').replace('_', '/');
            return new String(Base64.decode(encoded, 2), "UTF-8");
        }
        if (value.matches("^[a-zA-Z][a-zA-Z0-9+.-]*:.*")) {
            return value;
        }
        return URLDecoder.decode(value, "UTF-8");
    }

    public final AbsXml createPushDetail(String content, String sourceKey) {
        AbsXml absXml = new AbsXml();
        absXml.sourceKey = sourceKey;
        Movie movie = new Movie();
        movie.videoList = new ArrayList();
        Movie$Video video = new Movie$Video();
        video.id = content;
        video.name = "\u63a8\u9001\u64ad\u653e";
        video.type = "\u63a8\u9001";
        video.sourceKey = sourceKey;
        Movie$Video$UrlBean urlBean = new Movie$Video$UrlBean();
        video.urlBean = urlBean;
        urlBean.infoList = new ArrayList();
        Movie$Video$UrlBean$UrlInfo direct = new Movie$Video$UrlBean$UrlInfo();
        direct.flag = "\u76f4\u8fde";
        direct.beanList = new ArrayList();
        String[] lines = content.split("\\r?\\n");
        for (int index = 0; index < lines.length; index++) {
            String line = lines[index].trim();
            if (line.isEmpty()) {
                continue;
            }
            String name = "\u64ad\u653e " + (direct.beanList.size() + 1);
            int separator = line.indexOf('$');
            if (separator > 0 && !line.matches("(?i)^[a-z][a-z0-9+.-]*://.*")) {
                int start = separator + 1;
                if (line.substring(start).trim().matches("(?i)^[a-z][a-z0-9+.-]*://.*")) {
                    name = line.substring(0, separator).trim();
                    line = line.substring(start).trim();
                }
            }
            Matcher matcher = Pattern.compile("(?i)https?://[^\\s<>\"\uff0c\u3002\uff1b\uff01]+")
                    .matcher(line);
            if (matcher.find()) {
                line = matcher.group();
            } else if (!line.matches("(?i)^(rtsp|rtmp|file|content)://.*")) {
                continue;
            }
            direct.beanList.add(new Movie$Video$UrlBean$UrlInfo$InfoBean(name, line));
        }
        if (direct.beanList.isEmpty()) {
            absXml.msg = "\u672a\u8bc6\u522b\u53ef\u64ad\u653e\u5730\u5740\uff0c\u8bf7\u68c0\u67e5\u94fe\u63a5\u6216\u5206\u4eab\u5185\u5bb9";
            absXml.movie = movie;
            return absXml;
        }
        StringBuilder builder = new StringBuilder();
        for (Object item : direct.beanList) {
            Movie$Video$UrlBean$UrlInfo$InfoBean bean = (Movie$Video$UrlBean$UrlInfo$InfoBean) item;
            if (builder.length() > 0) {
                builder.append('#');
            }
            builder.append(bean.name).append('$').append(bean.url);
        }
        direct.urls = builder.toString();
        Movie$Video$UrlBean$UrlInfo$InfoBean first = (Movie$Video$UrlBean$UrlInfo$InfoBean) direct.beanList.get(0);
        if (!first.name.startsWith("\u64ad\u653e ")) {
            video.name = first.name;
        }
        Movie$Video$UrlBean$UrlInfo sniff = new Movie$Video$UrlBean$UrlInfo();
        sniff.flag = "\u55c5\u63a2";
        sniff.urls = direct.urls;
        sniff.beanList = new ArrayList();
        for (Object item : direct.beanList) {
            Movie$Video$UrlBean$UrlInfo$InfoBean bean = (Movie$Video$UrlBean$UrlInfo$InfoBean) item;
            sniff.beanList.add(new Movie$Video$UrlBean$UrlInfo$InfoBean(bean.name, bean.url));
        }
        if (shouldSniffPushUrl(first.url)) {
            video.urlBean.infoList.add(sniff);
            video.urlBean.infoList.add(direct);
        } else {
            video.urlBean.infoList.add(direct);
            video.urlBean.infoList.add(sniff);
        }
        movie.videoList.add(video);
        absXml.movie = movie;
        return absXml;
    }

    public final boolean containsHttpPushUrl(String url) {
        return url != null && Pattern.compile("(?i)https?://[^\\s<>\"\uff0c\u3002\uff1b\uff01]+")
                .matcher(url).find();
    }

    public final boolean isHttpPushUrl(String url) {
        return url != null && (url.startsWith("http://") || url.startsWith("https://"));
    }

    public final boolean isCastPushUrl(String url) {
        return !TextUtils.isEmpty(url) && url.contains("@Headers=");
    }

    public final boolean isDirectPushVideo(String url) {
        return isHttpPushUrl(url) && DefaultConfig.isVideoFormat(url);
    }

    public final boolean isPushFallback(String sourceKey, SourceBean sourceBean) {
        return "push_fallback".equals(sourceKey)
                || (sourceBean != null && "push_agent".equals(sourceBean.getKey())
                && sourceBean.getType() == -1);
    }

    public final boolean shouldDirectPlay(SourceBean sourceBean, String url) {
        return sourceBean != null && !TextUtils.isEmpty(url)
                && (url.startsWith("http://") || url.startsWith("https://"));
    }

    public final boolean shouldSniffPushUrl(String url) {
        SourceViewModel$PushUrl pushUrl = parsePushUrl(url);
        return isHttpPushUrl(pushUrl.url) && !DefaultConfig.isVideoFormat(pushUrl.url)
                && !isCastPushUrl(url);
    }

    public final void mergePushHeaders(JSONObject result, SourceViewModel$PushUrl pushUrl) {
        if (result == null || pushUrl == null || pushUrl.headers.isEmpty()) {
            return;
        }
        try {
            JSONObject header = result.optJSONObject("header");
            if (header == null) {
                header = result.optJSONObject("headers");
            }
            if (header == null) {
                header = new JSONObject();
            }
            for (Object item : pushUrl.headers.keySet()) {
                String key = (String) item;
                header.put(key, pushUrl.headers.get(key));
            }
            result.put("header", header);
        } catch (Throwable ignored) {
        }
    }

    public final JSONObject normalizePlayerResult(JSONObject result) {
        if (result == null) {
            return null;
        }
        try {
            String playUrl = result.optString("playUrl", "");
            String url = result.optString("url", "");
            if (TextUtils.isEmpty(url)) {
                return result;
            }
            if (url.startsWith("[") && url.endsWith("]")) {
                JSONArray array = new JSONArray(url);
                for (int index = 0; index < array.length(); index++) {
                    Object item = array.get(index);
                    if (!(item instanceof String)) {
                        continue;
                    }
                    String value = (String) item;
                    if (value.startsWith("proxy://")) {
                        array.put(index, DefaultConfig.checkReplaceProxy(value));
                    } else if (value.startsWith("video://")) {
                        array.put(index, value.substring(8));
                    }
                }
                result.put("url", array.toString());
                result.put("parse", 0);
                return result;
            }
            if (url.startsWith("video://")) {
                result.put("url", url.substring(8));
                result.put("parse", 1);
                return result;
            }
            if (url.startsWith("proxy://")) {
                result.put("url", DefaultConfig.checkReplaceProxy(url));
                result.put("parse", 0);
                return result;
            }
            if (playUrl.length() == 0 && DefaultConfig.isVideoFormat(url)
                    && !result.has("parse") && !result.has("jx")) {
                result.put("parse", 0);
            }
            return result;
        } catch (Throwable failure) {
            failure.printStackTrace();
            return result;
        }
    }

    public final boolean parseMarkedHeaders(SourceViewModel$PushUrl pushUrl) {
        int start = pushUrl.url.indexOf("@Headers=");
        if (start < 0) {
            return false;
        }
        int marker = start + 9;
        int end = pushUrl.url.indexOf(64, marker);
        if (end < 0) {
            return false;
        }
        try {
            JSONObject headers = new JSONObject(URLDecoder.decode(
                    pushUrl.url.substring(marker, end), "UTF-8"));
            Iterator keys = headers.keys();
            while (keys.hasNext()) {
                String key = (String) keys.next();
                String value = headers.optString(key, "");
                if (!TextUtils.isEmpty(key)) {
                    pushUrl.headers.put(key, value);
                }
            }
            pushUrl.url = pushUrl.url.substring(0, start) + pushUrl.url.substring(end + 1);
            return true;
        } catch (Throwable failure) {
            return false;
        }
    }

    public void getDetailFallbackSearch(String sourceKey, String searchWd, String searchToken) {
        getSearch(sourceKey, searchWd, searchToken, detailFallbackSearchResult, "detail_fallback_search");
    }

    public final void getSearch(String sourceKey, String searchWd, String searchToken,
                                MutableLiveData result, String requestTag) {
        String empty = "";
        long startedAt = System.currentTimeMillis();
        SourceBean sourceBean = ApiConfig.get().getSource(sourceKey);
        if (sourceBean == null) {
            postEmptySearchResult(result, sourceKey, searchToken);
            return;
        }
        int type = sourceBean.getType();
        String detail = new StringBuilder("method=searchContent wd=").append(safe(searchWd))
                .append(" quick=false requestTag=").append(requestTag).toString();
        trace("search", sourceBean, "\u5f00\u59cb", detail);
        if (usesSpider(sourceBean)) {
            try {
                Spider spider = ApiConfig.get().getCSP(sourceBean);
                String body = spider.searchContent(searchWd, false);
                trace("search", sourceBean, "\u539f\u59cb\u8fd4\u56de searchContent", body);
                if (!TextUtils.isEmpty(body)) {
                    json(result, body, sourceBean.getKey(), searchToken);
                    return;
                }
                json(result, empty, sourceBean.getKey(), searchToken);
            } catch (Throwable failure) {
                failure.printStackTrace();
                json(result, empty, sourceBean.getKey(), searchToken);
            }
            return;
        }
        if (type == 0 || type == 1) {
            Request request = OkGo.get(sourceBean.getApi());
            request = request.params("wd", searchWd, new boolean[0]);
            request = request.params(type == 1 ? "ac" : null, type == 1 ? "detail" : null, new boolean[0]);
            request.tag(requestTag);
            request.execute(new SourceViewModel$17(this, type, sourceBean, result, searchToken, startedAt));
            return;
        }
        if (type == 4) {
            ((Executor) httpPrepareThreadPool).execute(
                    new SourceViewModel$18(this, sourceBean, requestTag, searchWd, result, searchToken, startedAt));
            return;
        }
        postEmptySearchResult(result, sourceBean.getKey(), searchToken);
    }

    public final String getFixUrl(String url) {
        return getFixUrl(url, 20L);
    }

    public final String getFixUrl(String url, long timeout) {
        if (TextUtils.isEmpty(url)) {
            return "";
        }
        if (!url.startsWith("http")) {
            return url;
        }
        String key = MD5.string2MD5(url);
        ConcurrentHashMap cache = extendCache;
        if (cache.containsKey(key)) {
            LOG.i("echo-getFixUrl Cache");
            return (String) cache.get(key);
        }
        Future future = spThreadPool.submit(new SourceViewModel$24(this, url, key));
        try {
            return (String) future.get(timeout, TimeUnit.SECONDS);
        } catch (TimeoutException failure) {
            failure.printStackTrace();
            future.cancel(true);
            return url;
        } catch (Exception failure) {
            failure.printStackTrace();
            return url;
        }
    }

    public final String getFixUrlDirect(String url) {
        if (TextUtils.isEmpty(url)) {
            return "";
        }
        if (!url.startsWith("http")) {
            return url;
        }
        String key = MD5.string2MD5(url);
        ConcurrentHashMap cache = extendCache;
        if (cache.containsKey(key)) {
            return (String) cache.get(key);
        }
        try {
            if (url.startsWith("http://127.0.0.1")) {
                String path = url.replaceAll("^http.+/file/", FileUtils.getRootPath() + "/")
                        .replaceAll("localhost/", "/");
                String content = tryMinifyJson(FileUtils.readFileToString(path, "UTF-8"));
                cache.putIfAbsent(key, content);
                return content;
            }
            String body = OkHttp.string(url, null);
            if (TextUtils.isEmpty(body)) {
                return body;
            }
            String minified = tryMinifyJson(body);
            if (minified.length() > 2500) {
                minified = url;
            }
            cache.putIfAbsent(key, minified);
            return minified;
        } catch (Throwable failure) {
            failure.printStackTrace();
            return url;
        }
    }

    // build.20: spider sources include nodejs sources resolved through ApiConfig.
    public static boolean usesSpider(SourceBean sourceBean) {
        return sourceBean != null
                && (sourceBean.getType() == 3 || ApiConfig.isNodeJsSource(sourceBean));
    }

    // ---- B1b: summaries, source judgement, helpers and initialisers ----

    public static String safe(String value) {
        return value == null ? "null" : value;
    }

    public static String sourceName(SourceBean sourceBean) {
        return sourceBean == null ? "null" : sourceBean.getName();
    }

    public static void appendVideoSummary(StringBuilder builder, List videos) {
        if (videos == null) {
            return;
        }
        int limit = Math.min(videos.size(), 30);
        for (int index = 0; index < limit; index++) {
            Movie$Video video = (Movie$Video) videos.get(index);
            if (video == null) {
                continue;
            }
            builder.append(" | vod{id=").append(safe(video.id))
                    .append(",name=").append(safe(video.name))
                    .append(",remarks=").append(safe(video.note))
                    .append(",state=").append(safe(video.state))
                    .append(",tag=").append(safe(video.tag))
                    .append(",yearText=").append(safe(video.yearText))
                    .append(",year=").append(video.year)
                    .append(",style=").append(safe(video.style))
                    .append("}");
        }
        if (videos.size() > limit) {
            builder.append(" | ...").append(videos.size() - limit).append(" more");
        }
    }

    public static String summarizeSort(AbsSortXml sortXml) {
        if (sortXml == null) {
            return "result=null";
        }
        StringBuilder builder = new StringBuilder();
        int classCount = sortXml.classes != null && sortXml.classes.sortList != null
                ? sortXml.classes.sortList.size() : 0;
        int listCount = sortXml.list != null && sortXml.list.videoList != null
                ? sortXml.list.videoList.size() : 0;
        int homeCount = sortXml.videoList == null ? 0 : sortXml.videoList.size();
        builder.append("classes=").append(classCount)
                .append(" list=").append(listCount)
                .append(" home=").append(homeCount);
        if (sortXml.classes != null && sortXml.classes.sortList != null) {
            for (MovieSort$SortData sortData : sortXml.classes.sortList) {
                builder.append(" | class{id=").append(safe(sortData.id))
                        .append(",name=").append(safe(sortData.name))
                        .append(",style=").append(safe(sortData.style))
                        .append(",flag=").append(safe(sortData.flag))
                        .append("}");
            }
        }
        List videos = sortXml.videoList != null ? sortXml.videoList
                : sortXml.list == null ? null : sortXml.list.videoList;
        appendVideoSummary(builder, videos);
        return builder.toString();
    }

    public static String summarizeXml(AbsXml absXml) {
        if (absXml == null) {
            return "result=null";
        }
        int videos = absXml.movie != null && absXml.movie.videoList != null
                ? absXml.movie.videoList.size() : 0;
        StringBuilder builder = new StringBuilder("videos=");
        builder.append(videos).append(" msg=").append(safe(absXml.msg));
        appendVideoSummary(builder, absXml.movie == null ? null : absXml.movie.videoList);
        return builder.toString();
    }

    public static boolean containsDouban(String value) {
        if (TextUtils.isEmpty(value)) {
            return false;
        }
        return value.toLowerCase().contains("douban") || value.contains("\u8c46\u74e3");
    }

    public static boolean isDoubanSource(SourceBean sourceBean) {
        return sourceBean != null
                && (containsDouban(sourceBean.getKey())
                || containsDouban(sourceBean.getName())
                || containsDouban(sourceBean.getApi())
                || containsDouban(sourceBean.getExt()));
    }

    public static boolean isFirstSource(String sourceKey) {
        List sources = ApiConfig.get().getSourceBeanList();
        return !sources.isEmpty() && sources.get(0) != null
                && sourceKey.equals(((SourceBean) sources.get(0)).getKey());
    }

    public static boolean shouldBypassSortCache(String sourceKey, SourceBean sourceBean) {
        return isFirstSource(sourceKey) && isDoubanSource(sourceBean);
    }

    public static boolean hasHomeRecVideos(AbsSortXml sortXml) {
        return sortXml != null && sortXml.videoList != null && !sortXml.videoList.isEmpty();
    }

    public static boolean hasActionVideo(List videos) {
        if (videos == null) {
            return false;
        }
        for (Object item : videos) {
            Movie$Video video = (Movie$Video) item;
            if (video != null && video.action != null) {
                return true;
            }
        }
        return false;
    }

    public static boolean hasActionSort(AbsSortXml sortXml) {
        if (sortXml == null) {
            return false;
        }
        if (hasActionVideo(sortXml.videoList)) {
            return true;
        }
        return sortXml.list != null && hasActionVideo(sortXml.list.videoList);
    }

    public static void trace(String step, SourceBean sourceBean, String stage, String detail) {
        LOG.trace(step, sourceBean == null ? null : sourceBean.getKey(),
                sourceName(sourceBean), stage, detail);
    }

    public void setResolvePushDetails(boolean resolve) {
        resolvePushDetails = resolve;
    }

    @Override
    public void onCleared() {
        super.onCleared();
    }
}
