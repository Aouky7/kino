// B6b harness double: the group bean loadLives/loadLiveApi fill in.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveChannelGroup {
    public String groupName;
    public String groupPassword;
    public int groupIndex;
    public ArrayList channels = new ArrayList();

    public String getGroupName() { return groupName; }
    public void setGroupName(String value) { groupName = value; }
    public String getGroupPassword() { return groupPassword; }
    public void setGroupPassword(String value) { groupPassword = value; }
    public int getGroupIndex() { return groupIndex; }
    public void setGroupIndex(int value) { groupIndex = value; }
    public ArrayList getLiveChannels() { return channels; }
    public void setLiveChannels(ArrayList value) { channels = value; }
}
