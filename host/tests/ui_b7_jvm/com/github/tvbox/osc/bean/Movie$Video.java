package com.github.tvbox.osc.bean;

/** Desk-JVM port of the shipped {@code Movie.Video} node the XML search seams map. */
public class Movie$Video {
    public String id;
    public String name;
    public String pic;
    public String note;
    public int year;
    public String type;
    public String area;
    public String tag;
    public String action;

    public Movie$Video(String id, String name, String pic, String note, int year, String type,
            String area, String tag, String action) {
        this.id = id;
        this.name = name;
        this.pic = pic;
        this.note = note;
        this.year = year;
        this.type = type;
        this.area = area;
        this.tag = tag;
        this.action = action;
    }
}
