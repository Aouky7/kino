package core.ui.fixture;

import java.util.ArrayList;
import java.util.List;

/** Shared observation log for the UI search scheduler doubles; no Android, no network. */
public final class SchedulerBridge {
    public static final List<String> EVENTS = new ArrayList<String>();
    public static final List<String> NETWORK = new ArrayList<String>();
    public static Object lastScope;
    public static Object lastJob;
    public static String lastBlockClass = "";

    private SchedulerBridge() {
    }

    public static void reset() {
        EVENTS.clear();
        NETWORK.clear();
        lastScope = null;
        lastJob = null;
        lastBlockClass = "";
    }

    public static void event(String value) {
        EVENTS.add(value);
    }

    public static void network(String value) {
        NETWORK.add(value);
    }
}
