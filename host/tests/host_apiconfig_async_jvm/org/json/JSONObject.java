// B5d harness double: carries the JSON text the jar loader reported.
package org.json;

public class JSONObject {
    public String text;

    public JSONObject() { }

    public JSONObject(String value) {
        text = value;
    }

    public String toString() {
        return text == null ? "{}" : text;
    }
}
