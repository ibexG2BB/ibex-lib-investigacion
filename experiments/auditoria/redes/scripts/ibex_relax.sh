# Uso: RELAX=xtaylor|both bash scripts/ibex_relax.sh instancias/X.bch  (IbexOpt corregido en build-fix)
f=$1; b=$(basename $f .bch); extra=""; case $b in *_ctr) extra="--loup ipoptxn";; esac
j=$(/home/user/wt-ml/build-fix/bin/ibexopt-ml $f -t 60 --solve --relax ${RELAX:-both} -a 1e-8 -r 1e-8 --random-seed 1 $extra 2>/dev/null | tail -1)
python3 -c "import json,sys;j=json.loads(sys.argv[2]);print(json.dumps(dict(instancia=sys.argv[1],solver='ibex',form='red',status=j['status'],obj=j['loup'],dual=j['uplo'],nodes=j['nodes'],time=j['time'])))" $b "$j" 2>/dev/null || echo "{\"instancia\":\"$b\",\"solver\":\"ibex\",\"form\":\"red\",\"status\":\"error\"}"
