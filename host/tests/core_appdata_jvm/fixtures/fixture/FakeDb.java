package fixture;

import androidx.sqlite.db.SupportSQLiteDatabase;

/** Records every statement the migration or callback channel sends. */
public class FakeDb implements SupportSQLiteDatabase {
    @Override
    public void execSQL(String sql) {
        Trace.event("db.execSQL:" + sql);
    }
}
