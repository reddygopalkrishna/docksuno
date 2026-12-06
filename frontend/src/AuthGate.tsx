import { useEffect, useState, type ReactNode } from 'react';
import { ArrowRight, AudioLines, LoaderCircle, LockKeyhole, ShieldCheck } from 'lucide-react';
import { ApiError, request, SESSION_EXPIRED_EVENT, setAuthSession, type AuthSession } from './api';

export default function AuthGate({children}:{children:(session:AuthSession,signOut:()=>Promise<void>)=>ReactNode}){
  const [session,setSession]=useState<AuthSession|null>(null);
  const [checking,setChecking]=useState(true);
  const [busy,setBusy]=useState(false);
  const [username,setUsername]=useState('');
  const [password,setPassword]=useState('');
  const [error,setError]=useState('');
  const [notice,setNotice]=useState('');
  function adopt(next:AuthSession|null){setAuthSession(next);setSession(next)}
  useEffect(()=>{
    let active=true;
    setAuthSession(null);
    void request<AuthSession>('/auth/me','').then(next=>{if(active)adopt(next)}).catch(e=>{if(active&&!(e instanceof ApiError&&e.status===401))setError('Sign-in service is unavailable. Please try again shortly.')}).finally(()=>{if(active)setChecking(false)});
    return()=>{active=false;setAuthSession(null)};
  },[]);
  useEffect(()=>{
    function expired(){adopt(null);setPassword('');setNotice('Your session has expired. Sign in again to continue. Saved receipt revisions remain available.')}
    window.addEventListener(SESSION_EXPIRED_EVENT,expired);
    const expires=session?Date.parse(session.expires_at):NaN;
    const timer=Number.isFinite(expires)?window.setTimeout(expired,Math.max(0,Math.min(expires-Date.now(),2147483647))):undefined;
    return()=>{window.removeEventListener(SESSION_EXPIRED_EVENT,expired);if(timer!==undefined)window.clearTimeout(timer)};
  },[session]);
  async function login(event:React.FormEvent){
    event.preventDefault();if(busy)return;
    setBusy(true);setError('');setNotice('');
    try{const next=await request<AuthSession>('/auth/login','','POST',{username:username.trim(),password});setPassword('');adopt(next)}catch(e){setPassword('');setError(e instanceof Error?e.message:'Sign-in failed. Please try again.')}finally{setBusy(false)}
  }
  async function signOut(){
    try{await request<void>('/auth/logout','','POST',{})}catch(e){if(!(e instanceof ApiError&&e.status===401))throw e}
    adopt(null);setPassword('');setNotice('Signed out. Sign in with your own account to continue.');
  }
  if(checking)return <main className="auth-shell"><div className="auth-loading" role="status"><LoaderCircle className="spin"/><span>Checking your session…</span></div></main>;
  if(session)return children(session,signOut);
  return <main className="auth-shell"><section className="auth-story"><a href="#" className="wordmark"><span className="brand-icon"><AudioLines size={24}/></span><span>DockSuno<span className="wordmark-dot">.</span></span></a><div><span className="eyebrow">WAREHOUSE RECEIVING</span><h1>Every count.<br/>Accounted for.</h1><p>Speak the counts. Review the correction. Keep the right people in control of every receipt.</p></div><span className="auth-sandbox"><ShieldCheck size={18}/>Sandbox workspace · synthetic warehouse data</span></section><section className="auth-card"><span className="auth-lock"><LockKeyhole size={24}/></span><span className="eyebrow">YOUR WORKSPACE</span><h2>Sign in to DockSuno</h2><p>Use the account provided by your workspace administrator. Your account determines which actions you can take.</p>{notice&&<div className="auth-notice" role="status">{notice}</div>}{error&&<div className="auth-error" role="alert">{error}</div>}<form onSubmit={event=>void login(event)}><label>Username<input name="username" autoComplete="username" autoCapitalize="none" spellCheck={false} required value={username} onChange={e=>setUsername(e.target.value)} disabled={busy}/></label><label>Password<input name="password" type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)} disabled={busy}/></label><button className="button primary wide" disabled={busy||!username.trim()||!password}>{busy?<LoaderCircle size={18} className="spin"/>:<ArrowRight size={18}/>} {busy?'Signing in…':'Sign in'}</button></form><p className="auth-help">Need access? Ask the workspace administrator for your assigned account. Supervisor approval requires a supervisor account.</p><div className="auth-private"><LockKeyhole size={15}/><span>Your password stays out of the activity trail.</span></div></section></main>;
}
