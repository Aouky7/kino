// B6b harness double: the channel bean loadLives fills in and mergeLiveChannel compares.
package com.github.tvbox.osc.bean;

import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.Map;

public class LiveChannelItem {
    public String channelName;
    public String channelLogo;
    public String channelEpg;
    public String channelUa;
    public String channelClick;
    public String channelFormat;
    public String channelOrigin;
    public String channelReferer;
    public String channelTvgId;
    public String channelTvgName;
    public Integer channelParse;
    public JsonObject channelCatchup;
    public Map channelHeader;
    public ArrayList channelSourceNames;
    public ArrayList channelUrls;
    public int channelIndex;
    public int channelNum;

    public String getChannelName() { return channelName; }
    public void setChannelName(String value) { channelName = value; }
    public String getChannelLogo() { return channelLogo; }
    public void setChannelLogo(String value) { channelLogo = value; }
    public String getChannelEpg() { return channelEpg; }
    public void setChannelEpg(String value) { channelEpg = value; }
    public String getChannelUa() { return channelUa; }
    public void setChannelUa(String value) { channelUa = value; }
    public String getChannelClick() { return channelClick; }
    public void setChannelClick(String value) { channelClick = value; }
    public String getChannelFormat() { return channelFormat; }
    public void setChannelFormat(String value) { channelFormat = value; }
    public String getChannelOrigin() { return channelOrigin; }
    public void setChannelOrigin(String value) { channelOrigin = value; }
    public String getChannelReferer() { return channelReferer; }
    public void setChannelReferer(String value) { channelReferer = value; }
    public String getChannelTvgId() { return channelTvgId; }
    public void setChannelTvgId(String value) { channelTvgId = value; }
    public String getChannelTvgName() { return channelTvgName; }
    public void setChannelTvgName(String value) { channelTvgName = value; }
    public Integer getChannelParse() { return channelParse; }
    public void setChannelParse(Integer value) { channelParse = value; }
    public JsonObject getChannelCatchup() { return channelCatchup; }
    public void setChannelCatchup(JsonObject value) { channelCatchup = value; }
    public Map getChannelHeader() { return channelHeader; }
    public void setChannelHeader(Map value) { channelHeader = value; }
    public ArrayList getChannelSourceNames() { return channelSourceNames; }
    public void setChannelSourceNames(ArrayList value) { channelSourceNames = value; }
    public ArrayList getChannelUrls() { return channelUrls; }
    public void setChannelUrls(ArrayList value) { channelUrls = value; }
    public int getChannelIndex() { return channelIndex; }
    public void setChannelIndex(int value) { channelIndex = value; }
    public int getChannelNum() { return channelNum; }
    public void setChannelNum(int value) { channelNum = value; }
}
