// Compile-only declaration; never include in a runtime artifact.
package com.thoughtworks.xstream;

import com.thoughtworks.xstream.io.HierarchicalStreamDriver;

public class XStream {
    public XStream(HierarchicalStreamDriver driver) { }
    public void autodetectAnnotations(boolean mode) { }
    public void processAnnotations(Class type) { }
    public void ignoreUnknownElements() { }
    public Object fromXML(String xml) { throw new AssertionError("compile-only"); }
}
