package android.content;

import java.util.HashMap;
import java.util.Map;

public class SharedPreferences {
    public final Map<String, String> values = new HashMap<String, String>();

    public String getString(String key, String fallback) {
        String value = values.get(key);
        return value == null ? fallback : value;
    }

    public Editor edit() { return new Editor(this); }

    public static class Editor {
        private final SharedPreferences owner;
        Editor(SharedPreferences owner) { this.owner = owner; }
        public Editor putString(String key, String value) { owner.values.put(key, value); return this; }
        public boolean commit() { return true; }
        public void apply() { }
    }
}
