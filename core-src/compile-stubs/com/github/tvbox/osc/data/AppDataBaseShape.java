// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.data;

import androidx.room.RoomDatabase;

/**
 * Shape only: gives the AppDataManager source a RoomDatabase subtype to build and cast to.
 * The frozen class in the core DEX is the real one; this file exists for javac only.
 */
// Package-private: the file name stays distinct from the frozen owner.
abstract class AppDataBase extends RoomDatabase {
}
