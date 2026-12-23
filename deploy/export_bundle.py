"""Run from project root after research Stages 01–16. Export only inference artifacts."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pampa import *
import shutil, importlib.metadata as md, platform
if MODE!='research': raise SystemExit('Switch to research mode and finish training; do not deploy fast-mode results.')
if USE_PH: raise SystemExit('pH lookup cannot support arbitrary new molecules; disable and retrain or implement an independent provider.')
if not (RUN/'external_label_audit.json').exists() or not (RUN/'external_metrics.csv').exists(): raise SystemExit('Complete verified external validation first.')
name=read_json('registry.json')['selected']
files=['registry.json','feature_schema.json',f'model_{name}.joblib',f'ad_{name}.joblib','regression_aft.joblib','regression_metrics.json','holdout_metrics.csv','external_metrics.csv','external_label_audit.json','reproducibility.json']
for f in files:
    if not (RUN/f).is_file(): raise FileNotFoundError(f'Complete research notebook for {f}')
# Source file hashes prevent accidental schema/code mismatch. Never load untrusted joblib files.
repro=read_json('reproducibility.json')
if repro['helper_sha256']!=filehash(ROOT/'pampa.py') or repro['config_sha256']!=filehash(ROOT/'config.py') or repro['regression_sha256']!=filehash(ROOT/'regression.py'): raise SystemExit('Code/config changed after Stage 16. Verify provenance and rerun affected stages.')
for f in files:
    if f!='reproducibility.json' and repro['artifact_sha256'].get(f)!=filehash(RUN/f): raise SystemExit(f'Artifact changed since Stage 16: {f}')
for f in files:
    if (RUN/f).stat().st_size>95*1024**2: raise SystemExit(f'{f} is too large for ordinary Git; use private object storage or reduce model size, then validate.')
out=ROOT/'deploy'/'artifacts'; out.mkdir(exist_ok=True)
for f in files: shutil.copy2(RUN/f,out/f)
packages=['numpy','pandas','scipy','scikit-learn','rdkit','mordredcommunity','xgboost','catboost','lightgbm','joblib','shap','numba','llvmlite','networkx']
versions={p:md.version(p) for p in packages if p!='mordredcommunity' or USE_MORDRED}
manifest={'mode':MODE,'selected':name,'mordred':USE_MORDRED,'3d':USE_3D,'ph':USE_PH,'alpha':ALPHA,'python':platform.python_version(),'packages':versions,'files':{f:filehash(out/f) for f in files},'sources':{f:hashlib.sha256((ROOT/f).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in ['pampa.py','config.py','regression.py']}}
manifest['version']=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()[:16]
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
(ROOT/'deploy'/'requirements-inference.txt').write_text('\n'.join(f'{k}=={v}' for k,v in versions.items())+'\nfastapi==0.115.12\nuvicorn==0.34.2\nhttpx==0.28.1\npython-dotenv==1.1.0\n')
print('Exported',manifest['version'],out,'MB',sum(p.stat().st_size for p in out.iterdir())/1e6)
