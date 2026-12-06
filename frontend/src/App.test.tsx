// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom/vitest';
import App from './App';
import type { Receipt } from './api';

const voiceMocks=vi.hoisted(()=>({
  speak:vi.fn(()=>({stop:vi.fn()})),
  sessions:[] as Array<{requestReadback:ReturnType<typeof vi.fn>;options:{locale?:string;onStatus:(s:string)=>void;onTranscript:(text:string)=>void;onReceipt:(r:Receipt)=>void;onReadbackState:(s:'speaking'|'complete'|'interrupted')=>void}}>
}));
vi.mock('./voice',()=>({
  browserSpeechSupported:()=>false,startBrowserRecognition:vi.fn(),speakReadback:voiceMocks.speak,
  GeminiVoiceSession:class{
    requestReadback=vi.fn();
    constructor(public options:{locale?:string;onStatus:(s:string)=>void;onTranscript:(text:string)=>void;onReceipt:(r:Receipt)=>void;onReadbackState:(s:'speaking'|'complete'|'interrupted')=>void}){voiceMocks.sessions.push(this)}
    async start(){this.options.onStatus('Gemini Live connected')}
    stop(){this.options.onStatus('Native voice stopped')}
  }
}));
const baseReceipt:Receipt={id:'receipt-1',po_id:'4821',delivery_id:'DEL-TEST',revision:7,status:'readback_ready',lines:[{line_id:'tea',sku:'TEA-100',name:'Assam Tea',expected:100,received:98,damaged:2,saleable:96,missing:2}],readback:{token:'readback-7',text:'98 received, two damaged, 96 saleable and two missing.',completed:true},confirmed_revision:null,approved_revision:null,result:null,audit:[{action:'corrected',at:'2026-12-05T11:00:00Z',revision:7,actor:'operator',role:'operator',detail:'Five damaged corrected to two.'}]};
let state:Receipt;
let cloudEnvironment=false;
let geminiConfigured=false;
let geminiProvider='developer';
let wmsEnabled=false;
let authRole:'operator'|'supervisor'='operator';
let calls:{path:string;body:Record<string,unknown>}[];
beforeEach(()=>{
  state=structuredClone(baseReceipt);cloudEnvironment=false;geminiConfigured=false;geminiProvider='developer';wmsEnabled=false;authRole='operator';voiceMocks.sessions.length=0;voiceMocks.speak.mockClear();calls=[];sessionStorage.clear();window.history.replaceState({},'', '/?receipt=receipt-1&revision=7');
  vi.stubGlobal('fetch',vi.fn(async(input:RequestInfo|URL,init?:RequestInit)=>{
    const path=String(input).replace('/api','');const body=init?.body?JSON.parse(String(init.body)):{};
    calls.push({path,body});let payload:unknown;
    if(path==='/auth/me')payload={user:{id:'user-1',username:'warehouse.user',display_name:'Warehouse User',role:authRole},csrf_token:'csrf-test',expires_at:new Date(Date.now()+3600000).toISOString()};
    else if(path==='/health')payload={status:'ok',database:cloudEnvironment?'firestore':'firestore-emulator',demo_auth:!cloudEnvironment,voice_mode:'local',wms_enabled:wmsEnabled};
    else if(path==='/voice/status')payload={configured:geminiConfigured,provider:geminiConfigured?geminiProvider:'local',model:geminiConfigured?'test-live-model':'',mode:geminiConfigured?'gemini':'local'};
    else if(path==='/orders')payload=[{id:'4821',supplier:'Deccan Distribution',lines:[{id:'tea',name:'Assam Tea',sku:'TEA-100',expected:100,unit:'cartons'}]}];
    else if(path==='/receipts')payload=[state];
    else if(path==='/inventory'||path==='/cases')payload=[];
    else if(path==='/receipts/receipt-1/transcript')payload={receipt:state,interpretation:{message:'Counts checked.',changed_lines:['tea']},latency_ms:1};
    else if(path==='/receipts/receipt-1/readback'){state={...state,status:'readback_ready',readback:{token:'fresh-7',text:baseReceipt.readback!.text,completed:false}};payload=state;}
    else if(path==='/receipts/receipt-1/readback-complete'){state={...state,readback:{...state.readback!,completed:true}};payload=state;}
    else if(path==='/receipts/receipt-1/confirm'){state={...state,status:'awaiting_approval',confirmed_revision:7};payload=state;}
    else if(path==='/receipts/receipt-1/approve'){state={...state,status:'approved',approved_revision:7};payload=state;}
    else if(path==='/receipts/receipt-1/wms')payload={enabled:false,state:'disabled',message:'Optional Odoo WMS sync is not configured'};
    else if(path==='/receipts/receipt-1')payload=state;
    else return new Response(JSON.stringify({detail:`Unexpected test request ${path}`}),{status:404});
    return new Response(JSON.stringify(payload),{status:200,headers:{'Content-Type':'application/json'}});
  }));
});
afterEach(()=>{cleanup();vi.unstubAllGlobals()});

describe('receipt review safeguards',()=>{
  it('keeps the operator identity when viewing supervisor review and blocks approval',async()=>{
    state={...state,status:'awaiting_approval',confirmed_revision:7};render(<App/>);
    await screen.findByRole('button',{name:'Open review'});
    await userEvent.click(screen.getByRole('button',{name:'Open review'}));
    expect(screen.getByRole('button',{name:'Approve revision 7'})).toBeDisabled();
    expect(screen.getByText('You are signed in as Warehouse User, an operator. A supervisor account must approve this revision.')).toBeVisible();
    expect(screen.getByRole('button',{name:'Sign in as a supervisor'})).toBeEnabled();
    expect(calls.some(c=>c.path.endsWith('/approve'))).toBe(false);
  });
  it('does not expose operator count mutations to a supervisor visiting receiving',async()=>{
    authRole='supervisor';render(<App/>);
    await screen.findByText('Approval will be recorded under Warehouse User.');
    await userEvent.click(screen.getByRole('button',{name:'Receiving desk'}));
    expect(screen.queryByRole('button',{name:'New delivery'})).not.toBeInTheDocument();
    expect(screen.queryByRole('spinbutton',{name:'Assam Tea received'})).not.toBeInTheDocument();
    expect(screen.queryByRole('button',{name:'Apply counts'})).not.toBeInTheDocument();
    expect(screen.queryByRole('button',{name:'Start microphone'})).not.toBeInTheDocument();
  });
  it('generates eligible synthetic delivery references only when warehouse sync is enabled',async()=>{
    wmsEnabled=true;window.history.replaceState({},'','/');render(<App/>);
    await screen.findByText('Odoo sandbox enabled.');
    await waitFor(()=>expect((screen.getByLabelText('Delivery reference') as HTMLInputElement).value).toMatch(/^WMS-SYNTH-/));
    expect(screen.getByText(/This isolated warehouse contains synthetic stock/)).toBeVisible();
    await userEvent.click(screen.getByRole('button',{name:'New delivery'}));
    expect((screen.getByLabelText('Delivery reference') as HTMLInputElement).value).toMatch(/^WMS-SYNTH-/);
  });
  it('retains ordinary delivery defaults when optional warehouse sync is disabled',async()=>{
    window.history.replaceState({},'','/');render(<App/>);
    await waitFor(()=>expect(screen.getByRole('button',{name:'Open delivery'})).toBeEnabled());
    expect((screen.getByLabelText('Delivery reference') as HTMLInputElement).value).toMatch(/^DEL-/);
    expect(screen.queryByText('Odoo sandbox enabled.')).not.toBeInTheDocument();
  });
  it('never replaces a manually entered delivery reference when warehouse capability changes',async()=>{
    window.history.replaceState({},'','/');render(<App/>);
    await waitFor(()=>expect(screen.getByRole('button',{name:'Open delivery'})).toBeEnabled());
    const input=screen.getByLabelText('Delivery reference');
    await userEvent.clear(input);await userEvent.type(input,'ARRIVAL-KEEP-THIS');
    wmsEnabled=true;await userEvent.click(screen.getByRole('button',{name:'Refresh workspace'}));
    await screen.findByText('Odoo sandbox enabled.');
    expect(input).toHaveValue('ARRIVAL-KEEP-THIS');
  });
  it('shows optional warehouse reconciliation only after internal posting',async()=>{
    state={...state,status:'committed',confirmed_revision:7,approved_revision:7,result:{receipt_number:'RCV-WMS-UI',case_id:'CASE-WMS',movement_ids:['move-1']}};
    render(<App/>);
    expect(await screen.findByRole('heading',{name:'Warehouse synchronization'})).toBeVisible();
    expect(await screen.findByText('Not configured')).toBeVisible();
    expect(screen.getByRole('button',{name:'Retry posting safely'})).toBeEnabled();
    expect(screen.getByRole('button',{name:'Sync to warehouse'})).toBeDisabled();
    expect(calls.some(c=>c.path.endsWith('/wms-sync'))).toBe(false);
  });
  it('never applies untouched native conversation history as a count instruction',async()=>{
    geminiConfigured=true;state={...state,status:'draft',readback:null};
    const user=userEvent.setup();render(<App/>);
    await waitFor(()=>expect(screen.getByLabelText('Voice mode')).toHaveValue('gemini'));
    await user.click(screen.getByRole('button',{name:'Start microphone'}));
    await waitFor(()=>expect(voiceMocks.sessions).toHaveLength(1));
    const live=voiceMocks.sessions[0];
    await act(async()=>{live.options.onTranscript('You: Tea 98 received, 5 damaged.\nDockSuno: Five damaged.\nYou: Wait, two damaged.')});
    await user.click(screen.getByRole('button',{name:'Stop microphone'}));
    const apply=screen.getByRole('button',{name:'Apply counts'});
    expect(apply).toBeDisabled();
    expect(calls.some(c=>c.path.endsWith('/transcript'))).toBe(false);
    const field=screen.getByLabelText('Transcript & corrections');
    await user.clear(field);await user.type(field,'Tea 98 received, 2 damaged.');
    expect(apply).toBeEnabled();
    expect(field).toHaveValue('Tea 98 received, 2 damaged.');
    await user.click(apply);
    await waitFor(()=>expect(calls.find(c=>c.path.endsWith('/transcript'))?.body).toEqual({expected_revision:7,text:'Tea 98 received, 2 damaged.'}));
  });
  it('defaults to Gemini when configured without manufacturing a user preference',async()=>{
    geminiConfigured=true;render(<App/>);
    const mode=await screen.findByLabelText('Voice mode');
    await waitFor(()=>expect(mode).toHaveValue('gemini'));
    expect(sessionStorage.getItem('docksuno.voice-mode')).toBeNull();
    expect(screen.getByTestId('voice-provider')).toHaveTextContent('Gemini Developer API · configured');
    expect(screen.queryByText('This connection does not verify Google Cloud or Gemini Enterprise integration.')).not.toBeInTheDocument();
  });
  it('preserves an explicit browser-voice choice across a remount even when Gemini is configured',async()=>{
    geminiConfigured=true;const user=userEvent.setup();const first=render(<App/>);
    await waitFor(()=>expect(screen.getByLabelText('Voice mode')).toHaveValue('gemini'));
    await user.selectOptions(screen.getByLabelText('Voice mode'),'browser');
    expect(sessionStorage.getItem('docksuno.voice-mode')).toBe('browser');
    first.unmount();render(<App/>);
    await screen.findByRole('option',{name:'Gemini Live'});
    expect(screen.getByLabelText('Voice mode')).toHaveValue('browser');
    expect(screen.getByText('Browser speech or typed counts. Native Gemini voice is not active.')).toBeInTheDocument();
  });
  it('identifies a configured Google Cloud voice provider separately from Developer API',async()=>{
    geminiConfigured=true;geminiProvider='vertex';render(<App/>);
    await waitFor(()=>expect(screen.getByTestId('voice-provider')).toHaveTextContent('Google Cloud (Vertex AI) · configured'));
    expect(screen.queryByText('This connection does not verify Google Cloud or Gemini Enterprise integration.')).not.toBeInTheDocument();
  });
  it('uses native readback in Gemini mode and requires microphone stop before confirmation',async()=>{
    geminiConfigured=true;state={...state,status:'draft',readback:null};
    const user=userEvent.setup();render(<App/>);
    await screen.findByRole('option',{name:'Gemini Live'});
    await user.selectOptions(screen.getByLabelText('Voice mode'),'gemini');
    await user.selectOptions(screen.getByLabelText('Voice language'),'kn-IN');
    await user.click(screen.getByRole('button',{name:'Read back quantities'}));
    await waitFor(()=>expect(voiceMocks.sessions).toHaveLength(1));
    const live=voiceMocks.sessions[0];
    expect(live.options.locale).toBe('kn-IN');
    expect(screen.getByText(/individual digits are optional/)).toBeInTheDocument();
    expect(live.requestReadback).toHaveBeenCalledWith(7);
    expect(screen.getByLabelText('Voice mode')).toBeDisabled();
    expect(voiceMocks.speak).not.toHaveBeenCalled();
    await act(async()=>{live.options.onReadbackState('speaking')});
    expect(screen.getByText('READING BACK')).toBeInTheDocument();
    expect(screen.getByRole('heading',{name:'Check the spoken counts.'})).toBeInTheDocument();
    expect(screen.getByText('Listen to the saved quantities. Confirmation unlocks after playback and microphone stop.')).toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Stop microphone'})).toHaveTextContent('Stop');
    expect(screen.queryByText('CONNECTING VOICE')).not.toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Confirm revision 7'})).toBeDisabled();
    await act(async()=>{
      live.options.onReceipt({...state,status:'readback_ready',readback:{token:'native-7',text:'Native Gemini readback',completed:true}});
      live.options.onReadbackState('complete');
    });
    expect(screen.getByRole('button',{name:'Confirm revision 7'})).toBeDisabled();
    await user.click(screen.getByRole('button',{name:'Stop microphone'}));
    expect(screen.getByRole('button',{name:'Confirm revision 7'})).toBeEnabled();
    expect(calls.some(c=>c.path.endsWith('/readback-complete'))).toBe(false);
  });
  it('shows the actual cloud database environment instead of a hardcoded local badge',async()=>{
    cloudEnvironment=true;render(<App/>);
    await screen.findByText('Cloud workspace');
    expect(screen.getByText('Cloud Firestore')).toBeInTheDocument();
    expect(screen.getByText('CLOUD')).toBeInTheDocument();
    expect(screen.queryByText('LOCAL')).not.toBeInTheDocument();
    expect(screen.queryByText('Local sandbox')).not.toBeInTheDocument();
  });
  it('makes connection settings accessible from the top bar independently of sidebar controls',async()=>{
    const user=userEvent.setup();render(<App/>);
    await screen.findByText('Local sandbox');
    await user.click(screen.getByRole('button',{name:'Open connection settings'}));
    expect(screen.getByRole('dialog',{name:'Connection settings'})).toBeInTheDocument();
    expect(screen.queryByLabelText('Operator token')).not.toBeInTheDocument();
    expect(screen.queryByLabelText('Supervisor token')).not.toBeInTheDocument();
    expect(screen.getByText('warehouse.user · Receiving operator')).toBeInTheDocument();
    expect(screen.getByText(/Cloud deployment and Gemini Enterprise registration remain unverified/)).toBeInTheDocument();
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog',{name:'Connection settings'})).not.toBeInTheDocument();
    expect(screen.getByRole('button',{name:'Open connection settings'})).toHaveFocus();
  });
  it('blocks confirmation and readback when the visible quantities have unsaved changes',async()=>{
    const user=userEvent.setup();render(<App/>);
    const confirm=await screen.findByRole('button',{name:'Confirm revision 7'});
    await waitFor(()=>expect(confirm).toBeEnabled());
    const damage=screen.getByRole('spinbutton',{name:'Assam Tea damaged'});
    await user.clear(damage);await user.type(damage,'5');
    expect(confirm).toBeDisabled();
    expect(screen.getByRole('button',{name:'Read back quantities'})).toBeDisabled();
    expect(screen.getByText('Unsaved counts. Save these changes before confirming.')).toBeInTheDocument();
    expect(calls.some(c=>c.path.endsWith('/confirm'))).toBe(false);
  });
  it('requires explicit review when an Enterprise link refers to an older revision',async()=>{
    authRole='supervisor';state={...state,status:'awaiting_approval',confirmed_revision:7};
    window.history.replaceState({},'', '/?view=supervisor&receipt=receipt-1&revision=6');
    const user=userEvent.setup();render(<App/>);
    const approve=await screen.findByRole('button',{name:'Approve revision 7'});
    expect(approve).toBeDisabled();
    expect(screen.getByText('This review link refers to revision 6.')).toBeInTheDocument();
    await user.click(screen.getByRole('button',{name:'I have reviewed revision 7'}));
    expect(approve).toBeEnabled();
    await user.click(approve);
    await waitFor(()=>expect(calls.some(c=>c.path.endsWith('/approve')&&c.body.expected_revision===7)).toBe(true));
  });
  it('shows saved Telugu counts while keeping visual review and confirmation separate',async()=>{
    state={...state,status:'draft',readback:null};
    const user=userEvent.setup();render(<App/>);
    const visual=await screen.findByRole('button',{name:'Review on screen'});
    expect(screen.queryByRole('region',{name:'Telugu count review'})).not.toBeInTheDocument();
    await user.selectOptions(screen.getByRole('combobox',{name:'Voice language'}),'te-IN');
    await waitFor(()=>expect(visual).toBeEnabled());await user.click(visual);
    const telugu=await screen.findByRole('region',{name:'Telugu count review'});
    expect(telugu).toHaveTextContent('తెలుగులో లెక్కలు / Telugu count review');
    expect(telugu).toHaveTextContent('Revision 7');
    expect(telugu).toHaveTextContent('Spoken readback is currently English. Review these saved counts in Telugu.');
    expect(telugu).toHaveTextContent('అందినవి / Received: 98');
    expect(telugu).toHaveTextContent('దెబ్బతిన్నవి / Damaged: 2');
    expect(telugu).toHaveTextContent('అమ్మదగినవి / Saleable: 96');
    expect(telugu).toHaveTextContent('విడిగా ఉంచాల్సినవి / Quarantined: 2');
    expect(telugu).toHaveTextContent('లోటు / Missing: 2');
    const reviewed=await screen.findByRole('button',{name:'I reviewed the written counts'});
    const confirm=screen.getByRole('button',{name:'Confirm revision 7'});
    expect(confirm).toBeDisabled();
    await user.click(reviewed);
    await waitFor(()=>expect(confirm).toBeEnabled());
    expect(calls.some(c=>c.path.endsWith('/confirm'))).toBe(false);
    await user.click(confirm);
    await screen.findByText('Sent for supervisor review');
    expect(calls.find(c=>c.path.endsWith('/confirm'))?.body).toEqual({expected_revision:7,token:'fresh-7'});
    expect(calls.some(c=>c.path.endsWith('/commit'))).toBe(false);
  });
});
