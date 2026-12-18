// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

public class ParseBean {
    public String getClick() { throw new AssertionError("compile-only"); }
    public String getExt() { throw new AssertionError("compile-only"); }
    public String getName() { throw new AssertionError("compile-only"); }
    public int getType() { throw new AssertionError("compile-only"); }
    public String getUrl() { throw new AssertionError("compile-only"); }
    public void setClick(String value) { throw new AssertionError("compile-only"); }
    public void setDefault(boolean value) { throw new AssertionError("compile-only"); }
    public void setExt(String value) { throw new AssertionError("compile-only"); }
    public void setName(String value) { throw new AssertionError("compile-only"); }
    public void setType(int value) { throw new AssertionError("compile-only"); }
    public void setUrl(String value) { throw new AssertionError("compile-only"); }
}
