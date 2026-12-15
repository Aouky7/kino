package androidx.room.migration;

import androidx.sqlite.db.SupportSQLiteDatabase;

/** Recording stand-in that keeps the migration version pair visible to the harness. */
public abstract class Migration {
    public final int start;
    public final int end;

    public Migration(int startVersion, int endVersion) {
        this.start = startVersion;
        this.end = endVersion;
    }

    public abstract void migrate(SupportSQLiteDatabase database);
}
