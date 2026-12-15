package com.github.tvbox.osc.data;

import com.github.tvbox.osc.cache.CacheDao;
import com.github.tvbox.osc.cache.VodCollectDao;
import com.github.tvbox.osc.cache.VodRecordDao;

/**
 * Concrete database handle the recording builder returns. The three DAOs are never used
 * by the reviewed members, so they stay null.
 */
public class FakeAppDataBase extends AppDataBase {
    @Override
    public CacheDao getCacheDao() {
        return null;
    }

    @Override
    public VodCollectDao getVodCollectDao() {
        return null;
    }

    @Override
    public VodRecordDao getVodRecordDao() {
        return null;
    }
}
