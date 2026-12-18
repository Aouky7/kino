// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveSettingGroup {
    public void setGroupIndex(int value) { throw new AssertionError("compile-only"); }
    public void setGroupName(String value) { throw new AssertionError("compile-only"); }
    public void setLiveSettingItems(ArrayList items) { throw new AssertionError("compile-only"); }
}
