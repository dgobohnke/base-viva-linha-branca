/* KitDash · gráfico de fitas v1.0 (depende de nucleo.js)
   KitDash.Fitas(el, ctx, {gaveta}) -> {atualizar(linhas), focar(nome|null), el}
   Estágios: série -> nível 1 -> nível 2 -> ... A cor da série acompanha a fita de ponta a ponta. */
(function(K){
const RM=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
K.Fitas=(el,ctx,dep)=>{
 const {cfg,t,S,V,N,C,fmt,pct,soma}=ctx,esc=K.esc,o=Object.assign({agrupar:.01,opcoesAgrupar:[.01,.02,0],particulas:true,negativos:'liquido',rotuloSerie:(cfg.series&&cfg.series.rotulo)||t.total},cfg.fitas||{}),SEP='\u0001',ult=N.length-1;
 let linhas=ctx.dados,foco=null,colSel='',minp=o.agrupar,fluxos=[],quadro=null,visivel=true;
 el.classList.add('kd');
 const ops=[...new Set([...o.opcoesAgrupar,minp])].sort((a,b)=>(a||9)-(b||9));
 el.innerHTML=`<div class="kd-topo"><div>${o.titulo?`<h2>${esc(o.titulo)}</h2>`:''}<div class="kd-note">${esc(o.nota||t.dicaFitas)}</div></div><div class="kd-flt"><label>${esc(cfg.coluna.rotulo)}<select data-s="c"><option value="">${t.todos}</option>${ctx.por(ctx.dados,C).map(([n])=>`<option>${esc(n)}</option>`).join('')}</select></label><label>${t.detalhe}<select data-s="g">${ops.map(p=>`<option value="${p}"${p===minp?' selected':''}>${p?t.agrupar(+(p*100).toFixed(1)):t.mostrarTudo}</option>`).join('')}</select></label><button type="button" class="kd-btn">${t.limparFoco}</button></div></div>
 <div class="kd-leg">${S.length>1?S.map(s=>`<span><i class="kd-dot" style="background:${s.corFita}"></i>${esc(s.nome)}</span>`).join(''):''}<span class="info"></span></div><div class="kd-fw"><svg role="group" aria-label="${esc(o.titulo||'Fluxo')}"></svg></div>`;
 const svg=el.querySelector('svg'),info=el.querySelector('.info');
 el.querySelector('[data-s=c]').addEventListener('change',e=>{colSel=e.target.value;desenhar()});
 el.querySelector('[data-s=g]').addEventListener('change',e=>{minp=+e.target.value;desenhar()});
 el.querySelector('button').addEventListener('click',()=>{foco=null;desenhar()});
 const cam=(x,d)=>{let s=String(x[N[0]]);for(let i=1;i<=d;i++)s+=SEP+x[N[i]];return s};
 let R=[],grupo=new Map();const folha=x=>grupo.get(cam(x,ult))||cam(x,ult);

 function desenhar(){
  let r=linhas.filter(x=>!colSel||String(x[C])===colSel),neg=0;
  /* Fita não tem largura negativa. "liquido": compensa estornos dentro de cada fluxo (folha x série) e só tira o fluxo cujo saldo é negativo.
     "excluir": tira toda linha negativa, então o total das fitas deixa de bater com o dos cartões. Nos dois casos o que saiu aparece na legenda. */
  if(o.negativos==='excluir')r=r.filter(x=>x[V]>0||(neg+=x[V],false));
  else{const f=new Map(),k=x=>cam(x,ult)+SEP+ctx.si(x);r.forEach(x=>f.set(k(x),(f.get(k(x))||0)+x[V]));r=r.filter(x=>f.get(k(x))>0||(neg+=x[V],false))}
  if(foco&&!r.some(x=>String(x[N[0]])===foco))foco=null;
  R=foco?r.filter(x=>String(x[N[0]])===foco):r;const T=soma(R);cancelAnimationFrame(quadro);fluxos=[];
  if(!(T>0)){svg.setAttribute('viewBox','0 0 600 40');svg.style.height='40px';svg.innerHTML=`<text x="10" y="24">${t.semValor}</text>`;info.textContent='';return}
  /* agrupa as folhas pequenas em "Outros <pai> (n)"; com foco ligado mostra tudo */
  grupo=new Map();const vf=new Map();R.forEach(x=>{const c=cam(x,ult);vf.set(c,(vf.get(c)||0)+x[V])});
  const gr=new Map();if(ult>0&&!foco&&minp){vf.forEach((v,c)=>{if(v/T<minp){const pai=c.slice(0,c.lastIndexOf(SEP));if(!gr.has(pai))gr.set(pai,[]);gr.get(pai).push(c)}});gr.forEach((L,pai)=>{if(L.length>1)L.forEach(c=>grupo.set(c,pai+SEP+'\u0003'));else gr.delete(pai)})}
  /* nós por estágio, cada um com o valor por série */
  const est=N.map(()=>new Map());R.forEach(x=>{const i=ctx.si(x);for(let d=0;d<=ult;d++){const c=d===ult?folha(x):cam(x,d);let n=est[d].get(c);if(!n)est[d].set(c,n={c,d,s:S.map(()=>0),t:0});n.s[i]+=x[V];n.t+=x[V]}});
  const ord=[[...est[0].values()].sort((a,b)=>b.t-a.t)];for(let d=1;d<=ult;d++)ord.push(ord[d-1].flatMap(p=>[...est[d].values()].filter(n=>n.c.startsWith(p.c+SEP)&&(n.pai=p)).sort((a,b)=>(a.c.endsWith('\u0003')-b.c.endsWith('\u0003'))||b.t-a.t)));
  const tot=ctx.serie(R),orig=S.map((s,i)=>({serie:i,t:tot[i],s:tot.map((v,j)=>i===j?v:0)})).filter(n=>n.t>0);
  /* geometria: mesma escala em todos os estágios; todo nó ocupa ao menos MINI de altura para os rótulos não se sobreporem */
  const GAP=8,NW=14,TOPO=22,MINI=6,nm=n=>n.c.endsWith('\u0003')?`${[...vf.keys()].every(c=>!c.startsWith(n.pai.c+SEP)||grupo.has(c))?'':t.outros+' '}${n.pai.c.split(SEP).pop()} (${gr.get(n.pai.c).length})`:n.c.split(SEP).pop();
  const esq=Math.max(150,...orig.map(n=>20+6.3*(Math.min(40,S[n.serie].rotulo.length)+16))),m=N.length+1,X=m===3?[0,390,730]:m===2?[0,560]:Array.from({length:m},(_,i)=>i*265);X.forEach((_,i)=>X[i]+=esq);const W=X[m-1]+300;
  const H0=Math.max(460,ord[ult].length*34),maxN=Math.max(orig.length,...ord.map(a=>a.length)),esc_=Math.max(H0-GAP*(maxN-1),200)/T;
  const alt=L=>L.reduce((s,n)=>s+Math.max(MINI,n.t*esc_),0)+GAP*(L.length-1),H=Math.max(H0,...[orig,...ord].map(alt));
  [orig,...ord].forEach(L=>{let y=TOPO+(H-alt(L))/2;L.forEach(n=>{n.h=n.t*esc_;const v=Math.max(MINI,n.h);n.y=y+(v-n.h)/2;n.e=n.sa=n.y;y+=v+GAP})});
  const sel=(n,i)=>esc(JSON.stringify({c:n&&n.c,d:n?n.d:-1,i})),fita=(x0,y0,x1,y1,h,cor,k,tip)=>{const M=(x0+x1)/2;fluxos.push({x0,y0,x1,y1,h});return `<path class="f" data-k="${k}" d="M${x0},${y0}C${M},${y0} ${M},${y1} ${x1},${y1}L${x1},${y1+h}C${M},${y1+h} ${M},${y0+h} ${x0},${y0+h}Z" fill="${cor}" fill-opacity=".42"><title>${esc(tip)}</title></path>`};
  let p='';
  ord[0].forEach(n=>orig.forEach(q=>{const v=n.s[q.serie];if(v<=0)return;const h=v*esc_,z=S[q.serie];p+=fita(X[0]+NW,q.sa,X[1],n.e,h,z.corFita,sel(n,q.serie),`${z.nome} → ${nm(n)}: ${fmt(v)} (${pct(v,T)} ${t.doTotal})`);q.sa+=h;n.e+=h}));
  for(let d=1;d<=ult;d++)ord[d].forEach(n=>orig.forEach(q=>{const v=n.s[q.serie];if(v<=0)return;const h=v*esc_,z=S[q.serie];p+=fita(X[d]+NW,n.pai.sa,X[d+1],n.e,h,z.corFita,sel(n,q.serie),`${nm(n)} · ${z.nome}: ${fmt(v)} (${pct(v,n.t)} ${t.de} ${nm(n)})`);n.pai.sa+=h;n.e+=h}));
  const no=(x,n,rot,cor,k,fim,cls)=>{const cy=n.y+n.h/2,tx=fim?x-6:x+NW+6,an=fim?'end':'start',dois=n.h>=24&&!fim&&S.length>1;
   return `<g class="nd ${cls}" data-n="${k}" tabindex="0" role="button" aria-label="${esc(rot)}: ${fmt(n.t)}"><rect x="${x}" y="${n.y}" width="${NW}" height="${Math.max(1.5,n.h)}" fill="${cor}" rx="2"><title>${esc(rot)}: ${fmt(n.t)}${S.length>1&&!fim?' · '+ctx.txSerie(n.s):''}</title></rect><rect x="${x-3}" y="${cy-Math.max(n.h,12)/2}" width="${NW+6}" height="${Math.max(n.h,12)}" fill="transparent" stroke="none"/><text x="${tx}" y="${dois?cy-6:cy}" text-anchor="${an}" dominant-baseline="middle"><tspan font-weight="${cls==='fim'?600:700}">${esc(K.cortar(rot,40))}</tspan>  ${fmt(n.t)} · ${pct(n.t,T)}</text>`+
    (dois?`<text class="v" x="${tx}" y="${cy+8}" dominant-baseline="middle">${S.map((z,i)=>`${esc(z.rotulo)} ${fmt(n.s[i])}`).join(' | ')} · ${esc(S[0].rotulo)} ${pct(n.s[0],n.t)}</text>`:'')+'</g>'};
  let nd=`<text class="h" x="${X[0]+NW}" y="12" text-anchor="end">${esc(o.rotuloSerie)}</text>`+cfg.niveis.map((n,i)=>`<text class="h" x="${X[i+1]}" y="12">${esc(n.rotulo)}</text>`).join('');
  orig.forEach(q=>nd+=no(X[0],q,S[q.serie].rotulo,S[q.serie].corFita,sel(null,q.serie),true,'ini'));
  ord.forEach((L,d)=>L.forEach(n=>nd+=no(X[d+1],n,nm(n),ctx.cor(n.c.split(SEP)[0]),sel(n),false,d===ult?'fim':'meio')));
  svg.setAttribute('viewBox',`0 0 ${W} ${H+TOPO+10}`);svg.style.height=H+TOPO+10+'px';svg.innerHTML=p+'<g class="pt" style="pointer-events:none"></g>'+nd;
  info.textContent=[foco&&`${t.foco}: ${foco}`,ctx.sub(colSel||ctx.escopo),fmt(T),Math.abs(neg)>=.5&&t.negativos(fmt(neg))].filter(Boolean).join(' · ');
  animar()}

 function clicar(k,bloco){
  if(bloco&&k.d===0&&ult>0){foco=foco===k.c?null:k.c;desenhar();const g=[...svg.querySelectorAll('g.nd')].find(x=>JSON.parse(x.dataset.n).c===k.c);g&&g.focus({preventScroll:true});return}
  const outros=k.c&&k.c.endsWith('\u0003'),z=k.i===undefined?null:S[k.i];
  const r=R.filter(x=>(k.i===undefined||ctx.si(x)===k.i)&&(!k.c||(k.d===ult?folha(x):cam(x,k.d))===k.c));
  const partes=k.c?k.c.split(SEP):[];if(outros)partes[partes.length-1]=`${t.outros} (${new Set(r.map(x=>cam(x,ult))).size})`;
  const s={linhas:r,titulo:partes.join(' › ')||t.total,sub:ctx.sub(colSel||ctx.escopo)+(z&&S.length>1?` · ${t.apenas} ${z.nome}`:''),prof:outros?ult:k.d+1,porColuna:!colSel};
  if(dep.aoSelecionar)dep.aoSelecionar(s);else if(dep.gaveta)dep.gaveta.abrir(s)}
 const alvo=e=>{const f=e.target.closest('path.f'),n=e.target.closest('g.nd');if(f)clicar(JSON.parse(f.dataset.k),false);else if(n)clicar(JSON.parse(n.dataset.n),true)};
 svg.addEventListener('click',alvo);svg.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();alvo(e)}});

 /* partículas: pontos brancos que percorrem a mesma curva de Bézier da fita; quantidade proporcional à largura, com teto global */
 function animar(){cancelAnimationFrame(quadro);const g=svg.querySelector('.pt');if(!g||RM||!o.particulas||!visivel||document.hidden)return;
  const q=fluxos.map(b=>Math.max(12,Math.min(240,Math.round(b.h/.275)))),fator=Math.min(1,4000/q.reduce((a,b)=>a+b,0)),P=[],OP=[.45,.65,.85];
  fluxos.forEach((b,i)=>{for(let j=0;j<Math.max(6,q[i]*fator);j++)P.push({b,t:Math.random(),o:.06+.88*Math.random(),v:.05+.09*Math.random(),r:.45+.6*Math.random(),g:Math.random()*3|0})});
  g.innerHTML=OP.map(a=>`<path fill="#fff" fill-opacity="${a}"/>`).join('');const H=[...g.children],bz=(a,b,c,d,u)=>{const w=1-u;return w*w*w*a+3*w*w*u*b+3*w*u*u*c+u*u*u*d};let antes=performance.now();
  const passo=agora=>{const dt=Math.min(.05,(agora-antes)/1000);antes=agora;const D=[[],[],[]];
   P.forEach(k=>{k.t+=k.v*dt;if(k.t>1){k.t-=1;k.o=.06+.88*Math.random()}const b=k.b,M=(b.x0+b.x1)/2,x=bz(b.x0,M,M,b.x1,k.t),y=bz(b.y0,b.y0,b.y1,b.y1,k.t)+k.o*b.h,r=k.r;D[k.g].push(`M${(x-r).toFixed(1)} ${y.toFixed(1)}a${r} ${r} 0 1 0 ${2*r} 0a${r} ${r} 0 1 0 ${-2*r} 0`)});
   H.forEach((h,i)=>h.setAttribute('d',D[i].join('')));quadro=requestAnimationFrame(passo)};
  quadro=requestAnimationFrame(passo)}
 document.addEventListener('visibilitychange',animar);
 if(window.IntersectionObserver)new IntersectionObserver(e=>{const v=e[e.length-1].isIntersecting;if(v!==visivel){visivel=v;animar()}}).observe(svg);
 desenhar();
 return {el,atualizar:l=>{linhas=l;desenhar()},focar:n=>{foco=n;desenhar()}}};
})(window.KitDash);
