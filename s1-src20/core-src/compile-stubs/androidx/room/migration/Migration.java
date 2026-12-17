// Compile-only declaration; never include in a runtime artifact.
package androidx.room.migration;

import androidx.sqlite.db.SupportSQLiteDatabase;

public abstract class Migration {
    public Migration(int startVersion, int endVersion) {
    }

    public abstract void migrate(SupportSQLiteDatabase database);
}
