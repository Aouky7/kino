"""Explicit test dependency substitutes; no collection target is defined here."""
SOURCES = {
'com/github/tvbox/osc/bean/VodInfo.java': '''package com.github.tvbox.osc.bean;
public class VodInfo { public String id, name, pic; }
''',
'com/github/tvbox/osc/data/AppDataManager.java': '''package com.github.tvbox.osc.data;
import core.collect.fixture.CollectBridge;
public final class AppDataManager {
 public static AppDataBase get() { CollectBridge.event("getDB"); return CollectBridge.db; }
}
''',
'com/github/tvbox/osc/data/AppDataBase.java': '''package com.github.tvbox.osc.data;
import com.github.tvbox.osc.cache.*;
import core.collect.fixture.CollectBridge;
public class AppDataBase extends androidx.room.RoomDatabase {
 public VodCollectDao getVodCollectDao() { CollectBridge.event("getDAO"); return new CollectBridge.TestDao(); }
 public VodRecordDao getVodRecordDao() { throw new AssertionError("History dependency must stay unused"); }
}
''',
'androidx/room/RoomDatabase.java': '''package androidx.room;
import core.collect.fixture.CollectBridge;
public abstract class RoomDatabase {
 public void runInTransaction(Runnable action) {
  CollectBridge.event("tx.enter"); CollectBridge.request("begin");
  try { action.run(); CollectBridge.request("commit"); CollectBridge.event("tx.commit"); }
  catch (RuntimeException e) { CollectBridge.request("rollback"); CollectBridge.event("tx.rollback"); throw e; }
  catch (Error e) { CollectBridge.request("rollback"); CollectBridge.event("tx.rollback"); throw e; }
  finally { CollectBridge.event("tx.end"); }
 }
}
''',
'androidx/lifecycle/LiveData.java': '''package androidx.lifecycle;
public class LiveData<T> { }
''',
'com/github/tvbox/osc/cache/VodRecord.java': '''package com.github.tvbox.osc.cache;
public class VodRecord { public String apiUrl,sourceKey,vodId,dataJson; public long updateTime; }
''',
'com/github/tvbox/osc/cache/VodRecordDao.java': '''package com.github.tvbox.osc.cache;
public interface VodRecordDao {
 VodRecord getVodRecord(String api,String source,String id);
 java.util.List<VodRecord> getAll(String api,int limit);
 int delete(VodRecord record); long insert(VodRecord record);
}
''',
'com/google/gson/ExclusionStrategy.java': '''package com.google.gson;
public interface ExclusionStrategy { boolean shouldSkipClass(Class<?> type); boolean shouldSkipField(FieldAttributes field); }
''',
'com/google/gson/FieldAttributes.java': '''package com.google.gson;
public class FieldAttributes {
 public Class<?> getDeclaringClass() { throw new AssertionError("Unused history dependency"); }
 public String getName() { throw new AssertionError("Unused history dependency"); }
}
''',
'com/google/gson/Gson.java': '''package com.google.gson;
public class Gson {
 public Object fromJson(String json,java.lang.reflect.Type type) { throw new AssertionError("Unused history dependency"); }
 public String toJson(Object object) { throw new AssertionError("Unused history dependency"); }
}
''',
'com/google/gson/GsonBuilder.java': '''package com.google.gson;
public class GsonBuilder {
 public GsonBuilder addSerializationExclusionStrategy(ExclusionStrategy strategy) { throw new AssertionError("Unused history dependency"); }
 public Gson create() { throw new AssertionError("Unused history dependency"); }
}
''',
'com/google/gson/reflect/TypeToken.java': '''package com.google.gson.reflect;
public class TypeToken<T> {
 public TypeToken() { }
 public java.lang.reflect.Type getType() { throw new AssertionError("Unused history dependency"); }
}
''',
'com/orhanobut/hawk/Hawk.java': '''package com.orhanobut.hawk;
public final class Hawk { public static Object get(String key,Object fallback) { throw new AssertionError("Unused history dependency"); } }
''',
'android/text/TextUtils.java': '''package android.text;
public final class TextUtils {
 public static boolean isEmpty(CharSequence s) { throw new AssertionError("Unused history dependency"); }
 public static boolean equals(CharSequence a,CharSequence b) { throw new AssertionError("Unused history dependency"); }
}
''',
}
