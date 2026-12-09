// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.cache;

import androidx.lifecycle.LiveData;
import java.util.List;

public interface VodRecordDao {
    int delete(VodRecord record);
    void delete(String apiUrl, String sourceKey, String vodId);
    void deleteAll(String apiUrl);
    List<VodRecord> getAll(String apiUrl, int limit);
    VodRecord getVodRecord(String apiUrl, String sourceKey, String vodId);
    long insert(VodRecord record);
    LiveData<List<VodRecord>> observeHistory(String apiUrl);
}
