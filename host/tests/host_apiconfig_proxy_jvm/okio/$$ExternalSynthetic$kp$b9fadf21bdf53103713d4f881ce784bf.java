// B6a harness double: the shipped synthetic logging helper throws IllegalStateException.
package okio;

import java.util.ArrayList;
import java.util.List;

public final class $$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf {
    public static final List<String> calls = new ArrayList<String>();

    public static void reset() {
        calls.clear();
    }

    public static void m(String message) {
        calls.add(message);
        throw new IllegalStateException(message);
    }
}
