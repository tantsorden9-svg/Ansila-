#!/usr/bin/env bash
# Лаунчер хуків: шукає справжній Python (не заглушку Microsoft Store) і запускає hook.py.
# Використання: bash .claude/hooks/run.sh <session|prompt|pre|post|stop>
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for P in \
  "/c/Users/CELEN_A/Desktop/geo-content/.tools/python/cpython-3.12.16-windows-x86_64-none/python.exe" \
  python3 python; do
  if command -v "$P" >/dev/null 2>&1 && "$P" -c "import sys" >/dev/null 2>&1; then
    exec "$P" -I "$DIR/hook.py" "$@"
  fi
done
echo "Хуки Ансіли: не знайдено Python — перевірки не виконано" >&2
exit 0
