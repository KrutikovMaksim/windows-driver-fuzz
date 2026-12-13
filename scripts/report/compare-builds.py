import json,sys
from pathlib import Path
if len(sys.argv)!=3: raise SystemExit('Usage: compare-builds.py RUN_A RUN_B')
a,b=[json.loads((Path(x)/'manifest.json').read_text()) for x in sys.argv[1:]]
print(json.dumps({k:{'a':a.get(k),'b':b.get(k)} for k in ('profile','status','binary_sha256','coverage_scope','executions')},indent=2))
print('Coverage percentages are comparable only with identical source scope and instrumentation.')
