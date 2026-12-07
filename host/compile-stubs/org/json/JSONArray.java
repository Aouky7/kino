// Compile-only ABI fixture; never include in a runtime artifact.
package org.json;
public class JSONArray {
    public int length() { throw new AssertionError(); }
    public Object get(int index) { throw new AssertionError(); }
    public String getString(int index) { throw new AssertionError(); }
    public JSONObject getJSONObject(int index) { throw new AssertionError(); }
}
