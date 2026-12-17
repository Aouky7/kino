package com.github.tvbox.osc.bean;

import java.io.Serializable;
import java.util.AbstractMap;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.regex.Matcher;

import com.github.tvbox.osc.util.RegexUtils;

/**
 * Readable source for the four VodInfo episode business methods.
 *
 * <p>The constructor, fields and nested classes stay frozen in the reference class; the
 * declarations here keep the caller ABI and compile against the compile-only nested-class
 * stubs. Only {@code extractNumber}, {@code isReverse}, {@code reverse} and
 * {@code setVideo} are taken over from this source.
 */
public class VodInfo implements Serializable {
    public String actor;
    public String area;
    public String des;
    public String director;
    public String dt;
    public String id;
    public String lang;
    public String last;
    public String name;
    public String note;
    public String pic;
    public String playFlag;
    public int playIndex;
    public String playNote;
    public long playPosition;
    public String playerCfg;
    public boolean reverseSort;
    public ArrayList<VodInfo$VodSeriesFlag> seriesFlags;
    public LinkedHashMap<String, List<VodInfo$VodSeries>> seriesMap;
    public String sourceKey;
    public String state;
    public int tid;
    public long totalDuration;
    public String type;
    public int watchedEpisodeCount;
    public int watchedEpisodeIndex;
    public String watchedEpisodeName;
    public int year;

    public final int extractNumber(String text) {
        Matcher matcher = RegexUtils.getPattern("\\d+").matcher(text);
        if (matcher.find()) {
            return Integer.parseInt(matcher.group());
        }
        return 0;
    }

    // The shipped method has no generic Signature annotation.
    public final boolean isReverse(List series) {
        int limit = Math.min(series.size() - 1, 6);
        int increasing = 0;
        int decreasing = 0;
        for (int i = 0; i < limit; i++) {
            int current = extractNumber(((VodInfo$VodSeries) series.get(i)).name);
            int next = extractNumber(((VodInfo$VodSeries) series.get(i + 1)).name);
            if (current < next) {
                increasing++;
                if (increasing == 2) {
                    return false;
                }
            } else if (current > next) {
                decreasing++;
                if (decreasing == 2) {
                    return true;
                }
            }
        }
        return false;
    }

    public void reverse() {
        for (String flag : seriesMap.keySet()) {
            List<VodInfo$VodSeries> series = seriesMap.get(flag);
            Collections.reverse(series);
        }
    }

    public void setVideo(Movie$Video video) {
        last = video.last;
        id = video.id;
        tid = video.tid;
        name = video.name;
        type = video.type;

        pic = video.pic;
        lang = video.lang;
        area = video.area;
        year = video.year;
        state = video.state;
        note = video.note;
        actor = video.actor;
        director = video.director;
        des = video.des;
        if (video.urlBean == null || video.urlBean.infoList == null
                || video.urlBean.infoList.size() <= 0) {
            return;  // A metadata-only update keeps the previous series.
        }

        // Duplicate flags keep their list positions but use the last group for that name.
        LinkedHashMap<String, List<VodInfo$VodSeries>> grouped = new LinkedHashMap<>();
        seriesFlags = new ArrayList<>();
        for (Movie$Video$UrlBean$UrlInfo urlInfo : video.urlBean.infoList) {
            if (urlInfo.beanList == null || urlInfo.beanList.size() <= 0) {
                continue;
            }
            List<VodInfo$VodSeries> episodes = new ArrayList<>();
            for (Movie$Video$UrlBean$UrlInfo$InfoBean infoBean : urlInfo.beanList) {
                episodes.add(new VodInfo$VodSeries(infoBean.name, infoBean.url));
            }
            // Keep the original DEX's AbstractMap.put reference for both writes.
            ((AbstractMap<String, List<VodInfo$VodSeries>>) grouped).put(urlInfo.flag, episodes);
            seriesFlags.add(new VodInfo$VodSeriesFlag(urlInfo.flag));
        }
        seriesMap = new LinkedHashMap<>();
        for (int i = 0, count = seriesFlags.size(); i < count; i++) {
            VodInfo$VodSeriesFlag flag = seriesFlags.get(i);
            List<VodInfo$VodSeries> episodes = grouped.get(flag.name);
            if (seriesFlags.size() <= 5 && isReverse(episodes)) {
                Collections.reverse(episodes);
            }
            ((AbstractMap<String, List<VodInfo$VodSeries>>) seriesMap).put(flag.name, episodes);
        }
    }
}
