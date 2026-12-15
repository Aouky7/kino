import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;

/**
 * Drives VodInfo (extractNumber/isReverse/reverse/setVideo) from one side's
 * converted actual-DEX JAR loaded through a parentless URLClassLoader.
 * Every target/dependency class must report that side's JAR as its CodeSource.
 */
public final class VodInfoHarness {
  private static final String[] TARGET_CLASSES = {
      "com.github.tvbox.osc.bean.VodInfo",
      "com.github.tvbox.osc.bean.VodInfo$VodSeries",
      "com.github.tvbox.osc.bean.VodInfo$VodSeriesFlag",
      "com.github.tvbox.osc.util.RegexUtils",
      "com.github.tvbox.osc.bean.Movie",
      "com.github.tvbox.osc.bean.Movie$Video",
      "com.github.tvbox.osc.bean.Movie$Video$UrlBean",
      "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo",
      "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean",
  };
  private static final String[] SCALAR_FIELDS = {
      "actor", "area", "des", "director", "dt", "id", "lang", "last", "name",
      "note", "pic", "playFlag", "playIndex", "playNote", "playPosition",
      "playerCfg", "reverseSort", "sourceKey", "state", "tid", "totalDuration",
      "type", "watchedEpisodeCount", "watchedEpisodeIndex", "watchedEpisodeName",
      "year",
  };
  private static Class<?> vodInfoType, vodSeriesType, vodSeriesFlagType;
  private static Class<?> movieVideoType, urlBeanType, urlInfoType, infoBeanType;

  private static String nullableString(JsonObject obj, String key) {
    if (!obj.containsKey(key) || obj.isNull(key)) return null;
    return obj.getString(key);
  }

  private static void setField(Object target, Field field, JsonValue value) throws Exception {
    Class<?> type = field.getType();
    if (value == null || value.getValueType() == JsonValue.ValueType.NULL) {
      if (type.isPrimitive()) throw new IllegalArgumentException("Null for primitive " + field);
      field.set(target, null);
      return;
    }
    if (type == String.class) field.set(target, ((JsonString) value).getString());
    else if (type == int.class) field.setInt(target, ((JsonNumber) value).intValue());
    else if (type == long.class) field.setLong(target, ((JsonNumber) value).longValue());
    else if (type == boolean.class) field.setBoolean(target, value.getValueType() == JsonValue.ValueType.TRUE);
    else throw new IllegalArgumentException("Unsupported field type " + field);
  }

  private static Object buildSeries(JsonObject item) throws Exception {
    String name = nullableString(item, "name");
    String url = nullableString(item, "url");
    return vodSeriesType.getConstructor(String.class, String.class).newInstance(name, url);
  }

  private static List<Object> buildSeriesList(JsonArray items) throws Exception {
    if (items == null) return null;
    List<Object> list = new ArrayList<Object>();
    for (JsonValue value : items) {
      if (value == null || value.getValueType() == JsonValue.ValueType.NULL) list.add(null);
      else list.add(buildSeries((JsonObject) value));
    }
    return list;
  }

  private static Object buildVodInfo(JsonObject initial) throws Exception {
    Object bean = vodInfoType.getConstructor().newInstance();
    if (initial == null) return bean;
    for (Map.Entry<String, JsonValue> entry : initial.entrySet()) {
      String name = entry.getKey();
      if ("seriesFlags".equals(name)) {
        JsonValue flags = entry.getValue();
        if (flags == null || flags.getValueType() == JsonValue.ValueType.NULL) {
          vodInfoType.getField("seriesFlags").set(bean, null);
        } else {
          ArrayList<Object> list = new ArrayList<Object>();
          for (JsonValue itemValue : (JsonArray) flags) {
            if (itemValue == null || itemValue.getValueType() == JsonValue.ValueType.NULL) {
              list.add(null);
              continue;
            }
            JsonObject item = (JsonObject) itemValue;
            Object flag = vodSeriesFlagType.getConstructor(String.class)
                .newInstance(nullableString(item, "name"));
            if (item.containsKey("selected") && !item.isNull("selected"))
              vodSeriesFlagType.getField("selected").setBoolean(flag, item.getBoolean("selected"));
            list.add(flag);
          }
          vodInfoType.getField("seriesFlags").set(bean, list);
        }
      } else if ("seriesMap".equals(name)) {
        JsonValue mapValue = entry.getValue();
        if (mapValue == null || mapValue.getValueType() == JsonValue.ValueType.NULL) {
          vodInfoType.getField("seriesMap").set(bean, null);
        } else {
          LinkedHashMap<Object, Object> map = new LinkedHashMap<Object, Object>();
          Map<String, Object> groups = new HashMap<String, Object>();
          for (JsonValue entryValue : (JsonArray) mapValue) {
            JsonObject row = (JsonObject) entryValue;
            String key = nullableString(row, "key");
            String group = nullableString(row, "group");
            JsonArray items = row.containsKey("items") && !row.isNull("items")
                ? row.getJsonArray("items") : null;
            Object list;
            if (group != null) {
              if (!groups.containsKey(group)) {
                if (!row.containsKey("items")) throw new IllegalArgumentException("Group lacks items: " + group);
                groups.put(group, buildSeriesList(items));
              }
              list = groups.get(group);
            } else {
              list = buildSeriesList(items);
            }
            map.put(key, list);
          }
          vodInfoType.getField("seriesMap").set(bean, map);
        }
      } else {
        setField(bean, vodInfoType.getField(name), entry.getValue());
      }
    }
    return bean;
  }

  private static Object buildVideo(JsonObject spec) throws Exception {
    if (spec == null) return null;
    Object video = movieVideoType.getConstructor().newInstance();
    if (spec.containsKey("fields") && !spec.isNull("fields")) {
      JsonObject fields = spec.getJsonObject("fields");
      for (Map.Entry<String, JsonValue> entry : fields.entrySet())
        setField(video, movieVideoType.getField(entry.getKey()), entry.getValue());
    }
    if (spec.containsKey("urlBean") && !spec.isNull("urlBean")) {
      JsonObject beanSpec = spec.getJsonObject("urlBean");
      Object urlBean = urlBeanType.getConstructor().newInstance();
      if (beanSpec.containsKey("infoList")) {
        if (beanSpec.isNull("infoList")) {
          urlBeanType.getField("infoList").set(urlBean, null);
        } else {
          ArrayList<Object> infoList = new ArrayList<Object>();
          for (JsonValue infoValue : beanSpec.getJsonArray("infoList")) {
            if (infoValue == null || infoValue.getValueType() == JsonValue.ValueType.NULL) {
              infoList.add(null);
              continue;
            }
            JsonObject infoSpec = (JsonObject) infoValue;
            Object urlInfo = urlInfoType.getConstructor().newInstance();
            urlInfoType.getField("flag").set(urlInfo, nullableString(infoSpec, "flag"));
            if (infoSpec.containsKey("beanList")) {
              if (infoSpec.isNull("beanList")) {
                urlInfoType.getField("beanList").set(urlInfo, null);
              } else {
                ArrayList<Object> beanList = new ArrayList<Object>();
                for (JsonValue beanValue : infoSpec.getJsonArray("beanList")) {
                  if (beanValue == null || beanValue.getValueType() == JsonValue.ValueType.NULL) {
                    beanList.add(null);
                    continue;
                  }
                  JsonObject beanObj = (JsonObject) beanValue;
                  Object infoBean = infoBeanType.getConstructor(String.class, String.class)
                      .newInstance(nullableString(beanObj, "name"), nullableString(beanObj, "url"));
                  for (String extra : new String[] {"subtitle", "desc", "pic", "cover"})
                    if (beanObj.containsKey(extra))
                      setField(infoBean, infoBeanType.getField(extra), beanObj.get(extra));
                  beanList.add(infoBean);
                }
                urlInfoType.getField("beanList").set(urlInfo, beanList);
              }
            }
            infoList.add(urlInfo);
          }
          urlBeanType.getField("infoList").set(urlBean, infoList);
        }
      }
      movieVideoType.getField("urlBean").set(video, urlBean);
    }
    return video;
  }

  private static JsonArray sharedGroups(Object mapObj) throws Exception {
    JsonArrayBuilder result = Json.createArrayBuilder();
    if (!(mapObj instanceof Map)) return result.build();
    IdentityHashMap<Object, List<Object>> groups = new IdentityHashMap<Object, List<Object>>();
    List<List<Object>> ordered = new ArrayList<List<Object>>();
    for (Map.Entry<?, ?> entry : ((Map<?, ?>) mapObj).entrySet()) {
      Object value = entry.getValue();
      if (value == null) continue;
      List<Object> keys = groups.get(value);
      if (keys == null) {
        keys = new ArrayList<Object>();
        groups.put(value, keys);
        ordered.add(keys);
      }
      keys.add(entry.getKey());
    }
    for (List<Object> keys : ordered) {
      if (keys.size() < 2) continue;
      JsonArrayBuilder group = Json.createArrayBuilder();
      for (Object key : keys) {
        if (key == null) group.addNull();
        else group.add(String.valueOf(key));
      }
      result.add(group);
    }
    return result.build();
  }

  private static JsonObject stateView(Object bean) throws Exception {
    JsonObjectBuilder state = Json.createObjectBuilder();
    JsonObjectBuilder fields = Json.createObjectBuilder();
    for (String name : SCALAR_FIELDS) {
      Field field = vodInfoType.getField(name);
      Object value = field.get(bean);
      if (value == null) fields.addNull(name);
      else if (value instanceof String) fields.add(name, (String) value);
      else if (value instanceof Integer) fields.add(name, ((Integer) value).intValue());
      else if (value instanceof Long) fields.add(name, ((Long) value).longValue());
      else if (value instanceof Boolean) fields.add(name, ((Boolean) value).booleanValue());
      else throw new IllegalStateException("Unexpected field value " + name + ": " + value);
    }
    state.add("fields", fields);

    Object flagsObj = vodInfoType.getField("seriesFlags").get(bean);
    if (flagsObj == null) state.addNull("seriesFlags");
    else {
      JsonArrayBuilder flags = Json.createArrayBuilder();
      for (Object item : (List<?>) flagsObj) {
        if (item == null) {
          flags.addNull();
          continue;
        }
        Object name = vodSeriesFlagType.getField("name").get(item);
        boolean selected = vodSeriesFlagType.getField("selected").getBoolean(item);
        JsonObjectBuilder row = Json.createObjectBuilder();
        if (name == null) row.addNull("name"); else row.add("name", String.valueOf(name));
        row.add("selected", selected);
        flags.add(row);
      }
      state.add("seriesFlags", flags);
    }

    Object mapObj = vodInfoType.getField("seriesMap").get(bean);
    if (mapObj == null) state.addNull("seriesMap");
    else {
      JsonArrayBuilder map = Json.createArrayBuilder();
      for (Map.Entry<?, ?> entry : ((Map<?, ?>) mapObj).entrySet()) {
        JsonObjectBuilder row = Json.createObjectBuilder();
        if (entry.getKey() == null) row.addNull("key");
        else row.add("key", String.valueOf(entry.getKey()));
        Object value = entry.getValue();
        if (value == null) row.addNull("items");
        else {
          JsonArrayBuilder items = Json.createArrayBuilder();
          for (Object item : (List<?>) value) {
            if (item == null) {
              items.addNull();
              continue;
            }
            JsonObjectBuilder itemRow = Json.createObjectBuilder();
            Object name = vodSeriesType.getField("name").get(item);
            Object url = vodSeriesType.getField("url").get(item);
            boolean selected = vodSeriesType.getField("selected").getBoolean(item);
            if (name == null) itemRow.addNull("name"); else itemRow.add("name", String.valueOf(name));
            if (url == null) itemRow.addNull("url"); else itemRow.add("url", String.valueOf(url));
            itemRow.add("selected", selected);
            items.add(itemRow);
          }
          row.add("items", items);
        }
        map.add(row);
      }
      state.add("seriesMap", map);
    }
    state.add("sharedGroups", sharedGroups(mapObj));
    return state.build();
  }

  private static JsonObject observation(String name, Throwable error, Object result, Object bean) throws Exception {
    JsonObjectBuilder out = Json.createObjectBuilder();
    out.add("name", name);
    if (error == null) out.addNull("exception");
    else out.add("exception", error.getClass().getName());
    if (result == null) out.addNull("result");
    else if (result instanceof Integer) out.add("result", ((Integer) result).intValue());
    else if (result instanceof Boolean) out.add("result", ((Boolean) result).booleanValue());
    else out.add("result", String.valueOf(result));
    if (bean == null) out.addNull("state");
    else out.add("state", stateView(bean));
    return out.build();
  }

  private static Object buildReverseInput(JsonObject input) throws Exception {
    if (!input.containsKey("series") || input.isNull("series")) return null;
    ArrayList<Object> list = new ArrayList<Object>();
    for (JsonValue value : input.getJsonArray("series")) {
      if (value == null || value.getValueType() == JsonValue.ValueType.NULL) list.add(null);
      else {
        JsonObject item = (JsonObject) value;
        list.add(vodSeriesType.getConstructor(String.class, String.class)
            .newInstance(nullableString(item, "name"), null));
      }
    }
    return list;
  }

  private static JsonObject runCase(JsonObject testCase) throws Exception {
    String name = testCase.getString("name");
    String method = testCase.getString("method");
    JsonObject input = testCase.getJsonObject("input");
    JsonObject initial = testCase.containsKey("initial") && !testCase.isNull("initial")
        ? testCase.getJsonObject("initial") : null;
    Object bean = null;
    Object result = null;
    Throwable failure = null;
    try {
      if ("extractNumber".equals(method)) {
        bean = buildVodInfo(initial);
        String value = nullableString(input, "value");
        result = vodInfoType.getMethod("extractNumber", String.class).invoke(bean, value);
      } else if ("isReverse".equals(method)) {
        bean = buildVodInfo(initial);
        Object list = buildReverseInput(input);
        result = vodInfoType.getMethod("isReverse", List.class).invoke(bean, list);
      } else if ("reverse".equals(method)) {
        bean = buildVodInfo(initial);
        vodInfoType.getMethod("reverse").invoke(bean);
      } else if ("setVideo".equals(method)) {
        bean = buildVodInfo(initial);
        JsonObject videoSpec = input.containsKey("video") && !input.isNull("video")
            ? input.getJsonObject("video") : null;
        Object video = buildVideo(videoSpec);
        vodInfoType.getMethod("setVideo", movieVideoType).invoke(bean, video);
      } else {
        throw new IllegalArgumentException("Unknown method: " + method);
      }
    } catch (InvocationTargetException error) {
      failure = error.getCause();
    }
    boolean stateful = "reverse".equals(method) || "setVideo".equals(method);
    return observation(name, failure, result, stateful ? bean : null);
  }

  private static String origin(Class<?> type) throws Exception {
    if (type.getProtectionDomain() == null || type.getProtectionDomain().getCodeSource() == null)
      throw new AssertionError("Missing CodeSource for " + type.getName());
    URL location = type.getProtectionDomain().getCodeSource().getLocation();
    if (location == null) throw new AssertionError("Missing CodeSource location for " + type.getName());
    return Paths.get(location.toURI()).toRealPath().toString();
  }

  private static JsonObject verifyOrigins(ClassLoader loader, Path expectedJar) throws Exception {
    if (loader.getParent() != ClassLoader.getSystemClassLoader().getParent())
      throw new AssertionError("Target loader is not parentless");
    JsonObjectBuilder origins = Json.createObjectBuilder();
    for (String name : TARGET_CLASSES) {
      Class<?> type = Class.forName(name, false, loader);
      if (type.getClassLoader() != loader)
        throw new AssertionError("Wrong class loader for " + name);
      String actual = origin(type);
      if (!expectedJar.equals(Paths.get(actual)))
        throw new AssertionError("Wrong CodeSource for " + name + ": " + actual + " expected " + expectedJar);
      origins.add(name, actual);
    }
    return Json.createObjectBuilder()
        .add("targetOriginsVerified", true)
        .add("isolatedPlatformParent", true)
        .add("expectedJar", expectedJar.toString())
        .add("origins", origins)
        .build();
  }

  public static void main(String[] args) throws Exception {
    if (args.length != 4) throw new IllegalArgumentException(
        "Usage: VodInfoHarness <targetJar> <fixtures.json> <observations.json> <origins.json>");
    Path targetJar = Paths.get(args[0]).toRealPath();
    Path fixtures = Paths.get(args[1]);
    Path output = Paths.get(args[2]);
    Path originsPath = Paths.get(args[3]);
    URL[] urls = {targetJar.toUri().toURL()};
    try (URLClassLoader loader = new URLClassLoader(urls, ClassLoader.getSystemClassLoader().getParent())) {
      JsonObject originReport = verifyOrigins(loader, targetJar);
      vodInfoType = Class.forName("com.github.tvbox.osc.bean.VodInfo", true, loader);
      vodSeriesType = Class.forName("com.github.tvbox.osc.bean.VodInfo$VodSeries", true, loader);
      vodSeriesFlagType = Class.forName("com.github.tvbox.osc.bean.VodInfo$VodSeriesFlag", true, loader);
      movieVideoType = Class.forName("com.github.tvbox.osc.bean.Movie$Video", true, loader);
      urlBeanType = Class.forName("com.github.tvbox.osc.bean.Movie$Video$UrlBean", true, loader);
      urlInfoType = Class.forName("com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo", true, loader);
      infoBeanType = Class.forName("com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean", true, loader);
      JsonArray cases;
      try (InputStream stream = Files.newInputStream(fixtures)) {
        cases = Json.createReader(stream).readArray();
      }
      JsonArrayBuilder out = Json.createArrayBuilder();
      for (JsonValue value : cases) out.add(runCase((JsonObject) value));
      JsonArray observations = out.build();
      try (Writer writer = Files.newBufferedWriter(output, StandardCharsets.UTF_8)) {
        writer.write(observations.toString());
        writer.write("\n");
      }
      try (Writer writer = Files.newBufferedWriter(originsPath, StandardCharsets.UTF_8)) {
        writer.write(originReport.toString());
        writer.write("\n");
      }
    }
  }
}
