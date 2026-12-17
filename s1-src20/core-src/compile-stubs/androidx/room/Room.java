// Compile-only declaration; never include in a runtime artifact.
package androidx.room;

import android.content.Context;

public final class Room {
    private Room() { }

    public static <T extends RoomDatabase> RoomDatabase.Builder<T> databaseBuilder(
            Context context, Class<T> klass, String name) {
        throw new AssertionError("compile-only");
    }
}
