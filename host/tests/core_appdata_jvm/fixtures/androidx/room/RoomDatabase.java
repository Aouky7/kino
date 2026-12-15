package androidx.room;

import androidx.room.migration.Migration;
import androidx.sqlite.db.SupportSQLiteDatabase;

import com.github.tvbox.osc.data.FakeAppDataBase;
import fixture.Trace;

/** Recording stand-in for the AndroidX base class; no Android code runs. */
public abstract class RoomDatabase {

    public boolean isOpen() {
        Trace.event("db.isOpen:" + Trace.dbOpen());
        return Trace.dbOpen();
    }

    public void close() {
        Trace.event("db.close");
        Trace.dbOpen(false);
    }

    public static class Builder<T extends RoomDatabase> {
        public Builder<T> setJournalMode(JournalMode journalMode) {
            Trace.event("builder.journal:" + journalMode.name());
            return this;
        }

        public Builder<T> addMigrations(Migration... migrations) {
            StringBuilder text = new StringBuilder("builder.migrations:" + migrations.length);
            for (Migration migration : migrations) {
                text.append(':').append(migration.start).append("->").append(migration.end);
            }
            Trace.event(text.toString());
            return this;
        }

        public Builder<T> addCallback(Callback callback) {
            Trace.event("builder.callback:" + callback.getClass().getName());
            return this;
        }

        public Builder<T> allowMainThreadQueries() {
            Trace.event("builder.mainThread");
            return this;
        }

        @SuppressWarnings("unchecked")
        public T build() {
            Trace.event("builder.build");
            Trace.dbOpen(true);
            return (T) new FakeAppDataBase();
        }
    }

    public enum JournalMode {
        AUTOMATIC,
        TRUNCATE,
        WRITE_AHEAD_LOGGING
    }

    public abstract static class Callback {
        public void onCreate(SupportSQLiteDatabase database) {
            Trace.event("callback.super.onCreate");
        }

        public void onOpen(SupportSQLiteDatabase database) {
            Trace.event("callback.super.onOpen");
        }
    }
}
