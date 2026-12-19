// B5b harness double: one live setting group, recording its rows.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveSettingGroup {
    public int index;
    public String name;
    public ArrayList items = new ArrayList();

    public void setGroupIndex(int value) { index = value; }
    public void setGroupName(String value) { name = value; }
    public void setLiveSettingItems(ArrayList value) { items = value; }
}
