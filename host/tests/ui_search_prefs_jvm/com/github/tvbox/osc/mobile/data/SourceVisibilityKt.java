package com.github.tvbox.osc.mobile.data;

import com.github.tvbox.osc.bean.SourceBean;
import java.util.ArrayList;
import java.util.List;

/**
 * Test double of the visible-source filter the blocking seam feeds source keys through.
 *
 * <p>It mirrors the released rule (drop entries whose {@code hide} is 1) and records every call so
 * the replay can prove the seam actually consults the filter instead of the raw list.
 */
public final class SourceVisibilityKt {

    public static final List<String> CALLS = new ArrayList<String>();

    private SourceVisibilityKt() {
    }

    public static List<SourceBean> visibleSources(List<SourceBean> sources) {
        CALLS.add("visible:" + (sources == null ? "null" : Integer.toString(sources.size())));
        if (sources == null) {
            return new ArrayList<SourceBean>();
        }
        List<SourceBean> visible = new ArrayList<SourceBean>();
        for (SourceBean source : sources) {
            if (source != null && source.getHide() != 1) {
                visible.add(source);
            }
        }
        return visible;
    }

    public static void reset() {
        CALLS.clear();
    }
}
