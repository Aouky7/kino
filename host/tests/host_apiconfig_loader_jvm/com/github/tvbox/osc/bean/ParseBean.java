// B5b harness double: ParseBean with the observable fields parseJson writes.
package com.github.tvbox.osc.bean;

public class ParseBean {
    public String name;
    public String url;
    public String click;
    public String ext;
    public int type;
    public boolean isDefault;

    public String getName() { return name; }
    public String getUrl() { return url; }
    public String getClick() { return click; }
    public String getExt() { return ext; }
    public int getType() { return type; }
    public void setName(String value) { name = value; }
    public void setUrl(String value) { url = value; }
    public void setClick(String value) { click = value; }
    public void setExt(String value) { ext = value; }
    public void setType(int value) { type = value; }
    public void setDefault(boolean value) { isDefault = value; }
}
