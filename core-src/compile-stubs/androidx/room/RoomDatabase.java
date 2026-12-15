// Compile-only declaration; never include in a runtime artifact.
package androidx.room;

import androidx.room.migration.Migration;
import androidx.sqlite.db.SupportSQLiteDatabase;

public abstract class RoomDatabase {
    public void runInTransaction(Runnable body) { throw new AssertionError("compile-only"); }

    public boolean isOpen() { throw new AssertionError("compile-only"); }

    public void close() { throw new AssertionError("compile-only"); }

    public static class Builder<T extends RoomDatabase> {
        public Builder<T> setJournalMode(JournalMode journalMode) { throw new AssertionError("compile-only"); }

        public Builder<T> addMigrations(Migration... migrations) { throw new AssertionError("compile-only"); }

        public Builder<T> addCallback(Callback callback) { throw new AssertionError("compile-only"); }

        public Builder<T> allowMainThreadQueries() { throw new AssertionError("compile-only"); }

        public T build() { throw new AssertionError("compile-only"); }
    }

    public enum JournalMode {
        AUTOMATIC,
        TRUNCATE,
        WRITE_AHEAD_LOGGING
    }

    public abstract static class Callback {
        public void onCreate(SupportSQLiteDatabase database) { }

        public void onOpen(SupportSQLiteDatabase database) { }
    }
}
