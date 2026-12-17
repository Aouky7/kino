// B1a: home recommendation callback used by the type 0/1 sort callback.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsSortXml;
import java.util.List;

public class SourceViewModel$3$1 implements SourceViewModel$HomeRecCallback {
    public final SourceViewModel$3 this$1;
    public final AbsSortXml val$finalSortXml;

    public SourceViewModel$3$1(SourceViewModel$3 owner, AbsSortXml finalSortXml) {
        this.this$1 = owner;
        this.val$finalSortXml = finalSortXml;
    }

    public void done(List list) {
        this.val$finalSortXml.recommendFailed = list == null;
        this.val$finalSortXml.videoList = list;
        this.this$1.this$0.postSortResult(this.this$1.val$sourceKey, this.val$finalSortXml);
        SourceViewModel.cacheSort(this.this$1.val$sourceKey, this.val$finalSortXml);
    }
}
