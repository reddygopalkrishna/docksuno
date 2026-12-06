export type Role = 'operator' | 'supervisor';
export interface OrderLine {id:string;sku:string;name:string;expected:number;unit:string}
export interface PurchaseOrder {id:string;supplier:string;lines:OrderLine[]}
export interface ReceiptLine {line_id:string;sku:string;name:string;expected:number;received:number|null;damaged:number|null;saleable:number|null;missing:number|null}
export interface AuditEvent {id?:string;action?:string;event?:string;type?:string;actor?:string|{id:string;role:string};revision?:number;timestamp?:string;created_at?:string;details?:Record<string,unknown>;message?:string;detail?:string;at?:string;role?:string}
export interface Receipt {id:string;po_id:string;delivery_id:string;revision:number;status:string;lines:ReceiptLine[];readback?:{token:string;text:string;completed:boolean}|null;confirmed_revision?:number|null;approved_revision?:number|null;result?:{receipt_number:string;case_id:string|null;movement_ids:string[]}|null;audit:AuditEvent[];created_at?:string;updated_at?:string;return_reason?:string;reversal?:Record<string,unknown>}
export interface Inventory {sku:string;name:string;saleable:number;quarantined:number}
export interface Discrepancy {id?:string;case_id?:string;receipt_id?:string;po_id?:string;status?:string;lines?:ReceiptLine[];created_at?:string}
export interface Health {status:string;database:string;voice_mode:string;demo_auth:boolean}
export interface VoiceLocale {code:string;name:string;verification:'synthetic-tested'|'experimental';repeat_received:boolean;readback_language:string}
export const VOICE_LANGUAGES: VoiceLocale[] = [
  {code:'en-IN',name:'English (India)',verification:'synthetic-tested',repeat_received:false,readback_language:'en-IN'},
  {code:'hi-IN',name:'हिन्दी / Hinglish',verification:'experimental',repeat_received:true,readback_language:'en-IN'},
  {code:'te-IN',name:'తెలుగు / Telugu',verification:'experimental',repeat_received:true,readback_language:'en-IN'},
  {code:'kn-IN',name:'ಕನ್ನಡ / Kannada',verification:'experimental',repeat_received:true,readback_language:'en-IN'},
];
export interface VoiceStatus {configured:boolean;provider:string;model:string;mode:string;locales?:VoiceLocale[];readback_language?:string}
export interface TranscriptResult {receipt:Receipt;interpretation:{message:string;changed_lines:unknown[]};latency_ms:number}
export class ApiError extends Error {constructor(message:string,public status:number){super(message)}}
export async function request<T>(path:string,token:string,method='GET',body?:unknown):Promise<T>{
  const response = await fetch(`/api${path}`,{method,headers:{'Content-Type':'application/json',...(token?{Authorization:`Bearer ${token}`}:{})},...(body!==undefined?{body:JSON.stringify(body)}:{})});
  const data = await response.json().catch(()=>({detail:'The server returned an unreadable response.'}));
  if(!response.ok){let detail=data.detail; if(Array.isArray(detail))detail=detail.map((x:{msg?:string})=>x.msg||'Invalid input').join('; ');throw new ApiError(typeof detail==='string'?detail:'The request could not be completed.',response.status)}
  return data as T;
}
