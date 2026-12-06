// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom/vitest';
import WarehouseSync from './WarehouseSync';
import { ApiError, request, type Receipt, type WmsStatus } from './api';

vi.mock('./api',async original=>({...await original<typeof import('./api')>(),request:vi.fn()}));
const api=vi.mocked(request);
const receipt:Receipt={id:'receipt-wms',po_id:'4821',delivery_id:'WMS-SYNTH-UI',revision:3,status:'committed',lines:[],audit:[]};
const ready:WmsStatus={enabled:true,state:'not_synced',source_revision:3,operation:'post',attempts:0,message:'Ready to synchronize this synthetic delivery.'};
const done:WmsStatus={...ready,state:'synced',attempts:1,message:'Warehouse stock transfer completed.',result:{state:'done',picking_names:['WH/IN/00003','WH/IN/00004'],reversal_names:[]}};
afterEach(()=>{cleanup();vi.resetAllMocks()});

describe('separate warehouse synchronization',()=>{
  it('keeps an internally posted receipt distinct from an unconfigured warehouse',async()=>{
    api.mockResolvedValue({enabled:false,state:'disabled',message:'Optional Odoo WMS sync is not configured'});
    render(<WarehouseSync receipt={receipt} role="operator" token="operator-session"/>);
    expect(await screen.findByText('Not configured')).toBeVisible();
    expect(screen.getByText('Posted in DockSuno')).toBeVisible();
    expect(screen.getByRole('button',{name:'Sync to warehouse'})).toBeDisabled();
    expect(api).toHaveBeenCalledExactlyOnceWith('/receipts/receipt-wms/wms','operator-session');
  });

  it('sends the reviewed revision and shows actual warehouse references without changing receipt status',async()=>{
    api.mockResolvedValueOnce(ready).mockResolvedValueOnce(done);
    const busy=vi.fn();render(<WarehouseSync receipt={receipt} role="operator" token="operator-session" onBusyChange={busy}/>);
    await screen.findByText('Awaiting warehouse sync');
    await userEvent.click(screen.getByRole('button',{name:'Sync to warehouse'}));
    expect(await screen.findByText('Warehouse synchronized')).toBeVisible();
    expect(api).toHaveBeenLastCalledWith('/receipts/receipt-wms/wms-sync','operator-session','POST',{expected_revision:3});
    expect(screen.getByText('WH/IN/00003 · WH/IN/00004')).toBeVisible();
    expect(screen.getByText('Posted in DockSuno')).toBeVisible();
    expect(busy).toHaveBeenCalledWith(true);expect(busy).toHaveBeenLastCalledWith(false);
  });

  it('retains the posted record after failure and retries the exact same revision',async()=>{
    api.mockResolvedValueOnce(ready).mockRejectedValueOnce(new ApiError('Warehouse unavailable. Retry this receipt.',503)).mockResolvedValueOnce({...ready,state:'retry_required',attempts:1}).mockResolvedValueOnce({...done,attempts:2});
    render(<WarehouseSync receipt={receipt} role="operator" token="operator-session"/>);
    await screen.findByText('Awaiting warehouse sync');
    await userEvent.click(screen.getByRole('button',{name:'Sync to warehouse'}));
    expect(await screen.findByText('Warehouse retry required')).toBeVisible();
    expect(screen.getByRole('alert')).toHaveTextContent('The internal receipt remains posted.');
    await userEvent.click(screen.getByRole('button',{name:'Retry warehouse sync'}));
    expect(await screen.findByText('Warehouse synchronized')).toBeVisible();
    expect(api.mock.calls.filter(call=>call[2]==='POST').map(call=>call[3])).toEqual([{expected_revision:3},{expected_revision:3}]);
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('permits a persisted pending retry but prevents a second click while a request is active',async()=>{
    let complete!:(value:WmsStatus)=>void;
    api.mockResolvedValueOnce({...ready,state:'pending',attempts:1}).mockImplementationOnce(()=>new Promise(resolve=>{complete=resolve}));
    render(<WarehouseSync receipt={receipt} role="operator" token="operator-session"/>);
    await screen.findByText('Sync acknowledgement pending');
    await userEvent.click(screen.getByRole('button',{name:'Retry warehouse sync'}));
    const button=screen.getByRole('button',{name:'Synchronizing…'});expect(button).toBeDisabled();
    await userEvent.click(button);expect(api.mock.calls.filter(call=>call[2]==='POST')).toHaveLength(1);
    await act(async()=>complete(done));
    expect(screen.getByText('Warehouse synchronized')).toBeVisible();
  });

  it('requires a supervisor for the separate warehouse return',async()=>{
    api.mockResolvedValue({...ready,source_revision:4,operation:'reverse'});
    const {rerender}=render(<WarehouseSync receipt={{...receipt,status:'reversed',revision:4}} role="operator" token="operator-session"/>);
    await screen.findByText('Awaiting warehouse sync');
    expect(screen.getByRole('button',{name:'Sync warehouse return'})).toBeDisabled();
    expect(screen.getByText('A supervisor must synchronize the warehouse return.')).toBeVisible();
    rerender(<WarehouseSync receipt={{...receipt,status:'reversed',revision:4}} role="supervisor" token="supervisor-session"/>);
    await screen.findByText('Awaiting warehouse sync');
    api.mockResolvedValueOnce({...done,source_revision:4,operation:'reverse',result:{state:'done',picking_names:['WH/IN/00003'],reversal_names:['WH/OUT/00003']}});
    await userEvent.click(screen.getByRole('button',{name:'Sync warehouse return'}));
    expect(await screen.findByText('WH/OUT/00003')).toBeVisible();
    expect(api).toHaveBeenLastCalledWith('/receipts/receipt-wms/wms-sync','supervisor-session','POST',{expected_revision:4});
  });

  it('does not present a prior revision as synchronized or allow stale sync',async()=>{
    api.mockResolvedValue({...done,source_revision:2});
    render(<WarehouseSync receipt={receipt} role="operator" token="operator-session"/>);
    expect(await screen.findByText('Saved sync belongs to another revision')).toBeVisible();
    expect(screen.queryByText('Warehouse synchronized')).not.toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Retry sync safely'})).toBeDisabled();
  });

  it('describes supervisor-only retry after the warehouse return is already complete',async()=>{
    api.mockResolvedValue({...done,operation:'reverse',result:{state:'reversed',reversal_names:['WH/OUT/00003']}});
    render(<WarehouseSync receipt={{...receipt,status:'reversed'}} role="operator" token="operator-session"/>);
    expect(await screen.findByText('The warehouse return is complete. Only a supervisor can retry its synchronization.')).toBeVisible();
    expect(screen.queryByText('A supervisor must synchronize the warehouse return.')).not.toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Retry sync safely'})).toBeDisabled();
  });

  it('ignores a late status response after switching receipts',async()=>{
    let old!:(value:WmsStatus)=>void;
    api.mockImplementationOnce(()=>new Promise(resolve=>{old=resolve})).mockResolvedValueOnce({...ready,state:'ineligible',message:'Only WMS-SYNTH test deliveries are eligible.'});
    const {rerender}=render(<WarehouseSync receipt={receipt} role="operator" token="operator-session"/>);
    rerender(<WarehouseSync receipt={{...receipt,id:'other-receipt'}} role="operator" token="operator-session"/>);
    expect(await screen.findByText('Not eligible for warehouse sync')).toBeVisible();
    await act(async()=>old(done));
    expect(screen.queryByText('Warehouse synchronized')).not.toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Sync to warehouse'})).toBeDisabled();
  });
});
