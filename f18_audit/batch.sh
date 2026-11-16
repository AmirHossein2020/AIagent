set -o pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
for d in restaurant inventory appointment expense library; do
  echo "=== START $d $(date +%H:%M:%S) ==="
  ( cd "$ROOT/f18_audit/outputs/$d" && "$ROOT/venv/Scripts/python.exe" "$ROOT/f17_audit/run_domain.py" "$d" ) \
    > "$ROOT/f18_audit/logs/det_$d.log" 2>&1
  echo "=== END $d status=$? $(date +%H:%M:%S) ==="
done
