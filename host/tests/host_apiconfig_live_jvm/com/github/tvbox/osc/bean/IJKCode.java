// B5a harness double: IJKCode bean used by loadDefaultConfig.
package com.github.tvbox.osc.bean;

import java.util.LinkedHashMap;

public class IJKCode {
    public String name;
    public LinkedHashMap option;
    public boolean selected;

    public IJKCode() { }

    public String getName() { return name; }
    public LinkedHashMap getOption() { return option; }
    public void selected(boolean value) { selected = value; }
    public void setName(String value) { name = value; }
    public void setOption(LinkedHashMap value) { option = value; }
}
