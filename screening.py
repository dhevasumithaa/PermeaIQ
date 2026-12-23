"""Prediction for unlabelled compounds, using exactly the saved training pipeline."""
from pampa import *

def predict_table(raw):
    if 'SMILES' not in raw: raise ValueError('CSV must have a SMILES column')
    raw=raw[['SMILES']].copy(); raw['InputSMILES']=raw.SMILES; raw['InputRow']=np.arange(len(raw))
    good,bad=curate_table(raw,'SMILES')
    if not len(good): return pd.DataFrame(),bad
    metadata=good[['InputRow','InputSMILES']].reset_index(drop=True)
    d=feature_table(good[['InChIKey','SMILES']].reset_index(drop=True))
    schema=read_json('feature_schema.json')['features']
    if list(X_of(d).columns)!=schema: raise ValueError('Feature schema changed. Use the training environment and settings.')
    name=read_json('registry.json')['selected']; b=joblib.load(RUN/f'model_{name}.joblib'); ad=joblib.load(RUN/f'ad_{name}.joblib')
    p=calibrated(b,X_of(d)); domain=apply_ad(ad,d); inc=conformal_pvalues(b['conformal_scores'],p)>ALPHA
    result=pd.concat([metadata,d[['InChIKey','SMILES']],domain],axis=1)
    from regression import predict_regression
    reg=joblib.load(RUN/'regression_aft.joblib')
    result['Permeability_estimate']=predict_regression(reg,d)
    result['Model']=name; result['P_high']=1-p; result['P_low_moderate']=p
    result['Prediction']=np.where(p>=b['threshold'],'Low/Moderate','High')
    result['PredictionSet']=[' / '.join([c for c,ok in zip(['High','Low/Moderate'],row) if ok]) or 'Empty' for row in inc]
    result['ReviewFlag']=~(domain.InsideAD.to_numpy()&(inc.sum(axis=1)==1)) | (inc[:,1]!=(p>=b['threshold']))
    return result.sort_values(['ReviewFlag','P_high'],ascending=[True,False]),bad
