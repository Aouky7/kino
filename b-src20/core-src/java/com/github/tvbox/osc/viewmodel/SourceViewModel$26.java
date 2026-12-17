// B2: Thunder callback that rewrites the single-video url list and reposts detail.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie$Video;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean;
import com.github.tvbox.osc.util.LOG;
import com.github.tvbox.osc.util.thunder.Thunder;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

public class SourceViewModel$26 implements Thunder.ThunderCallback {
    public final SourceViewModel this$0;
    public final AbsXml val$data;
    public final Movie$Video val$video;

    public SourceViewModel$26(SourceViewModel owner, Movie$Video video, AbsXml data) {
        this.this$0 = owner;
        this.val$video = video;
        this.val$data = data;
    }

    public void list(Map data) {
        Iterator keys = data.keySet().iterator();
        while (keys.hasNext()) {
            Integer index = (Integer) keys.next();
            String urls = (String) data.get(index);
            Movie$Video$UrlBean$UrlInfo urlInfo =
                    (Movie$Video$UrlBean$UrlInfo) this.val$video.urlBean.infoList.get(index.intValue());
            urlInfo.urls = urls;
            String[] parts = urls.split("#");
            List beans = new ArrayList();
            for (String part : parts) {
                if (part.contains("$")) {
                    String[] fields = part.split("\\$", 2);
                    if (fields.length > 0) {
                        if (fields.length >= 2) {
                            beans.add(new Movie$Video$UrlBean$UrlInfo$InfoBean(fields[0], fields[1]));
                        } else {
                            beans.add(new Movie$Video$UrlBean$UrlInfo$InfoBean(
                                    String.valueOf(beans.size() + 1) + "", fields[0]));
                        }
                    }
                }
            }
            ((Movie$Video$UrlBean$UrlInfo) this.val$video.urlBean.infoList.get(index.intValue())).beanList = beans;
        }
        this.this$0.detailResult.postValue(this.val$data);
    }

    public void status(int code, String msg) {
        if (code >= 0) {
            LOG.i(msg);
            return;
        }
        ((Movie$Video$UrlBean$UrlInfo) this.val$video.urlBean.infoList.get(0)).beanList.get(0).name = msg;
        this.this$0.detailResult.postValue(this.val$data);
    }
}