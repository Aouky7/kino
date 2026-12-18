// B10: detail JSON payload of an AbsJson list entry rendered into Movie$Video.
package com.github.tvbox.osc.bean;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.Serializable;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

public class AbsJson$AbsJsonVod implements Serializable {
    public String action;
    public int group_id;
    public String note;
    public String remarks;
    public Object style;
    final AbsJson this$0;
    public String type_id;
    public int type_id_1;
    public String type_name;
    public Object vodContentJson;
    public Object vodFlags;
    public Object vodPlayDetail;
    public String vodYear;
    public String vod_actor;
    public String vod_area;
    public Object vod_article;
    public String vod_author;
    public String vod_behind;
    public String vod_blurb;
    public String vod_class;
    public String vod_color;
    public String vod_content;
    public Object vod_content_json;
    public String vod_copyright;
    public String vod_director;
    public String vod_douban_id;
    public String vod_douban_score;
    public String vod_down;
    public String vod_down_from;
    public String vod_down_note;
    public String vod_down_server;
    public String vod_down_url;
    public String vod_duration;
    public String vod_en;
    public Object vod_flags;
    public String vod_hits;
    public String vod_hits_day;
    public String vod_hits_month;
    public String vod_hits_week;
    public String vod_id;
    public String vod_isend;
    public String vod_jumpurl;
    public String vod_lang;
    public String vod_letter;
    public String vod_level;
    public String vod_lock;
    public String vod_name;
    public String vod_pic;
    public String vod_pic_screenshot;
    public String vod_pic_slide;
    public String vod_pic_thumb;
    public Object vod_play_detail;
    public String vod_play_from;
    public String vod_play_note;
    public String vod_play_server;
    public String vod_play_url;
    public String vod_plot;
    public String vod_plot_detail;
    public String vod_plot_name;
    public String vod_points;
    public String vod_points_down;
    public String vod_points_play;
    public String vod_pubdate;
    public String vod_pwd;
    public String vod_pwd_down;
    public String vod_pwd_down_url;
    public String vod_pwd_play;
    public String vod_pwd_play_url;
    public String vod_pwd_url;
    public String vod_rel_art;
    public String vod_rel_vod;
    public String vod_remarks;
    public String vod_reurl;
    public String vod_score;
    public String vod_score_all;
    public String vod_score_num;
    public String vod_serial;
    public String vod_state;
    public String vod_status;
    public String vod_sub;
    public String vod_tag;
    public String vod_time;
    public String vod_time_add;
    public String vod_time_hits;
    public String vod_time_make;
    public String vod_total;
    public String vod_tpl;
    public String vod_tpl_down;
    public String vod_tpl_play;
    public String vod_trysee;
    public String vod_tv;
    public String vod_up;
    public String vod_version;
    public String vod_weekday;
    public String vod_writer;
    public String vod_year;
    public String year;

    public AbsJson$AbsJsonVod(AbsJson owner) {
        this.this$0 = owner;
    }

    public Movie$Video toXmlVideo() {
        Movie$Video video = new Movie$Video();
        video.tag = vod_tag;
        video.yearText = nonNumericYearText();
        video.action = action;
        video.last = vod_time;
        video.id = vod_id;
        try {
            video.tid = Integer.parseInt(type_id);
        } catch (NumberFormatException unused) {
            video.tid = 0;
        }
        video.name = vod_name;
        video.type = type_name;
        video.pic = vod_pic;
        video.lang = vod_lang;
        video.area = vod_area;
        try {
            video.year = Integer.parseInt(firstNonBlank(vod_year, year, vodYear));
        } catch (Throwable unused) {
            video.year = 0;
        }
        video.state = vod_state;
        video.note = firstNonBlank(vod_remarks, remarks, note);
        video.actor = vod_actor;
        video.director = vod_director;
        Movie$Video$UrlBean urlBean = new Movie$Video$UrlBean();
        if (vod_play_from != null && vod_play_url != null) {
            String[] flags = vod_play_from.split("\\$\\$\\$");
            String[] urls = vod_play_url.split("\\$\\$\\$");
            List<Movie$Video$UrlBean$UrlInfo> infoList = new ArrayList<>();
            for (int i = 0; i < flags.length && i < urls.length; i++) {
                if (!flags[i].trim().isEmpty() && !urls[i].trim().isEmpty()) {
                    Movie$Video$UrlBean$UrlInfo info = new Movie$Video$UrlBean$UrlInfo();
                    info.flag = flags[i].trim();
                    info.urls = urls[i];
                    infoList.add(info);
                }
            }
            urlBean.infoList = infoList;
        }
        video.urlBean = urlBean;
        Object flags = firstPresent(vod_flags, vodFlags);
        Object detail = firstPresent(vod_play_detail, vodPlayDetail);
        applyPlayDetailTargets(video, detail);
        applyVodFlagEpisodes(video, flags);
        applyPlayDetailTargets(video, detail);
        video.des = vod_content;
        video.contentJson = articleJson();
        video.style = rawText(style);
        video.episodeMetaJson = jsonText(flags);
        video.playDetailJson = jsonText(detail);
        return video;
    }

    public final Object firstPresent(Object... values) {
        if (values == null) {
            return null;
        }
        for (Object value : values) {
            if (value == null) {
                continue;
            }
            if (value instanceof String && ((String) value).trim().isEmpty()) {
                continue;
            }
            if (value instanceof Collection && ((Collection) value).isEmpty()) {
                continue;
            }
            if (value instanceof Map && ((Map) value).isEmpty()) {
                continue;
            }
            return value;
        }
        return null;
    }

    public final String firstNonBlank(String... values) {
        if (values == null) {
            return "";
        }
        for (String value : values) {
            if (value != null && !value.trim().isEmpty()) {
                return value.trim();
            }
        }
        return "";
    }

    public final String nonNumericYearText() {
        String text = firstNonBlank(vod_year, year, vodYear);
        try {
            Integer.parseInt(text);
            return "";
        } catch (Throwable unused) {
            return text;
        }
    }

    public final void applyVodFlagEpisodes(Movie$Video video, Object flags) {
        if (flags == null) {
            return;
        }
        try {
            JsonElement parsed = JsonParser.parseString(jsonText(flags));
            JsonArray sources;
            if (parsed.isJsonArray()) {
                sources = parsed.getAsJsonArray();
            } else if (parsed.isJsonObject()) {
                sources = firstArray(parsed.getAsJsonObject(), "sources", "playSources",
                        "vodFlags", "vod_flags");
                if (sources == null) {
                    return;
                }
            } else {
                return;
            }
            Movie$Video$UrlBean urlBean = video.urlBean;
            if (urlBean == null) {
                urlBean = new Movie$Video$UrlBean();
                video.urlBean = urlBean;
            }
            if (urlBean.infoList == null) {
                urlBean.infoList = new ArrayList();
            }
            Iterator it = sources.iterator();
            int index = 0;
            while (it.hasNext()) {
                JsonElement element = (JsonElement) it.next();
                if (!element.isJsonObject()) {
                    index++;
                    continue;
                }
                JsonObject source = element.getAsJsonObject();
                String flag = firstString(source, "flag", "show", "name");
                if (flag.isEmpty() && index < video.urlBean.infoList.size()) {
                    flag = video.urlBean.infoList.get(index).flag;
                }
                JsonArray episodes = firstArray(source, "episodes", "items");
                if (episodes == null || episodes.size() == 0) {
                    index++;
                    continue;
                }
                Movie$Video$UrlBean$UrlInfo target = null;
                Iterator infoIt = video.urlBean.infoList.iterator();
                while (infoIt.hasNext()) {
                    Movie$Video$UrlBean$UrlInfo info =
                            (Movie$Video$UrlBean$UrlInfo) infoIt.next();
                    if (info.flag != null && info.flag.equals(flag)) {
                        target = info;
                        break;
                    }
                }
                if (target == null) {
                    target = new Movie$Video$UrlBean$UrlInfo();
                    target.flag = flag;
                    video.urlBean.infoList.add(target);
                }
                target.beanList = new ArrayList();
                Iterator episodeIt = episodes.iterator();
                while (episodeIt.hasNext()) {
                    JsonElement episodeElement = (JsonElement) episodeIt.next();
                    if (!episodeElement.isJsonObject()) {
                        continue;
                    }
                    JsonObject episode = episodeElement.getAsJsonObject();
                    String title = firstString(episode, "name", "title");
                    String url = firstString(episode, "url", "play", "play_url");
                    if (url.isEmpty()) {
                        continue;
                    }
                    if (title.isEmpty()) {
                        title = String.valueOf(target.beanList.size() + 1);
                    }
                    target.beanList.add(new Movie$Video$UrlBean$UrlInfo$InfoBean(title, url,
                            firstString(episode, "subtitle"),
                            firstString(episode, "desc", "description"),
                            firstString(episode, "pic", "image"),
                            firstString(episode, "cover")));
                }
                index++;
            }
        } catch (Throwable unused) {
        }
    }

    public final void applyPlayDetailTargets(Movie$Video video, Object detail) {
        if (detail == null) {
            return;
        }
        Movie$Video$UrlBean urlBean = video.urlBean;
        if (urlBean == null || urlBean.infoList == null) {
            return;
        }
        try {
            List<String> targets = new ArrayList<>();
            String text = jsonText(detail);
            String trimmed = text.trim();
            if (detail instanceof String && !trimmed.startsWith("[")) {
                for (String part : text.split("\\$\\$\\$")) {
                    targets.add(part.trim());
                }
            } else {
                JsonElement parsed = JsonParser.parseString(text);
                if (parsed.isJsonArray()) {
                    Iterator it = parsed.getAsJsonArray().iterator();
                    while (it.hasNext()) {
                        JsonElement element = (JsonElement) it.next();
                        String value;
                        if (element != null && !element.isJsonNull()) {
                            value = element.getAsString().trim();
                        } else {
                            value = "";
                        }
                        targets.add(value);
                    }
                } else if (detail instanceof Collection) {
                    Iterator it2 = ((Collection) detail).iterator();
                    while (it2.hasNext()) {
                        Object item = it2.next();
                        targets.add(item == null ? "" : String.valueOf(item).trim());
                    }
                }
            }
            for (int i = 0; i < video.urlBean.infoList.size() && i < targets.size(); i++) {
                String target = targets.get(i);
                if (!target.isEmpty() && (video.urlBean.infoList.get(i).linkedDetailId == null
                        || video.urlBean.infoList.get(i).linkedDetailId.trim().isEmpty())) {
                    video.urlBean.infoList.get(i).linkedDetailId = target;
                }
            }
        } catch (Throwable unused) {
        }
    }

    public final JsonArray firstArray(JsonObject object, String... names) {
        for (String name : names) {
            JsonElement element = object.get(name);
            if (element != null && element.isJsonArray()) {
                return element.getAsJsonArray();
            }
        }
        return null;
    }

    public final String firstString(JsonObject object, String... names) {
        for (String name : names) {
            JsonElement element = object.get(name);
            if (element != null && !element.isJsonNull()) {
                String text = element.getAsString();
                if (text != null && !text.trim().isEmpty()) {
                    return text.trim();
                }
            }
        }
        return "";
    }

    public final String jsonText(Object value) {
        if (value == null) {
            return "";
        }
        if (value instanceof String) {
            return ((String) value).trim();
        }
        try {
            return new Gson().toJson(value);
        } catch (Throwable unused) {
            return String.valueOf(value);
        }
    }

    public final String rawText(Object value) {
        if (value == null) {
            return "";
        }
        if (value instanceof String) {
            return ((String) value).trim();
        }
        try {
            return new Gson().toJson(value);
        } catch (Throwable unused) {
            return "";
        }
    }

    public final String articleJson() {
        Object value = vod_content_json;
        if (value == null) {
            value = vodContentJson;
            if (value == null) {
                value = vod_article;
            }
        }
        if (value == null) {
            return "";
        }
        if (value instanceof String) {
            return ((String) value).trim();
        }
        try {
            return new Gson().toJson(value);
        } catch (Throwable unused) {
            return "";
        }
    }
}
