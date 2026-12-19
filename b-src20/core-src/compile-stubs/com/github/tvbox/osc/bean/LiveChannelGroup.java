// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveChannelGroup {
    public void setGroupName(String value) { throw new AssertionError("compile-only"); }

    public String getGroupName() { throw new AssertionError("compile-only"); }

    public void setGroupPassword(String value) { throw new AssertionError("compile-only"); }

    public void setGroupIndex(int value) { throw new AssertionError("compile-only"); }

    public void setLiveChannels(ArrayList value) { throw new AssertionError("compile-only"); }

    public ArrayList getLiveChannels() { throw new AssertionError("compile-only"); }
}
