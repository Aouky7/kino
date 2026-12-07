"""Small executable external boundaries; never defines any Screen target or enum."""
PREFIX = 'com/github/tvbox/osc/mobile/'
SOURCES = {
 PREFIX + 'plugins/manager/PluginManagerState.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import java.util.*;
public final class PluginManagerState {
 public final List<?> installed; public final Map<?,?> failures; public final List<String> events;
 public PluginManagerState(List<?> installed,Map<?,?> failures,List<String> events) {this.installed=installed;this.failures=failures;this.events=events;}
 public Map<?,?> getFailures(){events.add("failures");return failures;}
 public List<?> getInstalled(){events.add("installed");return installed;}
}''',
 PREFIX + 'plugins/manager/PluginSpec.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
public final class PluginSpec {
 public final String id; public PluginSpec(String id){this.id=id;} public String getId(){return id;}
}''',
 PREFIX + 'plugins/PluginPackageInstaller.java': '''package com.github.tvbox.osc.mobile.plugins;
import java.util.*;
public final class PluginPackageInstaller {
 public static final class InstalledPlugin {
  public final String id;public final List<String> events;
  public InstalledPlugin(String id,List<String> events){this.id=id;this.events=events;}
  public String getId(){events.add("id:"+id);return id;}
 }
}'''
}
OWNERS = {p[:-5] for p in SOURCES} | {PREFIX + 'plugins/PluginPackageInstaller$InstalledPlugin'}
