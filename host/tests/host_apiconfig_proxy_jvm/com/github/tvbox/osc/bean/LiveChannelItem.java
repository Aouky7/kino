// B5d harness double: the channel bean mergeLiveChannel/mergeLiveChannelUrls edit.
package com.github.tvbox.osc.bean;

import java.util.ArrayList;

public class LiveChannelItem {
    public String channelName;
    public ArrayList channelUrls;
    public ArrayList channelSourceNames;

    public String getChannelName() { return channelName; }
    public void setChannelName(String value) { channelName = value; }
    public ArrayList getChannelUrls() { return channelUrls; }
    public void setChannelUrls(ArrayList value) { channelUrls = value; }
    public ArrayList getChannelSourceNames() { return channelSourceNames; }
    public void setChannelSourceNames(ArrayList value) { channelSourceNames = value; }
}
