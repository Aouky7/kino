// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.bean;

import java.util.List;

public class Movie {
    public int page;
    public int pagecount;
    public int pagesize;
    public int recordcount;
    public List<Movie$Video> videoList;
}
