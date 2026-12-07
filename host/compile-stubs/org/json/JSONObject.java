// Compile-only ABI fixture; never include in a runtime artifact.
package org.json;
public class JSONObject {
    public JSONObject() { throw new AssertionError(); }
    public JSONObject(String text) { throw new AssertionError(); }
    public boolean has(String name) { throw new AssertionError(); }
    public Object opt(String name) { throw new AssertionError(); }
    public JSONArray optJSONArray(String name) { throw new AssertionError(); }
    public long getLong(String name) { throw new AssertionError(); }
    public int getInt(String name) { throw new AssertionError(); }
    public String getString(String name) { throw new AssertionError(); }
    public JSONObject getJSONObject(String name) { throw new AssertionError(); }
    public JSONArray getJSONArray(String name) { throw new AssertionError(); }
    public Object get(String name) { throw new AssertionError(); }
    public String optString(String name) { throw new AssertionError(); }
    public String optString(String name, String fallback) { throw new AssertionError(); }
    public int optInt(String name, int fallback) { throw new AssertionError(); }
    public JSONObject optJSONObject(String name) { throw new AssertionError(); }
}
