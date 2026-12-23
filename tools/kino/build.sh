#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

PYTHON_EXE="${PYTHON_EXE:-python3}"
export ANDROID_HOME="${SDK_DIR:-${ANDROID_HOME:-}}"
export ANDROID_SDK_ROOT="${SDK_DIR:-${ANDROID_SDK_ROOT:-$ANDROID_HOME}}"
if [ -z "$ANDROID_HOME" ] && [ ! -f local.properties ]; then
  echo "Set ANDROID_HOME or SDK_DIR (or provide local.properties)." >&2
  exit 2
fi
"$PYTHON_EXE" -c 'import sys; assert sys.version_info[:2] == (3, 10), f"Python 3.10 required by Chaquopy, got {sys.version}"' || { echo "Set PYTHON_EXE to a Python 3.10 binary." >&2; exit 2; }
if [ ! -f local.properties ] && [ -n "${SDK_DIR:-}" ]; then
  printf 'sdk.dir=%s\n' "$SDK_DIR" > local.properties
fi

python3 -B tools/kino/source-contract-check.py
python3 -B tools/kino/open-player-contract-check.py
for t in tools/ci/test-*.py; do python3 -B "$t"; done

if [ ! -d build/pywheels ] || ! ls build/pywheels/jsonpath-*.whl >/dev/null 2>&1; then
  mkdir -p build/pywheels
  python3 -m pip wheel --no-deps -w build/pywheels jsonpath==0.82.2
fi

TASKS="${BUILD_TASKS:-:app-mobile:compileUniversalDebugKotlin :app-mobile:compileUniversalDebugJavaWithJavac}"
if [ "${RUN_UNIT_TESTS:-0}" = "1" ]; then
  TASKS="$TASKS :app-mobile:testUniversalDebugUnitTest"
fi

ARGS=(--no-daemon --max-workers=1 "-Dorg.gradle.jvmargs=-Xmx2048m" "-PpythonExe=$PYTHON_EXE")
if [ "${RUN_UPSTREAM_BASELINE_TEST:-0}" != "1" ]; then
  ARGS+=("-I" "$ROOT/tools/kino/baseline-test-filter.init.gradle")
fi
if [ -n "${AAPT2_OVERRIDE:-}" ]; then
  ARGS+=("-Pandroid.aapt2FromMavenOverride=$AAPT2_OVERRIDE")
fi
if [ -n "${GRADLE_BIN:-}" ]; then
  # shellcheck disable=SC2086
  exec "$GRADLE_BIN" "${ARGS[@]}" $TASKS
fi
exec bash ./gradlew "${ARGS[@]}" $TASKS
