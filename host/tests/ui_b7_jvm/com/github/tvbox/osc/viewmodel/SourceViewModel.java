package com.github.tvbox.osc.viewmodel;

import androidx.lifecycle.MutableLiveData;

import core.ui.fixture.SchedulerBridge;

/** Desk-JVM port of the detail view model the XML search seams use as a request holder. */
public class SourceViewModel {
    public MutableLiveData detailFallbackSearchResult = new MutableLiveData<Object>();

    public SourceViewModel() {
        SchedulerBridge.event("sourceModel.new");
    }
}
