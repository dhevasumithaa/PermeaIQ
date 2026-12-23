"""Required quantitative endpoint: positive permeability in reported units of 10^-6 cm/s."""
from pampa import *
import re
import xgboost as xgb
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr

def parse_bound(value):
    s=str(value).strip()
    try:
        v=float(s)
        if np.isfinite(v) and v>0: return v,v
    except ValueError: pass
    m=re.fullmatch(r'>\s*(\d+(?:\.\d+)?)',s)
    if m and float(m.group(1))>0: return float(m.group(1)),np.inf
    return np.nan,np.nan

def bounded(d):
    bounds=np.array([parse_bound(v) for v in d.Permeability]); keep=np.isfinite(bounds[:,0])
    return d.loc[keep].reset_index(drop=True),bounds[keep]

def matrix(prep,d,bounds=None):
    dm=xgb.DMatrix(prep.transform(X_of(d)))
    if bounds is not None:
        dm.set_float_info('label_lower_bound',bounds[:,0]); dm.set_float_info('label_upper_bound',bounds[:,1])
    return dm

def log_metrics(y,p):
    y=np.log10(y); p=np.log10(np.maximum(p,1e-12))
    return {'n':len(y),'MAE_log10':float(mean_absolute_error(y,p)), 'RMSE_log10':float(mean_squared_error(y,p)**.5), 'Spearman':float(spearmanr(y,p).statistic)}

def train_regression(fit,hold):
    a,ab=bounded(fit); b,bb=bounded(hold)
    ae=np.isfinite(ab[:,1]); be=np.isfinite(bb[:,1]); bc=~be
    # Fixed model configurations; no holdout model selection. All preprocessing fits only fit molecules.
    prep=FeaturePrep('descriptors',selection=False).fit(X_of(a),a.Target)
    params={'objective':'survival:aft','eval_metric':'aft-nloglik','aft_loss_distribution':'normal','aft_loss_distribution_scale':1.,'max_depth':4,'eta':.05,'seed':SEED,'nthread':N_JOBS,'tree_method':'hist'}
    train=matrix(prep,a,ab); test=matrix(prep,b,bb)
    model=xgb.train(params,train,num_boost_round=200)
    pred=model.predict(test)
    if not np.isfinite(pred).all() or (pred<=0).any(): raise ValueError('Invalid AFT prediction')
    joblib.dump({'prep':prep,'model':model,'units':'10^-6 cm/s','method':'XGBoost AFT','censoring':'right-censored > values; repeated numeric lower-limit status unconfirmed'},RUN/'regression_aft.joblib')
    rprep=FeaturePrep('descriptors',selection=False).fit(X_of(a.loc[ae]),a.loc[ae].Target)
    rf=RandomForestRegressor(n_estimators=300,min_samples_leaf=3,n_jobs=N_JOBS,random_state=SEED).fit(rprep.transform(X_of(a.loc[ae])),np.log10(ab[ae,0]))
    rp=10**rf.predict(rprep.transform(X_of(b.loc[be])))
    joblib.dump({'prep':rprep,'model':rf},RUN/'regression_rf.joblib')
    summary={'fit_n':len(a),'fit_exact_n':int(ae.sum()),'holdout_n':len(b),'holdout_exact_n':int(be.sum()),'holdout_censored_n':int(bc.sum()),'AFT_exact':log_metrics(bb[be,0],pred[be]),'RF_exact':log_metrics(bb[be,0],rp),'AFT_censored_point_below_bound_fraction':float(np.mean(pred[bc]<bb[bc,0])) if bc.any() else None,'AFT_holdout_likelihood':model.eval(test),'external_regression':'Unavailable: external CSV has binary labels only'}
    write_json(summary,'regression_metrics.json')
    table=pd.DataFrame({'InChIKey':b.InChIKey,'Lower':bb[:,0],'Upper':bb[:,1],'AFT_predicted':pred,'RF_predicted':np.nan}); table.loc[be,'RF_predicted']=rp
    table.to_csv(RUN/'regression_predictions.csv',index=False)
    return summary,table

def predict_regression(bundle,d):
    return bundle['model'].predict(matrix(bundle['prep'],d))
