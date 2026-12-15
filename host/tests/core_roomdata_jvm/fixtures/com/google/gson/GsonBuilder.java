package com.google.gson;

import fixture.Trace;

public class GsonBuilder {
    private ExclusionStrategy strategy;

    public GsonBuilder() {
        Trace.add("gson.new");
    }

    public GsonBuilder addSerializationExclusionStrategy(ExclusionStrategy strategy) {
        this.strategy = strategy;
        Trace.add("gson.strategy:" + (strategy == null ? "null" : strategy.getClass().getName()));
        return this;
    }

    public Gson create() {
        Trace.add("gson.create");
        return new Gson(strategy);
    }
}
