package fixture;

import java.util.ArrayList;
import java.util.List;

/** Shared observation log for the isolated JVM doubles. */
public final class Trace {
    private static final List<String> EVENTS = new ArrayList<String>();

    private Trace() { }

    public static void reset() {
        EVENTS.clear();
    }

    public static void add(String event) {
        EVENTS.add(event);
    }

    public static List<String> events() {
        return new ArrayList<String>(EVENTS);
    }
}
