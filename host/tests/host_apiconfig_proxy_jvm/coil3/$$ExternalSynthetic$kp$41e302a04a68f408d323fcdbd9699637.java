// B6a harness double: the shipped synthetic logging helper throws IllegalArgumentException.
package coil3;

import java.util.ArrayList;
import java.util.List;

public final class $$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637 {
    public static final List<String> calls = new ArrayList<String>();

    public static void reset() {
        calls.clear();
    }

    public static void m(String message) {
        calls.add(message);
        throw new IllegalArgumentException(message);
    }
}
