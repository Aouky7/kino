package org.greenrobot.eventbus;

import com.github.tvbox.osc.bean.AbsXml;
import com.github.tvbox.osc.bean.Movie;
import com.github.tvbox.osc.event.RefreshEvent;
import core.search.fixture.SearchBridge;
import java.util.List;

public class EventBus {
    private static final EventBus DEFAULT = new EventBus();

    public static EventBus getDefault() { return DEFAULT; }

    public void post(Object event) {
        if (event instanceof RefreshEvent) {
            RefreshEvent refresh = (RefreshEvent) event;
            Object payload = refresh.getObj();
            SearchBridge.event("eventbus.post:RefreshEvent:" + refresh.getCode() + describe(payload));
        } else {
            SearchBridge.event("eventbus.post:" + (event == null ? "null" : event.getClass().getName()));
        }
    }

    static String describe(Object payload) {
        if (!(payload instanceof AbsXml)) return ":payload=" + (payload == null ? "null" : payload.getClass().getName());
        AbsXml xml = (AbsXml) payload;
        Movie movie = xml.movie;
        List<?> videos = movie == null ? null : movie.videoList;
        return ":sourceKey=" + xml.sourceKey + ":searchToken=" + xml.searchToken
                + ":videos=" + (videos == null ? -1 : videos.size());
    }

    public void register(Object subscriber) { }

    public void unregister(Object subscriber) { }
}
