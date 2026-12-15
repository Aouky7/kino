package androidx.room;

import android.content.Context;

import fixture.Trace;

/** Recording stand-in for {@code Room.databaseBuilder}. */
public final class Room {
    private Room() { }

    public static <T extends RoomDatabase> RoomDatabase.Builder<T> databaseBuilder(
            Context context, Class<T> klass, String name) {
        Trace.event("room.builder:" + name + ':' + klass.getName());
        return new RoomDatabase.Builder<T>();
    }
}
