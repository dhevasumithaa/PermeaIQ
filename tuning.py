"""Reusable group-aware tuning. Feature preprocessing is cached per fold, not globally."""
from pampa import *
import optuna
optuna.logging.set_verbosity(optuna.logging.WARNING)

def prepare_folds(df,n,seed=SEED,selection=True,reps=('descriptors','fingerprints','hybrid')):
    X=X_of(df); y=df.Target.to_numpy(); folds=[]
    for k,(a,b) in enumerate(split_folds(y,df.Scaffold,n,seed)):
        print(f'Preparing fold {k+1}/{n}',flush=True)
        by_rep={}
        # Reuse descriptor selection for hybrid; binary bits are filtered separately.
        d=FeaturePrep('descriptors',selection,seed).fit(X.iloc[a],y[a]) if any(r!='fingerprints' for r in reps) else None
        f=FeaturePrep('fingerprints',selection,seed).fit(X.iloc[a],y[a]) if any(r!='descriptors' for r in reps) else None
        for rep in reps:
            if rep=='descriptors': prep=d
            elif rep=='fingerprints': prep=f
            else:
                import copy
                prep=copy.deepcopy(d); prep.representation='hybrid'; prep.fp_cols_=f.fp_cols_; prep.feature_names_=prep.selected_desc_+prep.fp_cols_
            by_rep[rep]=(prep.transform(X.iloc[a]),prep.transform(X.iloc[b]),prep.feature_names_)
        folds.append((by_rep,y[a],y[b]))
    return folds

def cv_score(folds,name,rep,balance,params):
    scores=[]
    for k,(data,ya,yb) in enumerate(folds):
        xa,xb,features=data[rep]; m=fit_model(name,params,balance,xa,ya); p=prob(m,xb)
        scores.append({'Fold':k+1,'Features':len(features),**metrics(yb,p)})
    return scores

def suggest(trial,name):
    rep=trial.suggest_categorical('representation',['descriptors','fingerprints','hybrid'])
    # Optuna requires a fixed categorical distribution; invalid SMOTE combinations map to weights.
    requested=trial.suggest_categorical('balance',['none','weight','smote'])
    balance='weight' if requested=='smote' and rep!='descriptors' else requested
    if name=='RF':
        p={'max_depth':trial.suggest_int('max_depth',4,20),'min_samples_leaf':trial.suggest_int('min_samples_leaf',1,8),'max_features':trial.suggest_categorical('max_features',['sqrt',.5])}
    elif name=='XGB':
        p={'max_depth':trial.suggest_int('max_depth',3,8),'learning_rate':trial.suggest_float('learning_rate',.015,.2,log=True),'subsample':trial.suggest_float('subsample',.65,1),'colsample_bytree':trial.suggest_float('colsample_bytree',.5,1)}
    elif name=='CAT':
        p={'depth':trial.suggest_int('depth',4,8),'learning_rate':trial.suggest_float('learning_rate',.015,.2,log=True),'l2_leaf_reg':trial.suggest_float('l2_leaf_reg',1,10)}
    else:
        p={'max_depth':trial.suggest_int('max_depth',3,10),'num_leaves':trial.suggest_int('num_leaves',8,48),'learning_rate':trial.suggest_float('learning_rate',.015,.2,log=True),'min_child_samples':trial.suggest_int('min_child_samples',10,40)}
        p['num_leaves']=min(p['num_leaves'],2**p['max_depth'])
    return {'representation':rep,'balance':balance,'params':p}

def tune(folds,name,tag):
    def objective(trial):
        cfg=suggest(trial,name); trial.set_user_attr('config',cfg)
        scores=cv_score(folds,name,cfg['representation'],cfg['balance'],cfg['params'])
        return float(np.mean([r['AUROC'] for r in scores]))
    study=optuna.create_study(direction='maximize',sampler=optuna.samplers.TPESampler(seed=SEED))
    # Fast mode tries one representation per trial. Research mode explores more configurations.
    for rep in ['descriptors','fingerprints','hybrid']:
        study.enqueue_trial({'representation':rep,'balance':'weight'})
    study.optimize(objective,n_trials=N_TRIALS,show_progress_bar=False)
    study.trials_dataframe().to_csv(RUN/f'optuna_{tag}_{name}.csv',index=False)
    return {**study.best_trial.user_attrs['config'],'inner_AUROC':study.best_value}

def fit_config(df,name,cfg):
    X=X_of(df); y=df.Target.to_numpy(); prep=FeaturePrep(cfg['representation']).fit(X,y)
    m=fit_model(name,cfg['params'],cfg['balance'],prep.transform(X),y)
    return {'prep':prep,'model':m,'config':cfg}
