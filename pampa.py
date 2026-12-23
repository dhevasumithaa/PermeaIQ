"""Shared, readable functions. Notebooks call these to avoid inconsistent implementations."""
import json, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from rdkit import Chem, DataStructs
from rdkit.Chem import Descriptors, Fragments, rdFingerprintGenerator, AllChem, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (roc_auc_score, average_precision_score, matthews_corrcoef,
    balanced_accuracy_score, accuracy_score, f1_score, precision_score, recall_score,
    confusion_matrix, brier_score_loss, log_loss)
from sklearn.utils.class_weight import compute_sample_weight
from config import *

META = ['InChIKey','SMILES','Target','Scaffold','Permeability','Phenotype','Source','Y_original']
FPGEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=FP_BITS)

def write_json(obj, name):
    (RUN / name).write_text(json.dumps(obj, indent=2, default=str), encoding='utf-8')

def read_json(name):
    return json.loads((RUN / name).read_text(encoding='utf-8'))

def filehash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def curate(smiles):
    """Preserve stereochemistry. Keep neutralized parent for grouping and descriptors."""
    try:
        m = Chem.MolFromSmiles(str(smiles))
        if m is None or m.GetNumAtoms() == 0: return None
        m = rdMolStandardize.Cleanup(m)
        m = rdMolStandardize.LargestFragmentChooser().choose(m)
        m = rdMolStandardize.Uncharger().uncharge(m)
        Chem.SanitizeMol(m)
        key = Chem.MolToInchiKey(m)
        if not key: return None
        return Chem.MolToSmiles(m, isomericSmiles=True), key
    except Exception:
        return None

def curate_table(df, smiles_col):
    out = df.copy()
    pairs = [curate(s) for s in out[smiles_col]]
    out['SMILES'] = [p[0] if p else None for p in pairs]
    out['InChIKey'] = [p[1] if p else None for p in pairs]
    bad = out[out.InChIKey.isna()].copy()
    return out.dropna(subset=['InChIKey']).copy(), bad

def scaffold(s):
    m = Chem.MolFromSmiles(s)
    # Group all acyclic compounds conservatively instead of giving each an artificial unique group.
    return MurckoScaffold.MurckoScaffoldSmiles(mol=m, includeChirality=False) or 'ACYCLIC'

def fp(s): return FPGEN.GetFingerprint(Chem.MolFromSmiles(s))

def fingerprints(smiles):
    return np.array([FPGEN.GetFingerprintAsNumPy(Chem.MolFromSmiles(s)) for s in smiles], dtype=np.uint8)

def three_d(m):
    names = ['RadiusOfGyration','Asphericity','Eccentricity','PMI1','PMI2','PMI3','NPR1','NPR2']
    result = {f'3D_{n}': np.nan for n in names}
    try:
        m = Chem.AddHs(Chem.Mol(m)); params = AllChem.ETKDGv3(); params.randomSeed = SEED
        if AllChem.EmbedMolecule(m, params) != 0: return result
        if AllChem.MMFFHasAllMoleculeParams(m): AllChem.MMFFOptimizeMolecule(m)
        elif AllChem.UFFHasAllMoleculeParams(m): AllChem.UFFOptimizeMolecule(m)
        else: return result
        for n in names: result['3D_'+n] = float(getattr(rdMolDescriptors,'Calc'+n)(m))
    except Exception: pass
    return result

def descriptor_matrix(df):
    """No zero-filled fallback. Invalid descriptor values remain NaN for fold-wise imputation."""
    mols = [Chem.MolFromSmiles(s) for s in df.SMILES]
    if any(m is None for m in mols): raise ValueError('Invalid curated SMILES')
    rd = [(n,f) for n,f in Descriptors.descList if not n.startswith('fr_')]
    fr = [(n,getattr(Fragments,n)) for n in dir(Fragments) if n.startswith('fr_') and callable(getattr(Fragments,n))]
    def safe(f,m):
        try: return float(f(m))
        except Exception: return np.nan
    rows = [{**{n:safe(f,m) for n,f in rd},**{'Frag_'+n:safe(f,m) for n,f in fr}} for m in mols]
    X = pd.DataFrame(rows)
    if USE_MORDRED:
        from mordred import Calculator, descriptors
        calc = Calculator(descriptors, ignore_3D=True)
        md = calc.pandas(mols, nproc=1, quiet=True)
        md.columns = ['Mord_'+str(c) for c in md.columns]
        md = md.apply(pd.to_numeric, errors='coerce')
        X = pd.concat([X,md.reset_index(drop=True)],axis=1)
    if USE_3D: X = pd.concat([X,pd.DataFrame([three_d(m) for m in mols])],axis=1)
    if USE_PH:
        props = pd.read_csv(DATA/'ph74_properties.csv')
        if props.InChIKey.duplicated().any(): raise ValueError('Duplicate pH property keys')
        props = props.set_index('InChIKey').reindex(df.InChIKey)
        props = props.apply(pd.to_numeric, errors='raise').add_prefix('pH_').reset_index(drop=True)
        if props.isna().any().any(): raise ValueError('pH properties must cover all molecules; do not invent missing values')
        X = pd.concat([X,props],axis=1)
    if X.columns.duplicated().any(): raise ValueError('Duplicate descriptor names')
    # Some tree libraries forbid JSON punctuation in feature names. Keep deterministic readable names.
    import re
    used=set(); cols=[]
    for original in X.columns:
        name=re.sub(r'[\[\]{}":,<>]', '_', str(original)); candidate=name; i=1
        while candidate in used:
            candidate=f'{name}__{i}'; i+=1
        used.add(candidate); cols.append(candidate)
    X.columns=cols
    return X.replace([np.inf,-np.inf],np.nan)

def feature_table(df):
    D = descriptor_matrix(df)
    F = pd.DataFrame(fingerprints(df.SMILES),columns=[f'FP_{i:04d}' for i in range(FP_BITS)])
    return pd.concat([df.reset_index(drop=True),D,F],axis=1)

def split_folds(y,g,n,seed=SEED):
    y=np.asarray(y); g=np.asarray(g)
    folds=list(StratifiedGroupKFold(n_splits=n,shuffle=True,random_state=seed).split(np.zeros(len(y)),y,g))
    for a,b in folds:
        if len(set(y[a]))!=2 or len(set(y[b]))!=2: raise ValueError('One-class fold; adjust split design')
        assert not set(g[a]) & set(g[b])
    return folds

def X_of(df): return df.drop(columns=[c for c in META if c in df],errors='ignore').astype(float)

class FeaturePrep(BaseEstimator, TransformerMixin):
    """Training-only missingness, median, variance, Spearman redundancy, scaling and Boruta."""
    def __init__(self, representation='descriptors', selection=True, seed=SEED):
        self.representation=representation; self.selection=selection; self.seed=seed
    def fit(self,X,y):
        desc=[c for c in X if not c.startswith('FP_')]; bits=[c for c in X if c.startswith('FP_')]
        self.desc_cols_=[]; self.fp_cols_=[]; self.medians_=pd.Series(dtype=float); self.scaler_=None; self.selection_method_='not_applicable'
        if self.representation in ('descriptors','hybrid'):
            D=X[desc].replace([np.inf,-np.inf],np.nan)
            D=D.loc[:,D.isna().mean()<=.20]; self.medians_=D.median()
            D=D.fillna(self.medians_); v=D.var(ddof=0); D=D.loc[:,v>=.01]
            if D.shape[1]==0: raise ValueError('No usable descriptors')
            # Greedy redundancy removal, considering higher variance first.
            cols=D.var(ddof=0).sort_values(ascending=False).index.tolist()
            corr=D[cols].corr(method='spearman').abs().to_numpy(); keep=[]
            for i in range(len(cols)):
                if not keep or np.all(corr[i,keep]<=.90): keep.append(i)
            self.desc_cols_=[cols[i] for i in keep]
            Z=D[self.desc_cols_]; self.scaler_=StandardScaler().fit(Z)
            if self.selection:
                if MODE=='fast':
                    self.selection_method_='RF_top40_proxy'
                    # Explicit fast proxy, not Boruta. Research mode uses Boruta.
                    rf=RandomForestClassifier(n_estimators=80,max_depth=7,class_weight='balanced',n_jobs=N_JOBS,random_state=self.seed).fit(Z,y)
                    chosen=np.argsort(rf.feature_importances_)[-min(40,Z.shape[1]):]
                else:
                    from boruta import BorutaPy
                    rf=RandomForestClassifier(n_estimators=200,max_depth=7,class_weight='balanced',n_jobs=N_JOBS,random_state=self.seed)
                    bor=BorutaPy(rf,n_estimators='auto',max_iter=BORUTA_ITER,random_state=self.seed)
                    bor.fit(self.scaler_.transform(Z),np.asarray(y))
                    chosen=np.flatnonzero(bor.support_)
                    self.selection_method_='Boruta_confirmed'
                    if not len(chosen):
                        # Prespecified fallback, especially relevant for Y-randomization.
                        self.selection_method_='no_confirmed_keep_filtered'
                        print('WARNING: Boruta confirmed no features; keeping filtered descriptors (prespecified fallback).',flush=True)
                        chosen=np.arange(Z.shape[1])
                self.selected_desc_=[self.desc_cols_[i] for i in chosen]
            else: self.selected_desc_=self.desc_cols_.copy(); self.selection_method_='no_supervised_selection'
        else: self.selected_desc_=[]
        if self.representation in ('fingerprints','hybrid'):
            prevalence=X[bits].mean(); self.fp_cols_=prevalence[(prevalence>=.01)&(prevalence<=.99)].index.tolist()
        self.feature_names_=self.selected_desc_+self.fp_cols_
        if not self.feature_names_: raise ValueError('No features retained')
        return self
    def transform(self,X):
        missing=set(self.desc_cols_+self.fp_cols_)-set(X)
        if missing: raise ValueError(f'Missing trained features: {sorted(missing)[:10]}')
        parts=[]
        if self.desc_cols_:
            D=X[self.desc_cols_].replace([np.inf,-np.inf],np.nan).fillna(self.medians_)
            Z=pd.DataFrame(self.scaler_.transform(D),columns=self.desc_cols_,index=X.index)
            parts.append(Z[self.selected_desc_])
        if self.fp_cols_: parts.append(X[self.fp_cols_])
        Z=pd.concat(parts,axis=1)
        if not np.isfinite(Z.to_numpy()).all(): raise ValueError('Nonfinite transformed features')
        return Z

def model(name,params=None):
    p=dict(params or {})
    if name=='RF': return RandomForestClassifier(n_estimators=200,random_state=SEED,n_jobs=N_JOBS,**p)
    if name=='XGB':
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=200,random_state=SEED,n_jobs=N_JOBS,eval_metric='logloss',verbosity=0,**p)
    if name=='CAT':
        from catboost import CatBoostClassifier
        return CatBoostClassifier(iterations=200,random_seed=SEED,thread_count=N_JOBS,verbose=False,allow_writing_files=False,**p)
    if name=='LGB':
        from lightgbm import LGBMClassifier
        return LGBMClassifier(n_estimators=200,random_state=SEED,n_jobs=N_JOBS,verbosity=-1,**p)
    if name=='LR': return LogisticRegression(max_iter=2000,random_state=SEED,**p)
    if name=='Dummy': return DummyClassifier(strategy='prior')
    raise ValueError(name)

def fit_model(name, params, balance, X, y):
    m=model(name,params); y=np.asarray(y)
    if balance=='smote':
        from imblearn.over_sampling import SMOTE
        if any(c.startswith('FP_') for c in X): raise ValueError('SMOTE is not allowed on binary fingerprints')
        k=min(5,int(np.bincount(y).min())-1)
        if k<1: raise ValueError('Too few minority samples')
        X,y=SMOTE(random_state=SEED,k_neighbors=k).fit_resample(X,y)
        m.fit(X,y)
    elif balance=='weight': m.fit(X,y,sample_weight=compute_sample_weight('balanced',y))
    else: m.fit(X,y)
    return m

def prob(m,X): return m.predict_proba(X)[:,list(m.classes_).index(1)]

def metrics(y,p,t=.5):
    y=np.asarray(y,dtype=int); p=np.asarray(p,dtype=float); pred=(p>=t).astype(int)
    if not len(y): return {'n':0}
    tn,fp_,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel(); both=len(np.unique(y))==2
    return dict(n=len(y),Accuracy=accuracy_score(y,pred),MCC=matthews_corrcoef(y,pred) if both else np.nan,
        AUROC=roc_auc_score(y,p) if both else np.nan,AUPRC=average_precision_score(y,p) if both else np.nan,
        F1=f1_score(y,pred,zero_division=0),BalancedAccuracy=balanced_accuracy_score(y,pred) if both else np.nan,
        Sensitivity=tp/(tp+fn) if tp+fn else np.nan,Specificity=tn/(tn+fp_) if tn+fp_ else np.nan,
        Precision=precision_score(y,pred,zero_division=0),Brier=brier_score_loss(y,p),LogLoss=log_loss(y,p,labels=[0,1]),
        TN=int(tn),FP=int(fp_),FN=int(fn),TP=int(tp))

def logit(p):
    p=np.clip(np.asarray(p),1e-6,1-1e-6); return np.log(p/(1-p)).reshape(-1,1)

def calibrated(bundle,X):
    raw=prob(bundle['model'],bundle['prep'].transform(X))
    return bundle['calibrator'].predict_proba(logit(raw))[:,1]

def best_threshold(y,p):
    candidates=np.unique(np.r_[0,.5,1,p]); scores=np.array([matthews_corrcoef(y,p>=t) for t in candidates]); best=candidates[scores==scores.max()]; return float(best[np.argmin(abs(best-.5))])

def conformal_pvalues(scores,p):
    # Class-conditional conformal: nonconformity = 1 - probability of true class.
    p=np.asarray(p); out=np.empty((len(p),2))
    for c in (0,1):
        sc=np.asarray(scores[c]); new=p if c==0 else 1-p
        if not len(sc): raise ValueError('Missing conformal calibration class')
        out[:,c]=(1+(sc[None,:]>=new[:,None]).sum(axis=1))/(len(sc)+1)
    return out

def nn_similarity(query,ref,self_compare=False):
    vals=[]
    for i,q in enumerate(query):
        s=np.asarray(DataStructs.BulkTanimotoSimilarity(q,ref))
        if self_compare: s[i]=-1
        vals.append(s.max())
    return np.asarray(vals)

def fit_ad(train,bundle):
    prep=bundle['prep']; Z=prep.transform(X_of(train)); cols=prep.selected_desc_ or list(Z.columns)
    # If fingerprint-only model, use a separate descriptor-based domain.
    if not prep.selected_desc_:
        prep=FeaturePrep('descriptors',True).fit(X_of(train),train.Target); Z=prep.transform(X_of(train)); cols=prep.selected_desc_
    Z=Z[cols].to_numpy(); Z=np.c_[np.ones(len(Z)),Z]
    inv=np.linalg.pinv(Z.T@Z); refs=[fp(s) for s in train.SMILES]
    cutoff=float(np.quantile(nn_similarity(refs,refs,True),.10))
    return {'prep':prep,'cols':cols,'inv':inv,'hcut':3*Z.shape[1]/len(Z),'tcut':cutoff,'refs':refs}

def apply_ad(ad,df):
    Z=ad['prep'].transform(X_of(df))[ad['cols']].to_numpy(); Z=np.c_[np.ones(len(Z)),Z]
    h=np.einsum('ij,jk,ik->i',Z,ad['inv'],Z); t=nn_similarity([fp(s) for s in df.SMILES],ad['refs'])
    return pd.DataFrame({'Tanimoto':t,'Leverage':h,'InsideAD':(t>=ad['tcut'])&(h<=ad['hcut'])})

def load_split(name): return pd.read_pickle(RUN/f'{name}.pkl')

def evaluate(df,tag):
    registry=read_json('registry.json'); X=X_of(df); y=df.Target.to_numpy(); rows=[]; outputs=[]
    for name in registry['models']:
        b=joblib.load(RUN/f'model_{name}.joblib'); ad=joblib.load(RUN/f'ad_{name}.joblib')
        p=calibrated(b,X); t=b['threshold']; domain=apply_ad(ad,df); pv=conformal_pvalues(b['conformal_scores'],p); inc=pv>ALPHA
        pred=pd.DataFrame({'InChIKey':df.InChIKey.to_numpy(),'SMILES':df.SMILES.to_numpy(),'Target':y,'Model':name,'P_low_moderate':p,'P_high':1-p,'Prediction':(p>=t).astype(int),'Threshold':t,'Include_high':inc[:,0],'Include_low_moderate':inc[:,1]})
        pred=pd.concat([pred,domain],axis=1); outputs.append(pred)
        for subset,mask in [('all',np.ones(len(df),dtype=bool)),('inside_AD',domain.InsideAD.to_numpy()),('outside_AD',~domain.InsideAD.to_numpy())]:
            n=int(mask.sum()); true_covered=inc[np.arange(len(y)),y]; singleton=inc.sum(axis=1)==1
            rows.append({'Model':name,'Subset':subset,'Coverage':n/len(df),**metrics(y[mask],p[mask],t),
                'ConformalCoverage':float(true_covered[mask].mean()) if n else np.nan,
                'SetSize':float(inc[mask].sum(axis=1).mean()) if n else np.nan,
                'SingletonAccuracy':float(true_covered[mask&singleton].mean()) if (mask&singleton).any() else np.nan})
    preds=pd.concat(outputs,ignore_index=True); table=pd.DataFrame(rows)
    preds.to_csv(RUN/f'{tag}_predictions.csv',index=False); table.to_csv(RUN/f'{tag}_metrics.csv',index=False)
    return table,preds
