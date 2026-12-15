package com.google.gson;

public class Gson {
    public final ExclusionStrategy strategy;

    public Gson(ExclusionStrategy strategy) {
        this.strategy = strategy;
    }
}
