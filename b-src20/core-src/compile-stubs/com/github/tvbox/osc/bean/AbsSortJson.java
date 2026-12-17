// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

public class AbsSortJson {
    public AbsSortXml toAbsSortXml() { throw new AssertionError("compile-only"); }
}
