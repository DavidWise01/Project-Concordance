// RSI-003-R: bounded synthetic configuration ledger.
function createLedger(digest, authorize) {
 const identity="Concordance/RSI/v1",copy=x=>JSON.parse(JSON.stringify(x));
 const hash=x=>{const h=digest(JSON.stringify(x));if(!/^[0-9a-f]{64}$/.test(h))throw Error("digest contract");return h};
 const suite=[[25,35,40],[30,30,40],[35,30,35]];
 const valid=w=>Array.isArray(w)&&w.length===3&&w.every(x=>Number.isInteger(x)&&x>=10&&x<=50)&&w.reduce((a,b)=>a+b,0)===100;
 const evaluate=w=>suite.map(t=>t.reduce((s,x,j)=>s+Math.abs(x-w[j]),0));
 const record=(n,prev,w,e,id)=>{const payload=["RSI-003/v1",identity,n,prev,w,e,id];return {payload,hash:hash(payload)}};
 const history=[record(0,null,[33,33,34],evaluate([33,33,34]),null)],pending=new Map(),consumed=new Set();
 let busy=false,halted=false;
 const snapshot=()=>copy(history[history.length-1]),readHistory=()=>copy(history);
 function stage(p){
 if(busy||halted)return "HOLD: locked";
 if(!p||typeof p.id!=="string"||!p.id||p.id.length>128||pending.has(p.id)||consumed.has(p.id))return "HOLD: proposal identity";
 if(pending.size>=32||consumed.size+pending.size>=1024)return "HOLD: capacity";
 if(!valid(p.weights)||typeof p.previous!=="string")return "HOLD: schema";
 pending.set(p.id,{id:p.id,identity:p.identity,previous:p.previous,weights:[...p.weights]});return "STAGED";
 }
 function admit(id){
 if(busy||halted)return "HOLD: locked";
 const p=pending.get(id);if(!p)return "HOLD: unknown proposal";
 busy=true;
 try{
 pending.delete(id);consumed.add(id);
 const s=history[history.length-1],old=s.payload[5];
 if(p.identity!==identity)return "HOLD: identity";
 if(p.previous!==s.hash)return "HOLD: continuity";
 if(history.length>=1024)return "HOLD: capacity";
 const evidence=evaluate(p.weights);
 if(evidence.some((x,i)=>x>old[i]))return "HOLD: regression";
 if(evidence.reduce((a,b)=>a+b,0)>=old.reduce((a,b)=>a+b,0))return "HOLD: improvement";
 const next=record(s.payload[2]+1,s.hash,p.weights,evidence,p.id);
 if(authorize(copy(next),copy(s))!==true)return "HOLD: authorization";
 history.push(next);return "ADMITTED";
 }catch(e){halted=true;throw e}finally{busy=false}
 }
 function verify(records,tip){
 if(!Array.isArray(records)||records.length<1||records.length>1024)return false;
 try{const ids=new Set();for(let i=0;i<records.length;i++){
 const r=records[i],p=r.payload;
 if(!Array.isArray(p)||p.length!==7||p[0]!=="RSI-003/v1"||p[1]!==identity||p[2]!==i||p[3]!==(i?records[i-1].hash:null)||!valid(p[4])||JSON.stringify(p[5])!==JSON.stringify(evaluate(p[4]))||r.hash!==hash(p))return false;
 if(i===0){if(p[6]!==null||JSON.stringify(p[4])!=="[33,33,34]")return false}
 else{const old=records[i-1].payload[5];if(typeof p[6]!=="string"||!p[6]||p[6].length>128||ids.has(p[6])||p[5].some((v,j)=>v>old[j])||p[5].reduce((a,b)=>a+b,0)>=old.reduce((a,b)=>a+b,0))return false;ids.add(p[6])}
 }return records[records.length-1].hash===tip}catch{return false}
 }
 return Object.freeze({snapshot,readHistory,stage,admit,verify});
}

// RSI-004-R: isolated deterministic event reconstruction.
function createJournal(digest, authorize, restored=null, pin=null){
 const copy=x=>JSON.parse(JSON.stringify(x)),hash=x=>digest(JSON.stringify(x));
 let events=[],busy=false,halted=false;
 function replay(log){
  let approval=false;
  const engine=createLedger(digest,()=>approval);
  for(let i=0;i<log.length;i++){
   const event=log[i];
   if(!Array.isArray(event)||event.length!==3)throw Error("event schema at "+i);
   const [op,arg,expected]=event;let actual;
   if(op==="stage") actual=engine.stage(arg);
   else if(op==="admit"){
    if(!Array.isArray(arg)||arg.length!==2||typeof arg[0]!=="string"||typeof arg[1]!=="boolean")throw Error("approval schema at "+i);
    approval=arg[1];try{actual=engine.admit(arg[0])}finally{approval=false}
   }else throw Error("event operation at "+i);
   if(actual!==expected)throw Error("replay mismatch at "+i+": expected "+expected+"; observed "+actual);
  }
  return {engine,admit(id,allow){approval=allow;try{return engine.admit(id)}finally{approval=false}}};
 }
 let live=replay([]);
 function checkpoint(){return hash(["RSI-004/v1",events,live.engine.readHistory()])}
 function exportState(){return copy({version:"RSI-004/v1",events,history:live.engine.readHistory(),tip:checkpoint()})}
 if(restored!==null){
  if(restored.version!=="RSI-004/v1"||!Array.isArray(restored.events)||restored.events.length>4096||typeof pin!=="string"||restored.tip!==pin||hash(["RSI-004/v1",restored.events,restored.history])!==pin)throw Error("checkpoint mismatch");
  events=copy(restored.events);live=replay(events);
  if(JSON.stringify(live.engine.readHistory())!==JSON.stringify(restored.history)||checkpoint()!==pin)throw Error("restoration mismatch");
 }
 function stage(p){
  if(busy||halted)return "HOLD: locked";
  if(events.length>=4096)return "HOLD: journal capacity";
  busy=true;
  try{
   const arg=copy(p);
   if(JSON.stringify(arg).length>4096)return "HOLD: input capacity";
   const result=live.engine.stage(arg);events.push(["stage",arg,result]);return result;
  }catch(e){halted=true;throw e}finally{busy=false}
 }
 function preview(id){return replay(events).admit(id,false)}
 function admit(id){
  if(busy||halted)return "HOLD: locked";
  if(events.length>=4096)return "HOLD: journal capacity";
  if(typeof id!=="string"||id.length>128)return "HOLD: identifier schema";
  busy=true;
  try{
   const decision=preview(id);
   const allow=decision==="HOLD: authorization"&&authorize(id,live.engine.snapshot())===true;
   const result=live.admit(id,allow);events.push(["admit",[id,allow],result]);return result;
  }catch(e){halted=true;throw e}finally{busy=false}
 }
 return Object.freeze({snapshot:()=>live.engine.snapshot(),stage,admit,exportState,checkpoint,preview});
}
