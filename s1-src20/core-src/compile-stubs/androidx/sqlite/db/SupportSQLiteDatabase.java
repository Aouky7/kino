// Compile-only declaration; never include in a runtime artifact.
package androidx.sqlite.db;

public interface SupportSQLiteDatabase {
    void execSQL(String sql);
}
