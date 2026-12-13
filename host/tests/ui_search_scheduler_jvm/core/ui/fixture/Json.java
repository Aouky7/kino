package core.ui.fixture;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Minimal JSON reader/writer for the replay fixtures; avoids shipping a parser dependency. */
public final class Json {
    private final String text;
    private int index;

    private Json(String text) {
        this.text = text;
    }

    public static Object parse(String text) {
        Json parser = new Json(text);
        parser.skip();
        Object value = parser.value();
        parser.skip();
        if (parser.index != text.length()) {
            throw new IllegalArgumentException("trailing JSON at " + parser.index);
        }
        return value;
    }

    public static String write(Object value) {
        StringBuilder out = new StringBuilder();
        emit(out, value);
        return out.toString();
    }

    private Object value() {
        char current = peek();
        if (current == '{') {
            return object();
        }
        if (current == '[') {
            return array();
        }
        if (current == '"') {
            return string();
        }
        if (text.startsWith("true", index)) {
            index += 4;
            return Boolean.TRUE;
        }
        if (text.startsWith("false", index)) {
            index += 5;
            return Boolean.FALSE;
        }
        if (text.startsWith("null", index)) {
            index += 4;
            return null;
        }
        return number();
    }

    private Map<String, Object> object() {
        Map<String, Object> map = new LinkedHashMap<String, Object>();
        index++;
        skip();
        if (peek() == '}') {
            index++;
            return map;
        }
        while (true) {
            skip();
            String key = string();
            skip();
            expect(':');
            skip();
            map.put(key, value());
            skip();
            char next = peek();
            index++;
            if (next == '}') {
                return map;
            }
            if (next != ',') {
                throw new IllegalArgumentException("expected ',' at " + (index - 1));
            }
        }
    }

    private List<Object> array() {
        List<Object> list = new ArrayList<Object>();
        index++;
        skip();
        if (peek() == ']') {
            index++;
            return list;
        }
        while (true) {
            skip();
            list.add(value());
            skip();
            char next = peek();
            index++;
            if (next == ']') {
                return list;
            }
            if (next != ',') {
                throw new IllegalArgumentException("expected ',' at " + (index - 1));
            }
        }
    }

    private String string() {
        expect('"');
        StringBuilder out = new StringBuilder();
        while (true) {
            char current = text.charAt(index++);
            if (current == '"') {
                return out.toString();
            }
            if (current != '\\') {
                out.append(current);
                continue;
            }
            char escape = text.charAt(index++);
            switch (escape) {
                case '"': out.append('"'); break;
                case '\\': out.append('\\'); break;
                case '/': out.append('/'); break;
                case 'b': out.append('\b'); break;
                case 'f': out.append('\f'); break;
                case 'n': out.append('\n'); break;
                case 'r': out.append('\r'); break;
                case 't': out.append('\t'); break;
                case 'u':
                    out.append((char) Integer.parseInt(text.substring(index, index + 4), 16));
                    index += 4;
                    break;
                default: throw new IllegalArgumentException("bad escape \\" + escape);
            }
        }
    }

    private Number number() {
        int start = index;
        while (index < text.length() && "+-0123456789.eE".indexOf(text.charAt(index)) >= 0) {
            index++;
        }
        String raw = text.substring(start, index);
        if (raw.indexOf('.') >= 0 || raw.indexOf('e') >= 0 || raw.indexOf('E') >= 0) {
            return Double.valueOf(raw);
        }
        return Long.valueOf(raw);
    }

    private void skip() {
        while (index < text.length() && Character.isWhitespace(text.charAt(index))) {
            index++;
        }
    }

    private char peek() {
        return text.charAt(index);
    }

    private void expect(char wanted) {
        if (text.charAt(index) != wanted) {
            throw new IllegalArgumentException("expected '" + wanted + "' at " + index);
        }
        index++;
    }

    private static void emit(StringBuilder out, Object value) {
        if (value == null) {
            out.append("null");
        } else if (value instanceof String) {
            quote(out, (String) value);
        } else if (value instanceof Map) {
            out.append('{');
            boolean first = true;
            for (Map.Entry<?, ?> entry : ((Map<?, ?>) value).entrySet()) {
                if (!first) {
                    out.append(',');
                }
                first = false;
                quote(out, String.valueOf(entry.getKey()));
                out.append(':');
                emit(out, entry.getValue());
            }
            out.append('}');
        } else if (value instanceof List) {
            out.append('[');
            boolean first = true;
            for (Object item : (List<?>) value) {
                if (!first) {
                    out.append(',');
                }
                first = false;
                emit(out, item);
            }
            out.append(']');
        } else if (value instanceof Boolean || value instanceof Number) {
            out.append(value);
        } else {
            quote(out, String.valueOf(value));
        }
    }

    private static void quote(StringBuilder out, String value) {
        out.append('"');
        for (int i = 0; i < value.length(); i++) {
            char current = value.charAt(i);
            switch (current) {
                case '"': out.append("\\\""); break;
                case '\\': out.append("\\\\"); break;
                case '\n': out.append("\\n"); break;
                case '\r': out.append("\\r"); break;
                case '\t': out.append("\\t"); break;
                default:
                    if (current < 0x20) {
                        out.append(String.format("\\u%04x", (int) current));
                    } else {
                        out.append(current);
                    }
            }
        }
        out.append('"');
    }
}
