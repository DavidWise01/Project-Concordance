const {admit}=require('./raw.js');
const crypto=require('node:crypto');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
function pin(p){if(typeof p!=='string'||!/^[0-9a-f]{64}$/.test(p))throw Error('pin')}
function chain(records,tip){
 pin(tip);if(!Array.isArray(records)||records.length<1||records.length>1024)throw Error('chain capacity');
 let prev='0'.repeat(64),out=[];
 for(const r of records){
  if(!r||Object.keys(r).sort().join(',')!=='payload,tip')throw Error('schema');
  const p=r.payload;if(!Array.isArray(p)||p.length!==6||p[0]!=='RSI-011/v1'||p[1]!==prev)throw Error('predecessor');
  if(typeof p[4]!=='string'||p[4].length>131072||!/^(?:[0-9a-f]{2})*$/.test(p[4]))throw Error('hex');
  const raw=Buffer.from(p[4],'hex'),canon=admit(raw);
  const actual=['RSI-011/v1',prev,hash(raw),hash(canon),raw.toString('hex'),canon.toString('hex')];
  if(JSON.stringify(actual)!==JSON.stringify(p)||hash(JSON.stringify(actual))!==r.tip)throw Error('receipt mismatch');
  prev=r.tip;out.push(p[4]);
 }
 if(prev!==tip)throw Error('highwater mismatch');return out;
}
module.exports={chain};
