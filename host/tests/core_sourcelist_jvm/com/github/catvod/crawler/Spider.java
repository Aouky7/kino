package com.github.catvod.crawler;

import android.content.Context;
import java.util.HashMap;

/** Plugin provider boundary double: the real Spider class is never loaded. */
public class Spider {
    public void init(Context context) { }

    public void init(Context context, String extend) { }

    public String homeContent(boolean filter) { return ""; }

    public String homeVideoContent() { return ""; }

    public String categoryContent(String tid, String page, boolean filter, HashMap extend) { return ""; }

    public String detailContent(java.util.List<String> ids) { return ""; }

    public String searchContent(String key, boolean quick) { return ""; }

    public String searchContent(String key, boolean quick, String page) { return ""; }

    public String playerContent(String flag, String id, java.util.List<String> vipFlags) { return ""; }

    public boolean manualVideoCheck() { return false; }

    public boolean isVideoFormat(String url) { return false; }
}
