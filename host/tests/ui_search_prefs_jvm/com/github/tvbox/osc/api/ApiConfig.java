package com.github.tvbox.osc.api;

import com.github.tvbox.osc.bean.SourceBean;
import java.util.ArrayList;
import java.util.List;

/** Test double of the api configuration singleton the blocking seam enumerates sources from. */
public final class ApiConfig {

    public static List<SourceBean> SOURCES = new ArrayList<SourceBean>();
    public static boolean THROWS;
    public static int CALLS;

    private static final ApiConfig INSTANCE = new ApiConfig();

    private ApiConfig() {
    }

    public static ApiConfig get() {
        CALLS++;
        return INSTANCE;
    }

    public List<SourceBean> getSourceBeanList() {
        if (THROWS) {
            throw new IllegalStateException("fixture api failure");
        }
        return SOURCES;
    }

    public static void reset() {
        SOURCES = new ArrayList<SourceBean>();
        THROWS = false;
        CALLS = 0;
    }
}
