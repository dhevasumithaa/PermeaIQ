import {createClient} from '@supabase/supabase-js';
const url=import.meta.env.VITE_SUPABASE_URL, key=import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;
export const supabase=url?.startsWith('https://') && !url.includes('YOUR-') && key && !key.includes('YOUR-') ? createClient(url,key) : null;
export const apiUrl=(import.meta.env.VITE_API_URL||'http://127.0.0.1:8000').replace(/\/$/,'');
export async function api(path,token,options={}) {
 const r=await fetch(apiUrl+path,{...options,headers:{'Content-Type':'application/json',...(token?{Authorization:`Bearer ${token}`}:{})}});
 const data=await r.json().catch(()=>null); if(!r.ok) throw Error(typeof data?.detail==='string'?data.detail:`Request failed (${r.status})`); return data;
}
export function downloadCSV(rows,name='predictions.csv') {
 if(!rows.length)return; const columns=['row','input','smiles','inchikey','prediction','p_high','permeability','units','inside_ad','tanimoto','leverage','review','model','version','error'];
 const esc=v=>{let s=String(v??'');if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const csv=[columns.join(','),...rows.map(r=>columns.map(c=>esc(r[c])).join(','))].join('\n'); const u=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));const a=document.createElement('a');a.href=u;a.download=name;a.click();URL.revokeObjectURL(u);
}
// Small RFC-style CSV parser: accepts quoted fields and escaped quotes, detects unclosed quotes.
export function readSMILES(text){let rows=[],row=[],field='',q=false; text=text.replace(/^\uFEFF/,'');for(let i=0;i<text.length;i++){let c=text[i];if(c==='"'){if(q&&text[i+1]==='"'){field+='"';i++}else q=!q}else if(!q&&c===','){row.push(field);field=''}else if(!q&&(c==='\r'||c==='\n')){if(c==='\r'&&text[i+1]==='\n')i++;row.push(field);rows.push(row);row=[];field=''}else field+=c}if(q)throw Error('Unclosed CSV quote');row.push(field);rows.push(row);const idx=rows.shift().findIndex(v=>v.trim().toLowerCase()==='smiles');if(idx<0)throw Error('CSV needs a SMILES header');return rows.map(r=>r[idx]?.trim()).filter(Boolean)}
