package com.github.tvbox.osc.mobile.data;

import com.github.tvbox.osc.bean.SourceBean;
import java.util.ArrayList;
import java.util.List;

public abstract class SourceVisibilityKt {
    private SourceVisibilityKt() {
    }

    public static final List<SourceBean> visibleSources(List<SourceBean> sources) {
        List<SourceBean> visible = new ArrayList<>();
        if (sources == null) {
            return visible;
        }
        for (SourceBean source : sources) {
            if (source.getHide() != 1) {
                visible.add(source);
            }
        }
        return visible;
    }
}
