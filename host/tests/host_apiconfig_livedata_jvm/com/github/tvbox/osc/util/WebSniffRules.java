// B5b harness double: records the rules/ads arrays handed to WebSniffRules.
package com.github.tvbox.osc.util;

import com.google.gson.JsonArray;
import java.util.ArrayList;
import java.util.List;

public final class WebSniffRules {
    public static final List<String> calls = new ArrayList<String>();

    private WebSniffRules() { }

    public static void reset() { calls.clear(); }

    public static void load(JsonArray rules, JsonArray ads) {
        calls.add("load:" + (rules == null ? "null" : String.valueOf(rules.size()))
                + ":" + (ads == null ? "null" : String.valueOf(ads.size())));
    }
}
