import React,{useEffect,useState} from 'react';import{createRoot}from'react-dom/client';import{api,supabase,downloadCSV,readSMILES}from'./api';import './style.css';
const pct=v=>Number.isFinite(v)?`${(v*100).toFixed(1)}%`:'—';const num=v=>Number.isFinite(Number(v))&&v!==null&&v!==''?Number(v).toPrecision(4):'—';
const tabs=['Predict','Batch screen','History','Model evidence','Methodology'];
function Molecule(){return <svg viewBox="0 0 300 190" className="hero-mol" aria-hidden="true"><g fill="none" stroke="currentColor" strokeWidth="1.4">{[[90,60],[150,94],[210,60]].map(([x,y],i)=><polygon key={i} points={`${x},${y-34} ${x+29},${y-17} ${x+29},${y+17} ${x},${y+34} ${x-29},${y+17} ${x-29},${y-17}`}/>)}<path d="M90 26V8M210 26V8M150 128v29m-29-46-34 20m92-20 34 20" strokeDasharray="4 5"/></g>{[[90,26],[210,26],[150,128],[61,77],[239,77],[90,94]].map(([x,y],i)=><circle key={i} cx={x} cy={y} r="4" fill="#62e2d3"/>)}<text x="150" y="181" textAnchor="middle" fill="#829eae" fontSize="10" letterSpacing="3">MOLECULAR SPACE</text></svg>}
function App(){const[session,S]=useState(null),[email,E]=useState(''),[password,P]=useState(''),[tab,T]=useState('Predict'),[msg,M]=useState(''),[busy,B]=useState(false),[smiles,SM]=useState('CC(=O)OC1=CC=CC=C1C(=O)O'),[save,SV]=useState(false),[shap,SH]=useState(true),[result,R]=useState(null),[batch,BA]=useState([]),[batchText,BT]=useState(''),[history,H]=useState([]),[metrics,ME]=useState(null),[ready,RE]=useState('Checking server…');
 useEffect(()=>{if(!supabase)return;supabase.auth.getSession().then(({data})=>S(data.session));const{data}=supabase.auth.onAuthStateChange((_e,s)=>{S(s);if(!s){R(null);H([]);BA([]);ME(null);BT('');setBatchSave(false)}});return()=>data.subscription.unsubscribe()},[]);
 useEffect(()=>{api('/health').then(d=>RE(d.artifact_manifest_present?'Artifact manifest found':'Models not exported')).catch(()=>RE('Backend offline'))},[]);
 const token=session?.access_token;async function run(fn){B(true);M('');try{await fn()}catch(e){M(e.message)}finally{B(false)}}
 // Authentication views share the same Supabase project, not the same form.
 const [batchSave, setBatchSave] = useState(false);
 const [authMode, setAuthMode] = useState('signin');
 const [confirmPassword, setConfirmPassword] = useState('');
 const [showPassword, setShowPassword] = useState(false);

 function switchAuth(mode) {
    setAuthMode(mode);
    P('');
    setConfirmPassword('');
    setShowPassword(false);
    M('');
 }

 function auth(signup) {
    run(async () => {
        if (!supabase) throw Error('Configure frontend/.env.local first');
        const address = email.trim();
        if (!address || !password) throw Error('Enter your email and password.');

        if (signup) {
            if (password.length < 8) throw Error('Use at least 8 characters for your password.');
            if (password !== confirmPassword) throw Error('Passwords do not match.');
            const { data, error } = await supabase.auth.signUp({
                email: address,
                password,
                options: { emailRedirectTo: window.location.origin }
            });
            if (error) throw error;
            setAuthMode('signin');
            if (!data.session) {
                M('If registration is successful, check your email to confirm your account, then sign in. Already registered? Sign in instead.');
            }
        } else {
            const { error } = await supabase.auth.signInWithPassword({ email: address, password });
            if (error) throw error;
        }
        P('');
        setConfirmPassword('');
        setShowPassword(false);
    });
 }
 function select(t){T(t);M('');if(t==='History')run(async()=>H(await api('/history',token)));if(t==='Model evidence')run(async()=>ME(await api('/metrics',token)))}
 return <div className="layout"><aside><div className="brand"><span className="mark" aria-hidden="true">P</span><div className="brand-copy"><div className="brand-wordmark" role="img" aria-label="PermeaIQ"><span className="brand-name">Permea</span><span className="brand-i">I</span><svg className="brand-q" viewBox="0 0 28 29" fill="none" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="3.4"/><path d="M18.5 18.5L25 25" stroke="currentColor" strokeWidth="4.1" strokeLinecap="round"/></svg></div><small className="brand-expansion">PERMEABILITY INFORMATICS<br/>AND QUANTIFICATION</small></div></div><p className="nav-label">WORKSPACE</p>{tabs.map(t=><button className={'nav '+(t===tab?'active':'')} key={t} disabled={busy||(!session&&t!=='Methodology')} onClick={()=>select(t)}>{t}</button>)}<div className="side-bottom"><span className="dot"/> {ready}<small>Research use only · pH 7.4</small>{session&&<><small className="email">{session.user.email}</small><button className="secondary" disabled={busy} onClick={()=>run(async()=>{const {error}=await supabase.auth.signOut();if(error)throw error;switchAuth('signin');})}>Sign out</button></>}</div></aside><main><header><div><div className="eyebrow">COMPUTATIONAL ADME / PASSIVE PERMEABILITY</div><h1>{tab==='Predict'?'Molecular prediction':tab}</h1><p>Classification + quantitative permeability + prediction reliability.</p></div><span className="chip">PAMPA · pH 7.4</span></header>{msg&&<div className="notice" role="status">{msg}</div>}{!session&&tab!=='Methodology'?<section className="hero panel"><div><div className="eyebrow">RESEARCH WORKSPACE</div><h2>Explore the chemistry of membrane passage.</h2><p>Sign in or create an account to run a validated model and optionally keep private prediction history.</p><div className="auth-tabs" role="group" aria-label="Authentication mode">
    <button type="button" className={authMode === 'signin' ? '' : 'secondary'} aria-pressed={authMode === 'signin'} disabled={busy} onClick={() => switchAuth('signin')}>Sign in</button>
    <button type="button" className={authMode === 'signup' ? '' : 'secondary'} aria-pressed={authMode === 'signup'} disabled={busy} onClick={() => switchAuth('signup')}>Create account</button>
</div>
<form key={authMode} className="auth-form" onSubmit={e => { e.preventDefault(); auth(authMode === 'signup'); }}>
    <h3 className="auth-heading">{authMode === 'signup' ? 'Create your account' : 'Welcome back'}</h3>
    <p className="auth-description">{authMode === 'signup' ? 'Register with your email and choose a password.' : 'Sign in with your registered email and password.'}</p>
    <label>Email address
        <input name="email" type="email" placeholder="Enter your email address" autoComplete="username" required value={email} onChange={e => E(e.target.value)} disabled={busy}/>
    </label>
    <label>{authMode === 'signup' ? 'Create password' : 'Password'}
        <input name="password" type={showPassword ? 'text' : 'password'} placeholder={authMode === 'signup' ? 'Choose a password' : 'Enter your password'} autoComplete={authMode === 'signup' ? 'new-password' : 'current-password'} minLength={authMode === 'signup' ? 8 : undefined} required value={password} onChange={e => P(e.target.value)} disabled={busy}/>
    </label>
    {authMode === 'signup' && <>
        <small className="auth-hint">Use at least 8 characters.</small>
        <label>Confirm password
            <input name="confirm-password" type={showPassword ? 'text' : 'password'} placeholder="Re-enter your password" autoComplete="new-password" minLength={8} required value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} disabled={busy}/>
        </label>
    </>}
    <label className="check"><input type="checkbox" checked={showPassword} onChange={e => setShowPassword(e.target.checked)}/> Show password</label>
    <button type="submit" className="auth-submit" disabled={busy || !supabase}>{busy ? 'Please wait…' : authMode === 'signup' ? 'Create account' : 'Sign in'}</button>
    <p className="auth-switch">{authMode === 'signup' ? 'Already have an account? ' : 'New to PermeaIQ? '}
        <button type="button" className="auth-link" disabled={busy} onClick={() => switchAuth(authMode === 'signup' ? 'signin' : 'signup')}>{authMode === 'signup' ? 'Sign in' : 'Create account'}</button>
    </p>
    <p className="auth-security">Secure authentication powered by Supabase</p>
</form>{!supabase&&<p className="warning">Configure Supabase before signing in.</p>}</div><Molecule/></section>:<>{tab==='Predict'&&<><section className="panel hero"><div><div className="eyebrow">01 / MOLECULAR INPUT</div><h2>From structure to permeability.</h2><label>SMILES<textarea value={smiles} onChange={e=>SM(e.target.value)} maxLength={2000} rows={3}/></label><div className="examples"><button className="secondary" onClick={()=>SM('CC(=O)OC1=CC=CC=C1C(=O)O')}>Aspirin</button><button className="secondary" onClick={()=>SM('Cn1c(=O)c2c(ncn2C)n(C)c1=O')}>Caffeine</button></div><label className="check"><input type="checkbox" checked={shap} onChange={e=>SH(e.target.checked)}/> Compute local SHAP</label><label className="check"><input type="checkbox" checked={save} onChange={e=>SV(e.target.checked)}/> Save to my private history</label><button disabled={busy||!smiles.trim()} onClick={()=>run(async()=>{R(null);R(await api('/predict',token,{method:'POST',body:JSON.stringify({smiles,explain:shap,save})}))})}>{busy?'Computing…':'Run molecular analysis →'}</button></div><Molecule/></section>{result&&<Result r={result}/>}</>}{tab==='Batch screen'&&<section className="panel">
    <h2>Screen up to 10 molecules per request</h2>
    <p>Paste one SMILES per line or load a CSV with a SMILES header. Saving to history is optional; only successful predictions are stored.</p>
    <input type="file" disabled={busy} accept=".csv,text/csv" onChange={e=>{const f=e.target.files[0];if(f)run(async()=>{if(f.size>100000)throw Error('CSV exceeds 100 KB');BT(readSMILES(await f.text()).join('\n'))})}}/>
    <textarea rows={7} disabled={busy} value={batchText} onChange={e=>BT(e.target.value)}/>
    <label className="check"><input type="checkbox" disabled={busy} checked={batchSave} onChange={e=>setBatchSave(e.target.checked)}/> Save batch to my private history</label>
    <div className="actions">
      <button disabled={busy} onClick={()=>run(async()=>{
        const smiles=batchText.split('\n').map(s=>s.trim()).filter(Boolean);
        if(smiles.length<1||smiles.length>10)throw Error('Enter 1–10 compounds');
        BA([]);
        const rows=await api('/batch',token,{method:'POST',body:JSON.stringify({smiles,save:batchSave})});
        BA(rows);
        if(batchSave){
          const saved=rows.filter(r=>r.saved===true).length;
          const failed=rows.filter(r=>r.error).length;
          const unconfirmed=rows.length-saved-failed;
          M(`Saved ${saved} of ${rows.length} compounds to history.${failed?` ${failed} prediction(s) failed.`:''}${unconfirmed?` ${unconfirmed} save(s) not confirmed. Check History before retrying.`:''}`);
        }
      })}>{busy?'Computing…':'Run batch'}</button>
      <button className="secondary" disabled={busy||!batch.length} onClick={()=>downloadCSV(batch)}>Export CSV</button>
    </div>
    <Rows rows={batch}/>
</section>}{tab==='History'&&<section className="panel">
    <h2>Private prediction history</h2>
    <p>Latest 100 saved molecule records, visible to your account only. Batch results are grouped by screening run.</p>
    {!history.length&&<p>No saved records.</p>}
    <HistoryGroups records={history} busy={busy} onDelete={id=>run(async()=>{await api('/history/'+id,token,{method:'DELETE'});H(await api('/history',token))})}/>
</section>}{tab==='Model evidence'&&<section className="panel"><h2>Frozen evaluation results</h2>{!metrics?<p>No results loaded.</p>:<><p>Model release: {metrics.version} · Selected classifier: {metrics.selected}</p>{['holdout','external'].map(k=><div key={k}><h3>{k==='holdout'?'Internal holdout':'External validation'}</h3><div className="tablewrap"><table><thead><tr>{['Model','n','AUROC','MCC','AUPRC','BalancedAccuracy'].map(c=><th key={c}>{c}</th>)}</tr></thead><tbody>{metrics[k].map((r,i)=><tr key={i}>{['Model','n','AUROC','MCC','AUPRC','BalancedAccuracy'].map(c=><td key={c}>{c==='Model'?r[c]:num(r[c])}</td>)}</tr>)}</tbody></table></div></div>)}<h3>Quantitative regression · exact holdout subset</h3><div className="cards">{['AFT_exact','RF_exact'].map(k=><div className="metric" key={k}><small>{k}</small><strong>{num(metrics.regression[k].MAE_log10)}</strong><p>MAE (log10) · n={metrics.regression[k].n}</p></div>)}</div><p>External quantitative labels are not supplied.</p></>}</section>}{tab==='Methodology'&&<section className="panel prose"><h2>Scientific methodology</h2>{[['01','Chemical curation','RDKit standardization, InChIKey overlap removal, scaffold grouping.'],['02','Classification','RDKit/Mordred descriptors and ECFP4; nested scaffold CV, Boruta, Optuna, calibrated ensemble classifiers.'],['03','Quantitative regression','XGBoost AFT uses bounds for right-censored values. RF is an exact-only comparator.'],['04','Reliability','Training-only Tanimoto and leverage domain; class-conditional conformal sets. Coverage is not guaranteed under chemical shift.'],['05','Interpretation','SHAP describes the base classifier, not calibrated probabilities. The AD and conformal flags are for classification, not a regression interval.']].map(([n,t,d])=><article key={n}><span>{n}</span><div><h3>{t}</h3><p>{d}</p></div></article>)}<p>Not a clinical tool. A PAMPA prediction is not evidence of efficacy, safety, or oral bioavailability. Do not submit confidential structures without permission.</p></section>}</>}</main></div>}
function HistoryGroups({records,busy,onDelete}){
    const groups=new Map();
    for(const record of records){
        const batchId=record.result?.batch_id;
        const key=batchId?'batch:'+batchId:'single:'+record.id;
        if(!groups.has(key))groups.set(key,{batchId,records:[]});
        groups.get(key).records.push(record);
    }
    return Array.from(groups.entries()).map(([key,group])=>{
        const items=group.batchId?[...group.records].sort((a,b)=>a.result.row-b.result.row):group.records;
        return <section key={key} style={{marginTop:20}}>
            <h3>{group.batchId?'Batch screening run · '+String(group.batchId).slice(0,8):'Single prediction'}</h3>
            {group.batchId&&<p>{items.length} saved molecule record(s) shown · {new Date(group.records[0].created_at).toLocaleString()}</p>}
            {items.map(x=><div className="history" key={x.id}>
                <div><strong>{group.batchId?`Compound ${x.result.row} · `:''}{x.result.prediction} · {num(x.result.permeability)} × 10⁻⁶ cm/s</strong>
                    <code>{x.smiles}</code><small>{new Date(x.created_at).toLocaleString()} · {x.model_version}</small></div>
                <button className="secondary" disabled={busy} onClick={()=>onDelete(x.id)}>Delete</button>
            </div>)}
        </section>;
    });
}
function Rows({rows}){
    return rows.length>0&&<div className="tablewrap"><table>
        <thead><tr><th>Input</th><th>Class</th><th>P(High)</th><th>Estimate</th><th>Review</th><th>History</th></tr></thead>
        <tbody>{rows.map((r,i)=><tr key={i}><td className="chem">{r.input}</td>
        {r.error?<><td colSpan={4}>{r.error}</td><td>Not saved</td></>:<>
            <td>{r.prediction}</td><td>{pct(r.p_high)}</td><td>{num(r.permeability)}</td><td>{r.review?'Yes':'No'}</td>
            <td className={r.saved?'good':r.save_warning?'warning':''}>{r.saved?'Saved':r.save_warning?'Save not confirmed':'Not requested'}</td>
        </>}</tr>)}</tbody>
    </table></div>;
}
function Result({r}){return <section className="results"><div className="eyebrow">02 / COMPUTED RESULTS · {r.version}</div><div className="cards"><div className="metric"><small>PERMEABILITY CLASS</small><strong>{r.prediction}</strong><p>{r.model} · calibrated P(High) {pct(r.p_high)}</p><div className="bar"><i style={{width:pct(r.p_high)}}/></div></div><div className="metric"><small>QUANTITATIVE ESTIMATE</small><strong>{num(r.permeability)}</strong><p>× 10⁻⁶ cm/s · XGBoost AFT</p></div><div className="metric"><small>CLASSIFICATION DOMAIN</small><strong className={r.inside_ad?'good':'warning'}>{r.inside_ad?'Inside':'Outside'}</strong><p>{r.review?'Review recommended':'No review flag'}</p></div></div><div className="split"><div className="panel"><h3>Molecular structure</h3><img className="mol" src={r.image} alt="Computed molecular structure"/><code>{r.smiles}</code><div className="properties">{Object.entries(r.properties).map(([k,v])=><div key={k}><small>{k}</small><b>{num(v)}</b></div>)}</div></div><div className="panel"><h3>Reliability diagnostics</h3><dl><dt>Maximum Tanimoto</dt><dd>{num(r.tanimoto)} (min {num(r.tanimoto_cutoff)})</dd><dt>Leverage</dt><dd>{num(r.leverage)} (max {num(r.leverage_cutoff)})</dd><dt>Conformal set</dt><dd>{r.conformal_set.join(' / ')||'Empty'}</dd><dt>Nominal class coverage</dt><dd>{pct(1-r.alpha)}</dd><dt>Class 1 decision threshold</dt><dd>{num(r.threshold_low_moderate)}</dd></dl><p>Classification reliability flags do not certify the regression estimate. No regression prediction interval is supplied.</p></div></div>{r.shap&&<div className="panel"><h3>Local SHAP contributions</h3><p>{r.shap.scale}; positive moves toward High, not calibrated probability.</p>{r.shap.features.map(f=><div className="shap" key={f.name}><code>{f.name}</code><div className="shapbar"><i className={f.value<0?'negative':''} style={{width:`${Math.abs(f.value)/Math.max(...r.shap.features.map(x=>Math.abs(x.value)),1e-9)*100}%`}}/></div><b>{num(f.value)}</b></div>)}</div>}{r.shap_error&&<div className="notice">{r.shap_error}</div>}{r.save_warning&&<div className="notice">{r.save_warning}</div>}{r.saved&&<p className="good">Saved to your history.</p>}<button className="secondary" onClick={()=>downloadCSV([r])}>Download prediction CSV</button></section>}
createRoot(document.getElementById('root')).render(<App/>);
