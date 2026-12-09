SOURCES = {
 'androidx/lifecycle/LiveData.java': '''package androidx.lifecycle; public class LiveData<T> { }''',
 'androidx/room/RoomDatabase.java': '''package androidx.room;
import core.history.fixture.HistoryBridge;
public abstract class RoomDatabase {
 public void runInTransaction(Runnable action) {
  HistoryBridge.event("tx.enter"); HistoryBridge.request("begin");
  try { action.run(); HistoryBridge.request("commit"); HistoryBridge.event("tx.commit"); }
  catch (RuntimeException e) { HistoryBridge.request("rollback"); HistoryBridge.event("tx.rollback"); throw e; }
  catch (Error e) { HistoryBridge.request("rollback"); HistoryBridge.event("tx.rollback"); throw e; }
  finally { HistoryBridge.event("tx.end"); }
 }
}''',
 'com/github/tvbox/osc/data/AppDataBase.java': '''package com.github.tvbox.osc.data;
import androidx.room.RoomDatabase; import com.github.tvbox.osc.cache.VodRecordDao;
public class AppDataBase extends RoomDatabase { public VodRecordDao getVodRecordDao(){core.history.fixture.HistoryBridge.event("getDAO");return new core.history.fixture.HistoryBridge.TestDao();} }''',
 'com/github/tvbox/osc/data/AppDataManager.java': '''package com.github.tvbox.osc.data;
import core.history.fixture.HistoryBridge;
public final class AppDataManager { public static AppDataBase get(){HistoryBridge.event("getDB");return HistoryBridge.db;} }''',
 'com/orhanobut/hawk/Hawk.java': '''package com.orhanobut.hawk;
import core.history.fixture.HistoryBridge;
public final class Hawk { public static Object get(String key,Object fallback){HistoryBridge.event("hawk.get",HistoryBridge.map("key",key,"fallback",fallback));return Boolean.valueOf(HistoryBridge.merge);} }''',
 'android/text/TextUtils.java': '''package android.text;
public final class TextUtils {
 public static boolean isEmpty(CharSequence s){return s==null||s.length()==0;}
 public static boolean equals(CharSequence a,CharSequence b){return a==b||(a!=null&&a.equals(b));}
}''',
}
