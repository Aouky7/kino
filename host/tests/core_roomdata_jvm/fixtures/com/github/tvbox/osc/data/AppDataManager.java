package com.github.tvbox.osc.data;

public final class AppDataManager {
    public static AppDataBase database;

    private AppDataManager() { }

    public static AppDataBase get() {
        return database;
    }
}
