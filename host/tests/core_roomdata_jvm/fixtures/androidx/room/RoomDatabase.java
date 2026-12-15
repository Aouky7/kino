package androidx.room;

import fixture.Trace;

public class RoomDatabase {
    public void runInTransaction(Runnable body) {
        Trace.add("tx.begin:" + (body == null ? "null" : body.getClass().getName()));
        if (body == null) {
            return;
        }
        body.run();
        Trace.add("tx.end");
    }
}
