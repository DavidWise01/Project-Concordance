function canonical(v,depth=0){
 if(depth>32)throw Error('depth');
 if(v===null||typeof v==='boolean')return JSON.stringify(v);
 if(typeof v==='number'){if(!Number.isSafeInteger(v))throw Error('number');return String(v)}
 if(typeof v==='string'){if(!v.isWellFormed())throw Error('unicode');return JSON.stringify(v)}
 if(Array.isArray(v))return '['+v.map(x=>canonical(x,depth+1)).join(',')+']';
 if(typeof v==='object'){const keys=Object.keys(v).sort();if(keys.some(k=>/[^\x00-\x7f]/.test(k)))throw Error('key');return '{'+keys.map(k=>canonical(k,depth+1)+':'+canonical(v[k],depth+1)).join(',')+'}'}
 throw Error('type');
}
module.exports={canonical};
