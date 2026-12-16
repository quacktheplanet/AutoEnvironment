#!/bin/bash
# Re-render the whole demo film: generator stills, the any-mesh segment, then the cut. Resumable.
cd "$(dirname "$0")"
PY=${PY:-python}
PY=$PY bash film_run.sh
$PY film_anymesh.py dist/auto_environment-1.0.1.zip film_src \
  "cube::clay,cube:Tower Karst,plane::clay,plane:Navajo Sandstone,modelled::clay,modelled:Chalk Cliffs" \
  2>&1 | grep --line-buffered "RENDERED\|Error\|Traceback\|ANYDONE" >> film_run.log
python3 film_make.py >> film_run.log 2>&1
echo ALLFILMDONE >> film_run.log
