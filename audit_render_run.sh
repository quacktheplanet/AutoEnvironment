#!/bin/bash
# resumable: finished images are skipped
cd "$(dirname "$0")"
PY=${PY:-python}        # a Python that has the bpy wheel (pip install bpy)
OUT=${1:-audit/img}; B=${BLEND:-AutoEnvironment.blend}
for p in "Granite Coast" "Columnar Basalt" "Chalk Cliffs" "Navajo Sandstone" "Tower Karst"; do
  k="${p// /_}"
  [ -f "$OUT/clay_CAM_SeaCave_$k.png" ] && continue
  $PY audit_render.py -- "$B" "$OUT" "$p" ${RES:-960x540} ${SPP:-16} 2>&1 | grep --line-buffered "RENDERED\|Error\|Traceback\|closures\|PRESETDONE" >> $OUT.log
done
echo RENDERSDONE >> $OUT.log
