// B1b: bounded LRU map backing sortCache (5 entries, access order).
package com.github.tvbox.osc.viewmodel;

import java.util.LinkedHashMap;
import java.util.Map;

public class SourceViewModel$1 extends LinkedHashMap {
    public SourceViewModel$1(int initialCapacity, float loadFactor, boolean accessOrder) {
        super(initialCapacity, loadFactor, accessOrder);
    }

    @Override
    public boolean removeEldestEntry(Map.Entry eldest) {
        return size() > 5;
    }
}
