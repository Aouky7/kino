// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveChannelItem {
    public String getChannelName() { throw new AssertionError("compile-only"); }

    public void setChannelName(String value) { throw new AssertionError("compile-only"); }

    public ArrayList getChannelUrls() { throw new AssertionError("compile-only"); }

    public void setChannelUrls(ArrayList value) { throw new AssertionError("compile-only"); }

    public ArrayList getChannelSourceNames() { throw new AssertionError("compile-only"); }

    public void setChannelSourceNames(ArrayList value) { throw new AssertionError("compile-only"); }

    public void setChannelIndex(int value) { throw new AssertionError("compile-only"); }

    public void setChannelNum(int value) { throw new AssertionError("compile-only"); }

    public void setChannelLogo(String value) { throw new AssertionError("compile-only"); }

    public void setChannelEpg(String value) { throw new AssertionError("compile-only"); }

    public void setChannelUa(String value) { throw new AssertionError("compile-only"); }

    public void setChannelClick(String value) { throw new AssertionError("compile-only"); }

    public void setChannelFormat(String value) { throw new AssertionError("compile-only"); }

    public void setChannelOrigin(String value) { throw new AssertionError("compile-only"); }

    public void setChannelReferer(String value) { throw new AssertionError("compile-only"); }

    public void setChannelTvgId(String value) { throw new AssertionError("compile-only"); }

    public void setChannelTvgName(String value) { throw new AssertionError("compile-only"); }

    public void setChannelParse(Integer value) { throw new AssertionError("compile-only"); }

    public void setChannelCatchup(com.google.gson.JsonObject value) { throw new AssertionError("compile-only"); }

    public void setChannelHeader(java.util.Map value) { throw new AssertionError("compile-only"); }
}
