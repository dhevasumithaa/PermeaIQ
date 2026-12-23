"""Stage 19: FastAPI server. From root: python -m uvicorn backend.main:app --port 8000"""
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).with_name('.env'))
import os,logging,json
from uuid import UUID, uuid4
from typing import Annotated
from fastapi import FastAPI,Depends,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field
from backend.auth import current_user,db
from backend.engine import infer,load_engine,artifact_dir
app=FastAPI(title='PAMPA Lab API',version='1.0')
origins=[s.strip().rstrip('/') for s in os.getenv('FRONTEND_ORIGINS','http://localhost:5173').split(',') if s.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=False,allow_methods=['GET','POST','DELETE'],allow_headers=['Authorization','Content-Type'])
class Request(BaseModel):
    smiles:str=Field(min_length=1,max_length=2000)
    explain:bool=False
    save:bool=False
class Batch(BaseModel):
    smiles:list[Annotated[str,Field(min_length=1,max_length=2000)]]=Field(min_length=1,max_length=10)
    save:bool=False

@app.get('/health')
def health():
    # Lightweight liveness; model readiness separate.
    return {'status':'ok','artifact_manifest_present':(artifact_dir()/'manifest.json').is_file()}
@app.get('/ready')
def ready():
    try: m,*_=load_engine(); return {'status':'ready','version':m['version'],'model':m['selected']}
    except Exception: logging.exception('Artifact loading failed'); raise HTTPException(503,'Model not ready; export verified research artifacts and matching packages')

def compute(s,explain=False):
    try: return infer(s,explain)
    except ValueError as e: raise HTTPException(422,str(e))
    except Exception: logging.exception('Inference failed'); raise HTTPException(503,'Prediction unavailable; check server artifacts and logs')

@app.post('/predict')
def predict(req:Request,user=Depends(current_user)):
    result=compute(req.smiles,req.explain)
    if req.save:
        payload={k:v for k,v in result.items() if k!='image'}
        try:
            rows=db(user,'POST',data={'user_id':user['id'],'smiles':result['smiles'],'inchikey':result['inchikey'],'model_version':result['version'],'result':payload})
            result['saved_id']=rows[0]['id']; result['saved']=True
        except HTTPException: result['saved']=False; result['save_warning']='Prediction completed but history could not be saved.'
    return result
@app.post('/batch')
def batch(req:Batch,user=Depends(current_user)):
    rows=[]
    batch_id=str(uuid4()) if req.save else None
    pending=[]
    for i,s in enumerate(req.smiles):
        try:
            r=compute(s)
            r.pop('image',None)
            row={'row':i+1,'input':s,**r}
            rows.append(row)
            if req.save:
                row.update(batch_id=batch_id,batch_size=len(req.smiles))
                record_id=str(uuid4())
                pending.append((row,{'id':record_id,'user_id':user['id'],
                    'smiles':r['smiles'],'inchikey':r['inchikey'],
                    'model_version':r['version'],'result':dict(row)}))
        except HTTPException as e:
            rows.append({'row':i+1,'input':s[:2000],'error':e.detail})
    if pending:
        # Insert only successful predictions, once, under the caller's JWT/RLS.
        # Explicit UUIDs let us match the returned records without relying on order.
        try:
            inserted=db(user,'POST',data=[record for _,record in pending])
            confirmed={record['id'] for record in inserted}
        except HTTPException:
            confirmed=set()
        for row,record in pending:
            row['saved']=record['id'] in confirmed
            if row['saved']:
                row['saved_id']=record['id']
            else:
                row['save_warning']='Prediction completed but history save could not be confirmed. Check History before retrying.'
    return rows
@app.get('/history')
def history(user=Depends(current_user)):
    return db(user,'GET',params={'select':'id,created_at,smiles,inchikey,model_version,result','user_id':'eq.'+user['id'],'order':'created_at.desc','limit':'100'})
@app.delete('/history/{record_id}')
def delete(record_id:UUID,user=Depends(current_user)):
    db(user,'DELETE',params={'id':'eq.'+str(record_id),'user_id':'eq.'+user['id']}); return {'status':'ok'}
@app.get('/metrics')
def metrics(user=Depends(current_user)):
    import csv
    try:
        m,*_=load_engine(); path=artifact_dir(); result={'version':m['version'],'selected':m['selected'],'regression':json.loads((path/'regression_metrics.json').read_text())}
        for n in ['holdout','external']:
            with (path/f'{n}_metrics.csv').open() as f: result[n]=[r for r in csv.DictReader(f) if r['Subset']=='all']
        return result
    except Exception: logging.exception('Metrics unavailable'); raise HTTPException(503,'Metrics unavailable')
