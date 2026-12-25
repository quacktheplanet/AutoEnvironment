#!/bin/bash
# resumable: one JSON per preset; finished presets are skipped
cd "$(dirname "$0")"
PY=${PY:-python}        # a Python that has the bpy wheel (pip install bpy)
TAG=${1:-a}; shift
GEOS=${GEOS:-$($PY -c "import ae_geology as g; print('|'.join(g.names()))")}
IFS='|' read -ra LIST <<< "$GEOS"
for p in "${LIST[@]}"; do
  f="audit/${TAG}_${p// /_}.json"
  [ -f "$f" ] && continue
  $PY ae_audit.py -- ${BLEND:-AutoEnvironment.blend} "$p" "$f" "$@" 2>&1 | grep --line-buffered "AUDIT\|Error\|Traceback\|line " >> audit/${TAG}.log
done
echo AUDITDONE >> audit/${TAG}.log
