// RSI-002: bounded configuration proposals; no model modification.
function createEngine(authorize) {
  const freeze = x => Object.freeze(x);
  const copy = x => JSON.parse(JSON.stringify(x));
  const identity = "Concordance/RSI/v1";
  const history = [freeze({generation:0,identity,weights:freeze([33,33,34]),score:0,predecessor:null})];
  const pending = new Map();
  const snapshot = () => copy(history[history.length-1]);
  const readHistory = () => copy(history);
  function stage(p) {
    if(!p || typeof p.id !== "string" || !p.id || pending.has(p.id)) return "HOLD: proposal identity";
    if(pending.size >= 32) return "HOLD: staging capacity";
    pending.set(p.id,copy(p)); return "STAGED";
  }
  function admit(id) {
    const p = pending.get(id), s = snapshot();
    if(!p) return "HOLD: unknown proposal";
    pending.delete(id);
    if(p.identity !== identity) return "HOLD: identity";
    if(p.predecessor !== s.generation || p.generation !== s.generation+1) return "HOLD: continuity";
    if(!p.observation || typeof p.observation.source !== "string" || !p.observation.source.trim() || p.observation.kind !== "observed") return "HOLD: provenance";
    if(!Number.isFinite(p.score) || p.score <= s.score || p.score > 1 || p.heldOut !== true) return "HOLD: improvement";
    if(p.regression !== false || !Array.isArray(p.weights) || p.weights.length !== 3 || !p.weights.every(x=>Number.isInteger(x)&&x>=10&&x<=50) || p.weights.reduce((a,b)=>a+b,0)!==100 || !Number.isInteger(p.cost) || p.cost<0 || p.cost>100 || history.length>=1024) return "HOLD: resources or regression";
    if(authorize(copy(p),copy(s))!==true) return "HOLD: authorization";
    history.push(freeze({generation:p.generation,identity,weights:freeze([...p.weights]),score:p.score,predecessor:s.generation}));
    return "ADMITTED";
  }
  return freeze({snapshot,readHistory,stage,admit});
}
