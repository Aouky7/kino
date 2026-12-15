package fixture;

import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Records what the doubles were asked to do, for one isolated replay case. */
public final class Trace {
    private static final List<String> EVENTS = new ArrayList<String>();
    private static File root;
    private static boolean dbOpen;

    private Trace() { }

    public static void reset(File directory) {
        EVENTS.clear();
        root = directory;
        dbOpen = false;
    }

    public static void event(String text) {
        EVENTS.add(text);
    }

    public static List<String> events() {
        return Collections.unmodifiableList(EVENTS);
    }

    public static File root() {
        return root;
    }

    public static boolean dbOpen() {
        return dbOpen;
    }

    public static void dbOpen(boolean open) {
        dbOpen = open;
    }
}
