#!/bin/bash
# resumable: finished frames are skipped, so this can be restarted at any time
cd "$(dirname "$0")"
PY=${PY:-python}        # a Python that has the bpy wheel (pip install bpy)
for i in $(seq 1 40); do
  $PY film_render.py AutoEnvironment.blend film_src film_jobs.json 2>&1 | grep --line-buffered "RENDERED\|Error\|Traceback\|JOBSDONE\|PARTIAL" >> film_run.log
  grep -q JOBSDONE film_run.log && break
done
echo FILMDONE >> film_run.log
