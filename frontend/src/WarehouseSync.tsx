import { useEffect, useRef, useState } from 'react';
import { ArrowRightLeft, CheckCheck, LoaderCircle, RefreshCw, ShieldCheck } from 'lucide-react';
import { request, type Receipt, type Role, type WmsStatus } from './api';

const labels:Record<WmsStatus['state'],string>={disabled:'Not configured',not_synced:'Awaiting warehouse sync',pending:'Sync acknowledgement pending',retry_required:'Warehouse retry required',synced:'Warehouse synchronized',ineligible:'Not eligible for warehouse sync'};

export default function WarehouseSync({receipt,role,token,locked=false,onBusyChange}:{receipt:Receipt;role:Role;token:string;locked?:boolean;onBusyChange?:(busy:boolean)=>void}){
  const [status,setStatus]=useState<WmsStatus|null>(null);
  const [loading,setLoading]=useState(true);
  const [syncing,setSyncing]=useState(false);
  const [error,setError]=useState('');
  const generation=useRef(0);
  const active=useRef(false);
  const busyCallback=useRef(onBusyChange);busyCallback.current=onBusyChange;
  const path=`/receipts/${encodeURIComponent(receipt.id)}`;
  useEffect(()=>{
    const epoch=++generation.current;
    setStatus(null);setError('');setLoading(true);
    void request<WmsStatus>(`${path}/wms`,token).then(value=>{if(epoch===generation.current)setStatus(value)}).catch(reason=>{if(epoch===generation.current)setError(reason instanceof Error?reason.message:'Warehouse status could not be loaded.')}).finally(()=>{if(epoch===generation.current)setLoading(false)});
    return()=>{generation.current++;busyCallback.current?.(false)};
  },[path,receipt.revision,receipt.status,token]);

  async function perform(sync:boolean){
    if(active.current)return;
    active.current=true;
    const epoch=generation.current;
    setError('');setLoading(!sync);setSyncing(sync);busyCallback.current?.(true);
    try{
      const value=await request<WmsStatus>(`${path}/${sync?'wms-sync':'wms'}`,token,sync?'POST':'GET',sync?{expected_revision:receipt.revision}:undefined);
      if(epoch===generation.current)setStatus(value);
    }catch(reason){
      if(epoch===generation.current)setError(reason instanceof Error?reason.message:'Warehouse synchronization could not be completed.');
      if(sync){try{const value=await request<WmsStatus>(`${path}/wms`,token);if(epoch===generation.current)setStatus(value)}catch{/* Keep the last known status and the original action error. */}}
    }finally{
      active.current=false;
      if(epoch===generation.current){setLoading(false);setSyncing(false);busyCallback.current?.(false)}
    }
  }
  const reversed=receipt.status==='reversed';
  const stale=status?.enabled&&status.source_revision!==receipt.revision;
  const supervisorRequired=reversed&&role!=='supervisor';
  const actionable=status?.enabled&&!stale&&!['disabled','ineligible'].includes(status.state);
  const retry=status&&['pending','retry_required','synced'].includes(status.state);
  return <section className="panel warehouse-sync" aria-labelledby="warehouse-sync-heading">
    <div className="warehouse-sync-heading"><div className="warehouse-sync-icon"><ArrowRightLeft size={23}/></div><div><span className="eyebrow">SEPARATE EXTERNAL SYSTEM</span><h2 id="warehouse-sync-heading">Warehouse synchronization</h2><p>{status?.enabled?'Odoo 18 · isolated synthetic warehouse':'Optional Odoo inventory connection'}</p></div></div>
    <div className="warehouse-sync-states">
      <div><span className="warehouse-state-icon"><CheckCheck size={19}/></span><div><small>DockSuno ledger · revision {receipt.revision}</small><strong>{reversed?'Reversed in DockSuno':'Posted in DockSuno'}</strong></div></div>
      <div><span className={`warehouse-state-icon ${status?.state==='synced'&&!stale?'':'warehouse-state-neutral'}`}>{syncing||loading?<LoaderCircle size={19} className="spin"/>:<ArrowRightLeft size={19}/>}</span><div><small>External warehouse{status?.source_revision!==undefined?` · revision ${status.source_revision}`:''}</small><strong>{syncing?'Synchronizing warehouse…':loading&&!status?'Checking connection…':stale?'Saved sync belongs to another revision':status?labels[status.state]:'Status unavailable'}</strong></div></div>
    </div>
    <p className="warehouse-sync-boundary">{reversed?'The DockSuno reversal is recorded. Returning stock in the warehouse is a separate operation.':'The DockSuno receipt is posted. Moving stock in the warehouse is a separate operation.'} A sync failure does not undo the DockSuno record.</p>
    {status?.message&&<p className="warehouse-sync-message">{status.message}</p>}
    {status?.result&&<div className="warehouse-sync-references">{Boolean(status.result.picking_names?.length)&&<div><small>Warehouse receipts</small><strong>{status.result.picking_names!.join(' · ')}</strong></div>}{Boolean(status.result.reversal_names?.length)&&<div><small>Warehouse returns</small><strong>{status.result.reversal_names!.join(' · ')}</strong></div>}</div>}
    {status?.enabled&&<p className="warehouse-sync-meta">{status.attempts??0} sync attempt{status.attempts===1?'':'s'} · {status.operation==='reverse'?'Return transfer':'Receipt transfer'} · Synthetic test deliveries only (WMS-SYNTH-…)</p>}
    {error&&<div role="alert" className="warehouse-sync-error"><strong>Warehouse action needs attention</strong><p>{error}</p><span>The internal receipt remains {reversed?'reversed':'posted'}.</span></div>}
    {supervisorRequired&&status?.enabled&&<p className="warehouse-sync-permission"><ShieldCheck size={17}/>{status.state==='synced'?'The warehouse return is complete. Only a supervisor can retry its synchronization.':'A supervisor must synchronize the warehouse return.'}</p>}
    <div className="warehouse-sync-actions"><button className="button primary" disabled={!actionable||supervisorRequired||locked||loading||syncing} onClick={()=>void perform(true)}>{syncing?<LoaderCircle size={17} className="spin"/>:retry?<RefreshCw size={17}/>:<ArrowRightLeft size={17}/>} {syncing?'Synchronizing…':status?.state==='synced'?'Retry sync safely':retry?'Retry warehouse sync':reversed?'Sync warehouse return':'Sync to warehouse'}</button><button className="button secondary" disabled={locked||loading||syncing} onClick={()=>void perform(false)}><RefreshCw size={16}/>Refresh sync status</button></div>
  </section>;
}
