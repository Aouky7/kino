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
}
