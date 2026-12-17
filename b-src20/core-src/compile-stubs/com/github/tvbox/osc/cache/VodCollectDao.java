// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.cache;
public interface VodCollectDao {
    int delete(VodCollect collect);
    void delete(int id);
    void deleteAll();
    VodCollect getVodCollect(String sourceKey, String vodId);
    long insert(VodCollect collect);
}
