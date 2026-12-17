package org.json;

import java.util.*;

public class JSONArray {
    final List<Object> values = new ArrayList<>();
    public JSONArray() {}
    public int length() { return values.size(); }
    public JSONArray put(Object value) { values.add(value); return this; }
    public Object get(int index) throws JSONException {
        try { return values.get(index); } catch (IndexOutOfBoundsException error) { throw new JSONException("index"); }
    }
    public String getString(int index) throws JSONException { return String.valueOf(get(index)); }
    public JSONObject getJSONObject(int index) throws JSONException {
        Object value = get(index);
        if (!(value instanceof JSONObject)) throw new JSONException("object");
        return (JSONObject) value;
    }
    public JSONObject optJSONObject(int index) {
        Object value = opt(index);
        return value instanceof JSONObject ? (JSONObject) value : null;
    }
    public Object opt(int index) { return index >= 0 && index < values.size() ? values.get(index) : null; }
    public String optString(int index) { return optString(index, ""); }
    public String optString(int index, String fallback) {
        Object value = opt(index);
        return value == null || value == JSONObject.NULL ? fallback : String.valueOf(value);
    }
    public JSONArray put(int index, Object value) {
        if (index < 0) return this;
        while (values.size() <= index) values.add(JSONObject.NULL);
        values.set(index, value);
        return this;
    }
    @Override public String toString() { return values.toString(); }
}
