// Portable version of the_eye.learner. Registry and initial masses come from Python.
function eyeLearner(spec) {
  const grid = spec.latent_rates, prior = spec.symmetric_pseudocount_per_outcome;
  const experts = spec.experts.map(rule => ({
    rule, name: rule.name, weight: rule.mass, p: rule.probability ?? 0.5,
    counts: Array.from({length: rule.period || 2**(rule.depth || 0)}, () => [0,0]),
    key: rule.depth || rule.mask ? null : 0, flip: 0,
    dist: grid.map(() => 1/grid.length)
  }));
  let n=0, history=0;
  function predict() {
    return experts.reduce((p,e) => p+e.p*e.weight,0);
  }
  function update(y) {
    if (y!==0 && y!==1) throw Error("Expected a binary observation");
    const likelihood = y ? predict() : 1-predict();
    n++;
    history=((history<<1)|y)&65535;
    for (const e of experts) {
      const r=e.rule;
      e.weight = (1-spec.share)*e.weight*(y ? e.p : 1-e.p)/likelihood + spec.share*r.mass;
      if (r.kind==="fixed") continue;
      if (r.kind==="filter") {
        if (r.match && n===1) continue;
        const event=r.match ? y===((history>>1)&1) : y;
        const post=e.dist.map((v,i)=>v*(event ? grid[i] : 1-grid[i]));
        const total=post.reduce((a,b)=>a+b,0);
        e.dist=post.map((v,i)=>(1-r.hazard)*v/total+r.hazard*(
          r.transition==="reflect" ? post[post.length-1-i]/total : 1/post.length));
        const rate=e.dist.reduce((s,v,i)=>s+v*grid[i],0);
        e.p=r.match && !y ? 1-rate : rate;
        continue;
      }
      if (r.decay) for (const pair of e.counts) {
        pair[0]*=r.decay;
        pair[1]*=r.decay;
      }
      if (e.key!==null) e.counts[e.key][y^e.flip]++;
      if (r.mask) {
        if (n<32-Math.clz32(r.mask)) continue;
        e.key=0;
        e.flip=1;
        for (let mask=history&r.mask;mask;mask&=mask-1) e.flip^=1;
      } else if (r.period) e.key=n%r.period;
      else {
        if (n<r.depth) continue;
        e.key=history&((1<<r.depth)-1);
      }
      const c=e.counts[e.key];
      e.p=(c[1^e.flip]+prior)/(c[0]+c[1]+2*prior);
    }
    // Normalize to keep floating point round-off from accumulating on long streams.
    const total=experts.reduce((s,e)=>s+e.weight,0);
    for(const e of experts) e.weight/=total;
  }
  return {
    predict, update,
    explain:()=>experts.map(e=>({name:e.name,weight:e.weight,p:e.p})).sort((a,b)=>b.weight-a.weight)
  };
}
