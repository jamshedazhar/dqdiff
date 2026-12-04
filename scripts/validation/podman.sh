#!/usr/bin/env bash
set -euo pipefail

containers=(
  dqdiff-it-postgres dqdiff-it-mysql dqdiff-it-mssql dqdiff-it-oracle
  dqdiff-it-postgres-tls dqdiff-it-mysql-tls dqdiff-it-mssql-tls
)

cleanup() {
  for name in "${containers[@]}"; do
    podman rm -f "$name" >/dev/null 2>&1 || true
  done
  podman volume prune -f >/dev/null 2>&1 || true
}

trap cleanup EXIT
cleanup
export DQDIFF_REAL_DB=1
uv run pytest tests/integration/test_real_databases.py tests/integration/test_real_tls.py -q -m real_db "$@"
