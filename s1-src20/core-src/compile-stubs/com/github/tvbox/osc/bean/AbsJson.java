// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

public class AbsJson {
    public AbsXml toAbsXml() { throw new AssertionError("compile-only"); }
}
