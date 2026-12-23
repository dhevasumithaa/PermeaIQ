"""Frozen inference; no model training on the server. Load only your own trusted artifacts."""
import os,json,hashlib,threading,importlib.metadata as md
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
LOCK=threading.Lock()

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def artifact_dir(): return Path(os.getenv('MODEL_DIR',str(ROOT/'deploy'/'artifacts'))).resolve()

@lru_cache(maxsize=1)
def load_engine():
    path=artifact_dir(); manifest=json.loads((path/'manifest.json').read_text())
    for f,h in manifest['files'].items():
        if sha(path/f)!=h: raise RuntimeError('Artifact integrity check failed')
    for f,h in manifest['sources'].items():
        if hashlib.sha256((ROOT/f).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=h: raise RuntimeError('Training source differs from export')
    for p,v in manifest['packages'].items():
        if md.version(p)!=v: raise RuntimeError('Package version differs from training: '+p)
    os.environ.update({'PAMPA_RUN_DIR':str(path),'PAMPA_MODE':manifest['mode'],'PAMPA_MORDRED':str(int(manifest['mordred'])),'PAMPA_3D':str(int(manifest['3d'])),'PAMPA_PH':str(int(manifest['ph']))})
    import pampa as p
    if p.RUN.resolve()!=path or p.USE_MORDRED!=manifest['mordred'] or p.USE_3D!=manifest['3d'] or p.USE_PH!=manifest['ph']: raise RuntimeError('Restart server after settings change')
    name=manifest['selected']; b=p.joblib.load(path/f'model_{name}.joblib'); ad=p.joblib.load(path/f'ad_{name}.joblib'); r=p.joblib.load(path/'regression_aft.joblib')
    return manifest,b,ad,r,p

def explain(model,z,np):
    # TreeExplainer base estimator only. RF reports class-0 probability contribution;
    # boosting binary raw output generally represents class 1 margin, negate for class 0.
    import shap
    vals=shap.TreeExplainer(model).shap_values(z)
    if isinstance(vals,list): arr=np.asarray(vals[0])[0]; scale='base class 0 output'
    else:
        arr=np.asarray(vals)
        if arr.ndim==3 and arr.shape[-1]==2: arr=arr[0,:,0]; scale='base class 0 output'
        elif arr.ndim==2 and arr.shape[1]==z.shape[1]: arr=-arr[0]; scale='negative class 1 base margin (class 0 direction)'
        else: raise ValueError('Unsupported SHAP shape')
    if not np.isfinite(arr).all(): raise ValueError('Nonfinite SHAP')
    ix=np.argsort(np.abs(arr))[-10:][::-1]
    return {'scale':scale,'features':[{'name':str(z.columns[i]),'value':float(arr[i])} for i in ix]}

def infer(smiles,with_shap=False):
    from rdkit import Chem
    from rdkit.Chem import Draw,Descriptors
    import io,base64
    if len(smiles)>2000: raise ValueError('SMILES too long')
    mol=Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumAtoms()==0: raise ValueError('Invalid SMILES')
    if mol.GetNumAtoms()>150: raise ValueError('Maximum 150 atoms per molecule for this service')
    with LOCK:
        m,b,ad,r,p=load_engine(); from regression import predict_regression
        pair=p.curate(smiles)
        if not pair: raise ValueError('Unable to standardize molecule')
        s,key=pair; d=p.feature_table(p.pd.DataFrame({'SMILES':[s],'InChIKey':[key]})); X=p.X_of(d)
        if list(X.columns)!=p.read_json('feature_schema.json')['features']: raise RuntimeError('Descriptor schema mismatch')
        probability=float(p.calibrated(b,X)[0]); domain=p.apply_ad(ad,d).iloc[0]; t=float(b['threshold']); inc=p.conformal_pvalues(b['conformal_scores'],[probability])[0]>m['alpha']; pred=int(probability>=t)
        quant=float(predict_regression(r,d)[0]); np=p.np
        if not np.isfinite(quant) or quant<=0: raise RuntimeError('Invalid regression result')
        mol=Chem.MolFromSmiles(s); img=Draw.MolToImage(mol,size=(400,260)); buf=io.BytesIO(); img.save(buf,format='PNG')
        out={'smiles':s,'inchikey':key,'model':m['selected'],'version':m['version'],'prediction':['High','Low/Moderate'][pred],'p_high':1-probability,'p_low_moderate':probability,'threshold_low_moderate':t,'permeability':quant,'units':'10^-6 cm/s','regression_method':'XGBoost AFT','tanimoto':float(domain.Tanimoto),'leverage':float(domain.Leverage),'tanimoto_cutoff':float(ad['tcut']),'leverage_cutoff':float(ad['hcut']),'inside_ad':bool(domain.InsideAD),'conformal_set':[c for c,yes in zip(['High','Low/Moderate'],inc) if yes],'alpha':m['alpha'],'review':bool(not domain.InsideAD or sum(inc)!=1 or bool(inc[1])!=bool(pred)), 'properties':{'Molecular weight':float(Descriptors.MolWt(mol)),'LogP':float(Descriptors.MolLogP(mol)),'TPSA':float(Descriptors.TPSA(mol)),'H-bond donors':int(Descriptors.NumHDonors(mol)),'H-bond acceptors':int(Descriptors.NumHAcceptors(mol))},'image':'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()}
        if with_shap:
            try: out['shap']=explain(b['model'],b['prep'].transform(X),np)
            except Exception: out['shap_error']='SHAP unavailable for this model/environment; see Stage 10 research notebook.'
        return out
