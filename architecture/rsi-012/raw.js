const crypto=require('node:crypto');
function admit(raw){
 if(raw.length>65536)throw Error('capacity');
 const s=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(raw);let i=0;
 const ws=()=>{while(/[ \r\n\t]/.test(s[i]||'!'))i++};
 function string(){const start=i++;while(i<s.length){const c=s[i++];if(c==='\\'){i++;continue}if(c==='"'){const v=JSON.parse(s.slice(start,i));if(!v.isWellFormed())throw Error('unicode');return v}}throw Error('string')}
 function value(d){if(d>32)throw Error('depth');ws();const c=s[i];if(c==='"')return JSON.stringify(string());if(c==='['){i++;ws();const a=[];if(s[i]!==']'){while(true){a.push(value(d+1));ws();if(s[i]!==',')break;i++}}if(s[i++]!==']')throw Error('array');return '['+a.join(',')+']'}if(c==='{'){i++;ws();const m=new Map();if(s[i]!=='}'){while(true){ws();if(s[i]!=='"')throw Error('key');const k=string();if(/[^\x00-\x7f]/.test(k)||m.has(k))throw Error('key');ws();if(s[i++]!==':')throw Error('colon');m.set(k,value(d+1));ws();if(s[i]!==',')break;i++}}if(s[i++]!=='}')throw Error('object');return '{'+[...m.keys()].sort().map(k=>JSON.stringify(k)+':'+m.get(k)).join(',')+'}'}for(const t of ['true','false','null'])if(s.startsWith(t,i)){i+=t.length;return t}const m=/^(-?)(0|[1-9][0-9]*)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?/.exec(s.slice(i));if(!m)throw Error('token');i+=m[0].length;let digits=(m[2]+(m[3]||'')).replace(/^0+/,'');if(!digits)return '0';const e=m[4]||'0';if(e.replace(/^[+-]?0*/,'').length>5)throw Error('exponent');const shift=Number(e)-(m[3]||'').length;if(shift<0){const n=-shift;if(n>digits.length||!digits.endsWith('0'.repeat(n)))throw Error('fraction');digits=digits.slice(0,-n)}else{if(digits.length+shift>16)throw Error('range');digits+='0'.repeat(shift)}if(digits.length>16||BigInt(digits)>9007199254740991n)throw Error('range');return m[1]+digits}
 const result=value(0);ws();if(i!==s.length)throw Error('trailing');return Buffer.from(result);
}
function receipt(raw){const canonical=admit(raw),hash=b=>crypto.createHash('sha256').update(b).digest('hex');return {raw_sha256:hash(raw),canonical_sha256:hash(canonical),canonical:canonical.toString('hex')}}
module.exports={admit,receipt};
