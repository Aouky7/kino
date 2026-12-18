package org.json;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Tiny JSON reader for the org.json boundary double; no Android dependency. */
final class Json {
    private final String text;
    private int index;

    private Json(String text) { this.text = text; }

    static Object parse(String text) throws JSONException {
        Json reader = new Json(text == null ? "" : text);
        Object value = reader.value();
        reader.skip();
        if (reader.index != reader.text.length()) throw new JSONException("trailing text");
        return value;
    }

    private Object value() throws JSONException {
        skip();
        if (index >= text.length()) throw new JSONException("eof");
        char c = text.charAt(index);
        if (c == '{') return object();
        if (c == '[') return array();
        if (c == '"') return string();
        if (text.startsWith("true", index)) { index += 4; return Boolean.TRUE; }
        if (text.startsWith("false", index)) { index += 5; return Boolean.FALSE; }
        if (text.startsWith("null", index)) { index += 4; return JSONObject.NULL; }
        return number();
    }

    private Map<String, Object> object() throws JSONException {
        Map<String, Object> values = new LinkedHashMap<String, Object>();
        index++;
        skip();
        if (peek() == '}') { index++; return values; }
        while (true) {
            skip();
            String key = string();
            skip();
            expect(':');
            values.put(key, value());
            skip();
            char c = next();
            if (c == '}') return values;
            if (c != ',') throw new JSONException("object");
        }
    }

    private List<Object> array() throws JSONException {
        List<Object> values = new ArrayList<Object>();
        index++;
        skip();
        if (peek() == ']') { index++; return values; }
        while (true) {
            values.add(value());
            skip();
            char c = next();
            if (c == ']') return values;
            if (c != ',') throw new JSONException("array");
        }
    }

    private String string() throws JSONException {
        expect('"');
        StringBuilder builder = new StringBuilder();
        while (index < text.length()) {
            char c = text.charAt(index++);
            if (c == '"') return builder.toString();
            if (c != '\\') { builder.append(c); continue; }
            if (index >= text.length()) break;
            char escape = text.charAt(index++);
            switch (escape) {
                case 'n': builder.append('\n'); break;
                case 'r': builder.append('\r'); break;
                case 't': builder.append('\t'); break;
                case 'b': builder.append('\b'); break;
                case 'f': builder.append('\f'); break;
                case 'u':
                    builder.append((char) Integer.parseInt(text.substring(index, index + 4), 16));
                    index += 4;
                    break;
                default: builder.append(escape);
            }
        }
        throw new JSONException("string");
    }

    private Number number() throws JSONException {
        int start = index;
        while (index < text.length() && "+-0123456789.eE".indexOf(text.charAt(index)) >= 0) index++;
        String raw = text.substring(start, index);
        if (raw.isEmpty()) throw new JSONException("number");
        if (raw.indexOf('.') < 0 && raw.indexOf('e') < 0 && raw.indexOf('E') < 0) {
            try { return Long.valueOf(raw); } catch (NumberFormatException ignored) { }
        }
        return Double.valueOf(raw);
    }

    private void skip() {
        while (index < text.length() && Character.isWhitespace(text.charAt(index))) index++;
    }

    private char peek() { return index < text.length() ? text.charAt(index) : '\0'; }

    private char next() { return index < text.length() ? text.charAt(index++) : '\0'; }

    private void expect(char wanted) throws JSONException {
        if (next() != wanted) throw new JSONException("expected " + wanted);
    }
}
