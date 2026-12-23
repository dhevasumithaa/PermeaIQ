"""Batch history endpoint tests. No live Supabase or model loading required."""
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from backend import main
from backend.auth import current_user


@pytest.fixture
def client(monkeypatch):
    def fake_infer(s, explain=False):
        if s == 'bad':
            raise ValueError('Invalid SMILES')
        return {'smiles': s, 'inchikey': 'test-'+s, 'version': 'test-version',
                'prediction': 'High', 'permeability': 12.0, 'image': 'not stored'}
    monkeypatch.setattr(main, 'infer', fake_infer)
    main.app.dependency_overrides[current_user] = lambda: {'id': 'test-user'}
    try:
        yield TestClient(main.app)
    finally:
        main.app.dependency_overrides.pop(current_user, None)


def test_batch_requires_auth():
    assert TestClient(main.app).post('/batch', json={'smiles':['CCO'],'save':True}).status_code == 401


def test_batch_default_does_not_save(client, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail('Database called without explicit opt-in')
    monkeypatch.setattr(main, 'db', unexpected)
    rows = client.post('/batch', json={'smiles':['CCO','bad']}).json()
    assert rows[0]['prediction'] == 'High' and 'saved' not in rows[0]
    assert 'error' in rows[1]
    assert client.post('/batch', json={'smiles':['CCO']*11,'save':True}).status_code == 422


def test_batch_saves_valid_rows_with_shared_group(client, monkeypatch):
    writes=[]
    def db(user, method, params=None, data=None):
        assert user['id']=='test-user' and method=='POST'
        writes.append(data)
        # Reverse response order to verify matching by UUID, not position.
        return [{'id':r['id']} for r in reversed(data)]
    monkeypatch.setattr(main,'db',db)
    r=client.post('/batch',json={'smiles':['CCO','bad','CC'],'save':True})
    assert r.status_code==200
    rows=r.json()
    assert len(writes)==1 and len(writes[0])==2
    assert rows[0]['saved'] and rows[2]['saved'] and 'error' in rows[1]
    assert rows[0]['batch_id']==rows[2]['batch_id']
    assert rows[0]['saved_id']!=rows[2]['saved_id']
    assert rows[2]['saved_id']==writes[0][1]['id']
    for record in writes[0]:
        assert record['user_id']=='test-user'
        assert record['result']['batch_size']==3
        assert 'image' not in record['result']
    assert [r['result']['row'] for r in writes[0]]==[1,3]


def test_batch_save_failure_keeps_predictions(client, monkeypatch):
    def db(*args, **kwargs):
        raise HTTPException(503,'Database unavailable')
    monkeypatch.setattr(main,'db',db)
    rows=client.post('/batch',json={'smiles':['CCO'],'save':True}).json()
    assert rows[0]['prediction']=='High'
    assert rows[0]['saved'] is False and 'save_warning' in rows[0]


def test_all_invalid_no_database_call(client, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail('Failed predictions must not be saved')
    monkeypatch.setattr(main,'db',unexpected)
    rows=client.post('/batch',json={'smiles':['bad'],'save':True}).json()
    assert 'error' in rows[0]
