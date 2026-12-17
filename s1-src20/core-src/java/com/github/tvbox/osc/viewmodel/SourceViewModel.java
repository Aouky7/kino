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
import android.text.TextUtils;
import androidx.lifecycle.MutableLiveData;
import androidx.lifecycle.ViewModel;
import com.github.catvod.crawler.Spider;
import com.github.tvbox.osc.api.ApiConfig;
import com.github.tvbox.osc.bean.AbsJson;
import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.bean.Movie$Video;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean;
import com.github.tvbox.osc.bean.SourceBean;
import com.github.tvbox.osc.event.RefreshEvent;
import com.github.tvbox.osc.util.LOG;
import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonParser;
import com.google.gson.reflect.TypeToken;
import com.lzy.okgo.OkGo;
import com.lzy.okgo.request.GetRequest;
import com.lzy.okgo.request.base.Request;
import com.thoughtworks.xstream.XStream;
import com.thoughtworks.xstream.io.xml.DomDriver;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Executor;
import java.util.concurrent.ExecutorService;
import org.greenrobot.eventbus.EventBus;

public class SourceViewModel extends ViewModel {

    public Gson gson;

    public MutableLiveData actionResult;

    public MutableLiveData detailFallbackSearchResult;

    public MutableLiveData detailResult;

    public MutableLiveData listResult;

    public MutableLiveData playResult;

    public MutableLiveData quickSearchResult;

    public MutableLiveData searchResult;

    public MutableLiveData sortResult;

    public final Handler mainHandler = null;

    public static final ExecutorService httpPrepareThreadPool = null;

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

    // ---- compile-only declarations below this line ----

    public final AbsXml checkPush(AbsXml absXml) {
        throw new AssertionError("compile-only");
    }

    public void checkThunder(AbsXml absXml, int position) {
        throw new AssertionError("compile-only");
    }

    public static String safe(String value) {
        throw new AssertionError("compile-only");
    }

    public static String summarizeXml(AbsXml absXml) {
        throw new AssertionError("compile-only");
    }

    public static void trace(String step, SourceBean sourceBean, String stage, String detail) {
        throw new AssertionError("compile-only");
    }

    public final String getFixUrlDirect(String url) {
        throw new AssertionError("compile-only");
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

    // build.20: spider sources include nodejs sources resolved through ApiConfig.
    public static boolean usesSpider(SourceBean sourceBean) {
        return sourceBean != null
                && (sourceBean.getType() == 3 || ApiConfig.isNodeJsSource(sourceBean));
    }
}
