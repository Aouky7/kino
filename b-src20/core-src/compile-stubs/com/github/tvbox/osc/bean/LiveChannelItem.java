// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveChannelItem {
    public String getChannelName() { throw new AssertionError("compile-only"); }

    public ArrayList getChannelUrls() { throw new AssertionError("compile-only"); }

    public void setChannelUrls(ArrayList value) { throw new AssertionError("compile-only"); }

    public ArrayList getChannelSourceNames() { throw new AssertionError("compile-only"); }

    public void setChannelSourceNames(ArrayList value) { throw new AssertionError("compile-only"); }
}
