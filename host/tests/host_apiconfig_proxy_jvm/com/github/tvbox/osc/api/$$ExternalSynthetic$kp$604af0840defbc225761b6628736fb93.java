// B6a harness double: the shipped synthetic predicate that clearNodeSites() hands to
// Collection.removeIf.  It delegates to the same ApiConfig.isNodeJsSource the reference
// class calls, so both sides filter identical beans.
package com.github.tvbox.osc.api;

import com.github.tvbox.osc.bean.SourceBean;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;

public final class $$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93
        implements Predicate {
    public static final List<String> calls = new ArrayList<String>();

    public static void reset() {
        calls.clear();
    }

    public boolean test(Object value) {
        SourceBean bean = (SourceBean) value;
        calls.add("test:" + (bean == null ? "null" : bean.getKey()));
        return ApiConfig.isNodeJsSource(bean);
    }
}
