// Compile-only shape declaration; never include in a runtime artifact.
//
// The `SourceViewModel$27` / `SourceViewModel$28` stubs capture the enclosing
// owner in their constructor. Their parameter type decides the emitted
// `<init>` descriptor, so it has to be the real owner type: declaring `Object`
// there would make the source-derived bodies call a constructor the shipped
// class does not have. This empty shape is compiled into its own directory and
// used only as the stubs' classpath, so the owner's own compiled class is the
// one that ships.
package com.github.tvbox.osc.viewmodel;

// Package-private: the file name stays distinct from the owner source.
class SourceViewModel { }
