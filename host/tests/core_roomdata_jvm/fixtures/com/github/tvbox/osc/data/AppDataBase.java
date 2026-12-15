package com.github.tvbox.osc.data;

import androidx.room.RoomDatabase;
import com.github.tvbox.osc.cache.VodHistoryStore;
import com.github.tvbox.osc.cache.VodRecordDao;
import fixture.Trace;

public class AppDataBase extends RoomDatabase {
    public VodRecordDao getVodRecordDao() {
        Trace.add("db.getVodRecordDao");
        return VodHistoryStore.dao();
    }
}
