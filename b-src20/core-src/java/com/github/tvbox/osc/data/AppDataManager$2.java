package com.github.tvbox.osc.data;

import androidx.room.RoomDatabase;
import androidx.sqlite.db.SupportSQLiteDatabase;

/**
 * Source owner for the builder callback installed by {@code get()}: both hooks delegate to
 * the platform callback and change nothing. The constructor stays frozen.
 */
class AppDataManager$2 extends RoomDatabase.Callback {

    public AppDataManager$2() {
    }

    @Override
    public void onCreate(SupportSQLiteDatabase database) {
        super.onCreate(database);
    }

    @Override
    public void onOpen(SupportSQLiteDatabase database) {
        super.onOpen(database);
    }
}
