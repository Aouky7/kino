package com.github.tvbox.osc.data;

import androidx.room.migration.Migration;
import androidx.sqlite.db.SupportSQLiteDatabase;

/**
 * Source owner for the 1 to 2 migration: add {@code apiUrl} to {@code vodRecord} and the
 * unique index over {@code (apiUrl, sourceKey, vodId)}. The constructor stays frozen.
 */
class AppDataManager$1 extends Migration {

    public AppDataManager$1(int startVersion, int endVersion) {
        super(startVersion, endVersion);
    }

    @Override
    public void migrate(SupportSQLiteDatabase database) {
        database.execSQL("ALTER TABLE `vodRecord` ADD COLUMN `apiUrl` TEXT");
        database.execSQL("CREATE UNIQUE INDEX `index_vodRecord_apiUrl_sourceKey_vodId`"
                + " ON `vodRecord` (`apiUrl`, `sourceKey`, `vodId`)");
    }
}
