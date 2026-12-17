// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.data;

import com.github.tvbox.osc.cache.VodCollectDao;
import com.github.tvbox.osc.cache.VodRecordDao;
import androidx.room.RoomDatabase;

public abstract class AppDataBase extends RoomDatabase {
    public abstract VodCollectDao getVodCollectDao();
    public abstract VodRecordDao getVodRecordDao();
}
