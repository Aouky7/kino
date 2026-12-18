// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

public class LiveSettingItem {
    public void setItemIndex(int value) { throw new AssertionError("compile-only"); }
    public void setItemName(String value) { throw new AssertionError("compile-only"); }
}
