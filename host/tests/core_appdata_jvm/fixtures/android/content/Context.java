package android.content;

import java.io.File;

import fixture.Trace;

/** Maps the database name under the case directory and records the lookup. */
public class Context {
    public File getDatabasePath(String name) {
        Trace.event("context.getDatabasePath:" + name);
        return new File(Trace.root(), name);
    }
}
