// B1a: home recommendation callback used by the getSort worker.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsSortXml;
import java.util.List;

public class SourceViewModel$2$2 implements SourceViewModel$HomeRecCallback {
    public final SourceViewModel$2 this$1;
    public final AbsSortXml val$sortXml;

    public SourceViewModel$2$2(SourceViewModel$2 owner, AbsSortXml sortXml) {
        this.this$1 = owner;
        this.val$sortXml = sortXml;
    }

    public void done(List list) {
        this.val$sortXml.recommendFailed = list == null;
        this.val$sortXml.videoList = list;
        this.this$1.this$0.postSortResult(this.this$1.val$sourceKey, this.val$sortXml);
        SourceViewModel.cacheSort(this.this$1.val$sourceKey, this.val$sortXml);
    }
}
