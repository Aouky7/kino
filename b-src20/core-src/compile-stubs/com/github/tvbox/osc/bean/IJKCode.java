// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

import java.util.LinkedHashMap;

public class IJKCode {
    public String getName() { throw new AssertionError("compile-only"); }
    public void setName(String value) { throw new AssertionError("compile-only"); }
    public void setOption(LinkedHashMap options) { throw new AssertionError("compile-only"); }
    public void selected(boolean value) { throw new AssertionError("compile-only"); }
}
