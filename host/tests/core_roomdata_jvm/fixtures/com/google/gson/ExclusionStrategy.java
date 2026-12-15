package com.google.gson;

public interface ExclusionStrategy {
    boolean shouldSkipClass(Class<?> clazz);
    boolean shouldSkipField(FieldAttributes field);
}
