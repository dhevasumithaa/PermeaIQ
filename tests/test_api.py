from fastapi.testclient import TestClient
from backend.main import app
from backend.auth import current_user
from regression import parse_bound
import numpy as np

def test_bounds():
    assert parse_bound('>1000')==(1000,np.inf)
    assert parse_bound('3.2')==(3.2,3.2)
    assert np.isnan(parse_bound('N/F')[0])

def test_requires_auth():
    c=TestClient(app)
    assert c.get('/health').status_code==200
    assert c.post('/predict',json={'smiles':'CCO'}).status_code==401
    assert c.get('/history').status_code==401

def test_request_validation_and_save(monkeypatch):
    from backend import main
    app.dependency_overrides[current_user]=lambda:{'id':'test-user'}
    try:
        c=TestClient(app)
        assert c.post('/batch',json={'smiles':['CCO']*11}).status_code==422
        assert c.post('/predict',json={'smiles':''}).status_code==422
        fake={'smiles':'CCO','inchikey':'test','version':'test','prediction':'High','permeability':12.0,'image':'test'}
        monkeypatch.setattr(main,'infer',lambda s,e:dict(fake))
        assert c.post('/predict',json={'smiles':'CCO'}).json()['permeability']==12
        def db(user,method,params=None,data=None):
            assert user['id']=='test-user'; assert data['user_id']=='test-user'; assert 'image' not in data['result']; return [{'id':'row'}]
        monkeypatch.setattr(main,'db',db)
        assert c.post('/predict',json={'smiles':'CCO','save':True}).json()['saved']
    finally: app.dependency_overrides.clear()
