package core.collect.fixture;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import javax.json.*;
import com.github.tvbox.osc.cache.*;
import com.github.tvbox.osc.data.AppDataBase;

/** Fixed SQLite-backed DAO substitute. Collection business lives only in actual.jar. */
public final class CollectBridge {
 public static AppDataBase db;
 public static final List<Object> events = new ArrayList<Object>();
 public static final List<Object> sql = new ArrayList<Object>();
 private static final List<VodCollect> inserted = new ArrayList<VodCollect>();
 private static Process process;
 private static BufferedReader input;
 private static Writer output;
 private static String failStage = "";
 private static int failAt, seen;
 private static boolean outer;
 private static Map<String,String> queries;
 public static final class InjectedFailure extends RuntimeException { public InjectedFailure(String s) { super(s); } }
 public static final class SqlFailure extends RuntimeException { public SqlFailure(String s) { super(s); } }
 public static Map<String,Object> map(Object... pairs) {
  Map<String,Object> out = new LinkedHashMap<String,Object>();
  for (int i=0;i<pairs.length;i+=2) out.put((String)pairs[i],pairs[i+1]); return out;
 }
 public static JsonValue json(Object v) {
  if (v==null) return JsonValue.NULL;
  if (v instanceof JsonValue) return (JsonValue)v;
  if (v instanceof Boolean) return (Boolean)v?JsonValue.TRUE:JsonValue.FALSE;
  if (v instanceof Number) return Json.createObjectBuilder().add("v",((Number)v).longValue()).build().get("v");
  if (v instanceof Map) {
   JsonObjectBuilder b=Json.createObjectBuilder();
   for (Map.Entry<?,?> e:((Map<?,?>)v).entrySet()) b.add(String.valueOf(e.getKey()),json(e.getValue()));
   return b.build();
  }
  if (v instanceof Iterable) { JsonArrayBuilder b=Json.createArrayBuilder(); for(Object x:(Iterable<?>)v)b.add(json(x)); return b.build(); }
  return Json.createObjectBuilder().add("v",String.valueOf(v)).build().get("v");
 }
 public static void start(String python,String script,String file,String fault,String contract) throws Exception {
  process=new ProcessBuilder(python,script,file,fault).redirectError(ProcessBuilder.Redirect.INHERIT).start();
  input=new BufferedReader(new InputStreamReader(process.getInputStream(),StandardCharsets.UTF_8));
  output=new OutputStreamWriter(process.getOutputStream(),StandardCharsets.UTF_8);
  queries=new LinkedHashMap<String,String>();
  JsonObject q=Json.createReader(new StringReader(contract)).readObject();
  for(String k:q.keySet())queries.put(k,q.getString(k));
  db=new AppDataBase(); outer=false;
 }
 public static void configure(String stage,int at) { events.clear();sql.clear();inserted.clear(); failStage=stage;failAt=at;seen=0; }
 public static void event(String name) { event(name,null); }
 public static void event(String name,Object fields) {
  events.add(map("kind",name,"fields",fields));
  if(name.equals(failStage)&&++seen==failAt)throw new InjectedFailure(name+"#"+failAt);
 }
 private static JsonValue send(Map<String,Object> request) {
  try {
   output.write(json(request).toString()+"\n");output.flush();
   String line=input.readLine();if(line==null)throw new IOException("SQLite bridge ended");
   JsonObject response=Json.createReader(new StringReader(line)).readObject();
   if(!response.getBoolean("ok"))throw new SqlFailure(response.getString("exception")+": "+response.getString("message"));
   return response.get("result");
  }catch(IOException e){throw new UncheckedIOException(e);}
 }
 public static void request(String op) {
  send(map("op",op)); outer=op.equals("begin");
 }
 public static String snapshot() { return send(map("op","snapshot")).toString(); }
 public static String eventsJson() { return json(events).toString(); }
 public static String sqlJson() { return json(sql).toString(); }
 public static String retainedJson() {
  List<Object> fields=new ArrayList<Object>();for(VodCollect c:inserted)fields.add(entity(c));return json(fields).toString();
 }
 public static void close() throws Exception {
  try { send(map("op","close")); } finally {
   output.close();input.close();
   if(!process.waitFor(5,java.util.concurrent.TimeUnit.SECONDS)){process.destroyForcibly();throw new IOException("SQLite bridge close timeout");}
   if(process.exitValue()!=0)throw new IOException("SQLite bridge exit "+process.exitValue());
  }
 }
 private static JsonValue execute(String name,boolean write,Object... binds) {
  String query=queries.get(name);
  sql.add(map("sql",query,"binds",Arrays.asList(binds),"write",write));
  return send(map("op",write?"write":"query","sql",query,"binds",Arrays.asList(binds)));
 }
 public static Map<String,Object> entity(VodCollect c) {
  return map("id",c.getId(),"vodId",c.vodId,"updateTime",c.updateTime,"sourceKey",c.sourceKey,"name",c.name,"pic",c.pic);
 }
 private static String string(JsonObject o,String k) { return o.isNull(k)?null:o.getString(k); }
 private static JsonValue write(String name,Object... binds) {
  boolean own=!outer;
  if(own)send(map("op","begin"));
  try { JsonValue result=execute(name,true,binds);if(own)send(map("op","commit"));return result; }
  catch(RuntimeException e){if(own)send(map("op","rollback"));throw e;}
 }
 public static final class TestDao implements VodCollectDao {
  public VodCollect getVodCollect(String source,String id) {
   event("dao.get",map("sourceKey",source,"vodId",id));
   JsonArray a=(JsonArray)execute("get",false,source,id);
   if(a.isEmpty())return null;
   JsonObject r=a.getJsonObject(0);VodCollect c=new VodCollect();
   c.setId(r.getInt("id"));c.vodId=string(r,"vodId");c.updateTime=r.getJsonNumber("updateTime").longValue();
   c.sourceKey=string(r,"sourceKey");c.name=string(r,"name");c.pic=string(r,"pic");return c;
  }
  public long insert(VodCollect c) {
   inserted.add(c);
   event("dao.insert",entity(c));
   JsonObject result=(JsonObject)write("insert",c.getId(),c.vodId,c.updateTime,c.sourceKey,c.name,c.pic);
   event("dao.insert.return",map("returnedId",result.getJsonNumber("lastId").longValue(),"entityAfter",entity(c)));
   return result.getJsonNumber("lastId").longValue();
  }
  public int delete(VodCollect c) { event("dao.delete.entity",entity(c));return ((JsonObject)write("delete",c.getId())).getInt("changed"); }
  public void delete(int id) { event("dao.delete.id",map("id",id));write("delete",id); }
  public void deleteAll() { event("dao.clear");write("clear"); }
  public androidx.lifecycle.LiveData observeAll(){throw new AssertionError("LiveData is outside the SQL-contract probe");}
  public androidx.lifecycle.LiveData observeSaved(String source,String id){throw new AssertionError("LiveData is outside the SQL-contract probe");}
 }
}
