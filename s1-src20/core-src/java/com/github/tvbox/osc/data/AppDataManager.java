package com.github.tvbox.osc.data;

import java.io.File;

import android.content.Context;
import androidx.room.Room;
import androidx.room.RoomDatabase;
import androidx.room.migration.Migration;

import com.github.tvbox.osc.base.App;
import com.github.tvbox.osc.util.FileUtils;
import org.xwalk.core.$$ExternalSynthetic$kp$247fdc3553c8fbcc43585ba6542494ad;

/**
 * Source owner for the application Room database lifecycle.
 *
 * <p>{@code init()} keeps the double-checked singleton; {@code get()} builds the database
 * once through {@code Room.databaseBuilder} with TRUNCATE journal mode, the 1 to 2
 * migration, the pass-through callback and main-thread queries allowed; {@code dbPath()}
 * is the constant database file name; {@code backup} and {@code restore} copy around a
 * closed handle. {@code <clinit>} and the private constructor stay frozen in the
 * reference class because they only carry the migration instance and nothing else.
 */
public class AppDataManager {

    private static final int DB_FILE_VERSION = 3;
    private static final String DB_NAME = "koreplay";
    static final Migration MIGRATION_1_2 = new AppDataManager$1(1, 2);
    private static AppDataBase dbInstance;
    private static AppDataManager manager;

    private AppDataManager() {
    }

    public static void init() {
        if (manager == null) {
            synchronized (AppDataManager.class) {
                if (manager == null) {
                    manager = new AppDataManager();
                }
            }
        }
    }

    public static AppDataBase get() {
        if (manager == null) {
            $$ExternalSynthetic$kp$247fdc3553c8fbcc43585ba6542494ad.m("AppDataManager is no init");
            return null;
        }
        if (dbInstance == null) {
            dbInstance = (AppDataBase) Room.databaseBuilder(App.getInstance(), AppDataBase.class, dbPath())
                    .setJournalMode(RoomDatabase.JournalMode.TRUNCATE)
                    .addMigrations(MIGRATION_1_2)
                    .addCallback(new AppDataManager$2())
                    .allowMainThreadQueries()
                    .build();
        }
        return dbInstance;
    }

    public static String dbPath() {
        return DB_NAME + ".v" + DB_FILE_VERSION + ".db";
    }

    public static boolean backup(File file) {
        // Held as RoomDatabase so the emitted call resolves at the declaring owner,
        // exactly like the frozen class, instead of through the AppDataBase subtype.
        RoomDatabase open = dbInstance;
        if (open != null && open.isOpen()) {
            open.close();
        }
        // Typed as Context so the call resolves at the declaring owner like the
        // frozen class, not at the App subtype the instance actually has.
        Context context = App.getInstance();
        File database = context.getDatabasePath(dbPath());
        if (database.exists()) {
            FileUtils.copyFile(database, file);
            return true;
        }
        return false;
    }

    public static boolean restore(File file) {
        RoomDatabase open = dbInstance;
        if (open != null && open.isOpen()) {
            open.close();
        }
        // Typed as Context so the call resolves at the declaring owner like the
        // frozen class, not at the App subtype the instance actually has.
        Context context = App.getInstance();
        File database = context.getDatabasePath(dbPath());
        if (database.exists()) {
            database.delete();
        }
        if (!database.getParentFile().exists()) {
            database.getParentFile().mkdirs();
        }
        FileUtils.copyFile(file, database);
        return true;
    }
}
