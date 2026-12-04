package com.github.tvbox.osc.player;

import java.util.ArrayList;
import java.util.List;

/** Compilation-only ABI from the authenticated core DEX; never package this class. */
public class TrackInfo {
    public List<TrackInfoBean> audio = new ArrayList<>();
    public List<TrackInfoBean> subtitle = new ArrayList<>();
    public List<TrackInfoBean> video = new ArrayList<>();

    public void addAudio(TrackInfoBean track) { audio.add(track); }
    public void addSubtitle(TrackInfoBean track) { subtitle.add(track); }
    public void addVideo(TrackInfoBean track) { video.add(track); }
    public List<TrackInfoBean> getAudio() { return audio; }
    public List<TrackInfoBean> getSubtitle() { return subtitle; }
    public List<TrackInfoBean> getVideo() { return video; }
}
