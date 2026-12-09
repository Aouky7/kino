package core.history.fixture;

import com.github.tvbox.osc.cache.*;
import com.github.tvbox.osc.data.AppDataBase;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import javax.json.*;

/** Explicit adapter boundary: bytecode targets stay in actual.jar; SQL state is disposable. */
public final class HistoryBridge {
 public static AppDataBase db;
 public static boolean merge;
 public static final List<Object> events=new ArrayList<Object>(), sql=new ArrayList<Object>();
 private static Process process; private static BufferedReader input; private static Writer output;
 private static String failStage=""; private static int failAt,seen; private static boolean outer;
 private static final Map<String,String> queries=new LinkedHashMap<String,String>();
 public static final class InjectedFailure extends RuntimeException { public InjectedFailure(String s){super(s);} }
 public static final class SqlFailure extends RuntimeException { public SqlFailure(String s){super(s);} }
 public static Map<String,Object> map(Object... pairs){Map<String,Object> m=new LinkedHashMap<String,Object>();for(int i=0;i<pairs.length;i+=2)m.put((String)pairs[i],pairs[i+1]);return m;}
 static JsonValue json(Object v){if(v==null)return JsonValue.NULL;if(v instanceof JsonValue)return(JsonValue)v;if(v instanceof Boolean)return(Boolean)v?JsonValue.TRUE:JsonValue.FALSE;if(v instanceof Number)return Json.createObjectBuilder().add("v",((Number)v).longValue()).build().get("v");if(v instanceof Map){JsonObjectBuilder b=Json.createObjectBuilder();for(Map.Entry<?,?>e:((Map<?,?>)v).entrySet())b.add(String.valueOf(e.getKey()),json(e.getValue()));return b.build();}if(v instanceof Iterable){JsonArrayBuilder b=Json.createArrayBuilder();for(Object x:(Iterable<?>)v)b.add(json(x));return b.build();}return Json.createObjectBuilder().add("v",String.valueOf(v)).build().get("v");}
 public static void start(String py,String script,String file,String contract,String fail,boolean useMerge)throws Exception{process=new ProcessBuilder(py,script,file).redirectError(ProcessBuilder.Redirect.INHERIT).start();input=new BufferedReader(new InputStreamReader(process.getInputStream(),StandardCharsets.UTF_8));output=new OutputStreamWriter(process.getOutputStream(),StandardCharsets.UTF_8);JsonObject q=Json.createReader(new StringReader(contract)).readObject();for(String k:q.keySet())queries.put(k,q.getString(k));db=new AppDataBase();outer=false;merge=useMerge;failStage=fail;failAt=1;seen=0;}
 public static void configure(String stage,int at){events.clear();sql.clear();failStage=stage;failAt=at;seen=0;}
 public static void event(String n){event(n,null);} public static void event(String n,Object fields){events.add(map("kind",n,"fields",fields));if(n.equals(failStage)&&++seen==failAt)throw new InjectedFailure(n+"#"+failAt);}
 static JsonValue send(Map<String,Object> request){try{output.write(json(request).toString()+"\n");output.flush();String line=input.readLine();if(line==null)throw new IOException("SQLite bridge ended");JsonObject r=Json.createReader(new StringReader(line)).readObject();if(!r.getBoolean("ok"))throw new SqlFailure(r.getString("exception")+": "+r.getString("message"));return r.get("result");}catch(IOException e){throw new UncheckedIOException(e);}}
 public static void request(String op){send(map("op",op));outer=op.equals("begin");}
 public static JsonArray rows(String name,Object...binds){String q=queries.get(name);sql.add(map("sql",q,"binds",Arrays.asList(binds),"write",false));return(JsonArray)send(map("op","query","sql",q,"binds",Arrays.asList(binds)));}
 public static JsonObject write(String name,Object...binds){String q=queries.get(name);sql.add(map("sql",q,"binds",Arrays.asList(binds),"write",true));boolean own=!outer;if(own)send(map("op","begin"));try{JsonObject r=(JsonObject)send(map("op","write","sql",q,"binds",Arrays.asList(binds)));if(own)send(map("op","commit"));return r;}catch(RuntimeException e){if(own)send(map("op","rollback"));throw e;}}
 static String str(JsonObject o,String k){return o.isNull(k)?null:o.getString(k);} static VodRecord record(JsonObject r){VodRecord v=new VodRecord();v.setId(r.getInt("id"));v.vodId=str(r,"vodId");v.updateTime=r.getJsonNumber("updateTime").longValue();v.sourceKey=str(r,"sourceKey");v.dataJson=str(r,"dataJson");v.apiUrl=str(r,"apiUrl");return v;}
 public static Map<String,Object> entity(VodRecord r){return map("id",r.getId(),"vodId",r.vodId,"updateTime",r.updateTime,"sourceKey",r.sourceKey,"dataJson",r.dataJson,"apiUrl",r.apiUrl);}
 public static String snapshot(){return send(map("op","snapshot")).toString();} public static String eventsJson(){return json(events).toString();} public static String sqlJson(){return json(sql).toString();}
 public static void close()throws Exception{try{send(map("op","close"));}finally{output.close();input.close();if(!process.waitFor(5,java.util.concurrent.TimeUnit.SECONDS)){process.destroyForcibly();throw new IOException("SQLite bridge close timeout");}if(process.exitValue()!=0)throw new IOException("SQLite bridge exit "+process.exitValue());}}
 public static final class TestDao implements VodRecordDao {
  public int delete(VodRecord r){event("dao.delete.entity",entity(r));return write("deleteId",r.getId()).getInt("changed");}
  public void delete(String a,String s,String id){event("dao.delete.key",map("apiUrl",a,"sourceKey",s,"vodId",id));write("deleteKey",a,s,id);}
  public void deleteAll(String a){event("dao.delete.all",map("apiUrl",a));write("deleteAll",a);}
  public List<VodRecord> getAll(String a,int limit){event("dao.getAll",map("apiUrl",a,"limit",limit));List<VodRecord> out=new ArrayList<VodRecord>();for(JsonValue x:rows("all",a,limit))out.add(record((JsonObject)x));return out;}
  public VodRecord getVodRecord(String a,String s,String id){event("dao.get",map("apiUrl",a,"sourceKey",s,"vodId",id));JsonArray x=rows("get",a,s,id);return x.isEmpty()?null:record(x.getJsonObject(0));}
  public long insert(VodRecord r){event("dao.insert",entity(r));return write("insert",r.getId(),r.vodId,r.updateTime,r.sourceKey,r.dataJson,r.apiUrl).getJsonNumber("lastId").longValue();}
  public androidx.lifecycle.LiveData observeHistory(String a){throw new AssertionError("LiveData is outside this JVM replay");}
 }
}
