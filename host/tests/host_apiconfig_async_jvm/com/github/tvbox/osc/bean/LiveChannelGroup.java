// B5c2 harness double: the live channel group the sealed loadLiveApi fills in.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveChannelGroup {
    public String groupName;
    public String groupPassword;
    public int groupIndex;
    public ArrayList channels = new ArrayList();

    public void setGroupName(String value) { groupName = value; }
    public void setGroupPassword(String value) { groupPassword = value; }
    public void setGroupIndex(int value) { groupIndex = value; }
    public void setLiveChannels(ArrayList value) { channels = value; }
}
