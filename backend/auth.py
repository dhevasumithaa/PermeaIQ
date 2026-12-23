"""Verify tokens with Supabase; database requests run under the user's JWT and RLS."""
import os,httpx
from fastapi import HTTPException,Header

def settings():
    url=os.getenv('SUPABASE_URL','').rstrip('/'); key=os.getenv('SUPABASE_PUBLISHABLE_KEY','')
    if not url.startswith('https://') or not key or 'YOUR-' in url or 'YOUR-' in key: raise HTTPException(503,'Configure Supabase URL and publishable key on server')
    return url,key

def current_user(authorization:str|None=Header(default=None)):
    if not authorization or not authorization.startswith('Bearer '): raise HTTPException(401,'Sign in first')
    token=authorization[7:]; url,key=settings(); headers={'apikey':key,'Authorization':'Bearer '+token}
    try: r=httpx.get(url+'/auth/v1/user',headers=headers,timeout=10)
    except httpx.RequestError: raise HTTPException(503,'Authentication service unavailable')
    if r.status_code in (401,403): raise HTTPException(401,'Session expired; sign in again')
    if r.status_code!=200: raise HTTPException(503,'Authentication service unavailable')
    user=r.json()
    if not user.get('id'): raise HTTPException(401,'Invalid user')
    return {'id':user['id'],'headers':headers,'url':url}

def db(user,method,params=None,data=None):
    headers={**user['headers'],'Prefer':'return=representation'}
    try: r=httpx.request(method,user['url']+'/rest/v1/predictions',headers=headers,params=params,json=data,timeout=15)
    except httpx.RequestError: raise HTTPException(503,'Database unavailable')
    if r.status_code>=400: raise HTTPException(503,'Database request failed; check schema and RLS')
    return r.json() if r.content else []
