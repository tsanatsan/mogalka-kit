# bash anyhold.sh ствол.json   замеры и хваты для любой модели: правая, правая одна, левая. $WORK/g/ИМЯ/p_*.json
D=$(cd $(dirname $0) && pwd); cd $D; $PY anygun.py $1 || exit 1; N=$($PY -c "import json,sys;print(json.load(open(sys.argv[1]))['name'])" $1)
$PY hold.py $N R && $PY hold.py $N RM; F="L R1 $($PY -c "import anygun,sys;print(*anygun.load(sys.argv[1]).META['fits'])" $N)"
echo $F | tr ' ' '\n' | xargs -P ${J:-2} -I{} $PY hold.py $N {}
$PY -c "import anygun,sys;sys.exit(anygun.load(sys.argv[1]).META['L']['kind']!='over')" $N && $PY hold.py $N LA; exit 0
