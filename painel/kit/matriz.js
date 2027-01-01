/* KitDash · matriz de cartões v1.0 (depende de nucleo.js)
   KitDash.Matriz(el, ctx, {gaveta}) -> {atualizar(linhas), el} */
(function(K){
K.Matriz=(el,ctx,dep)=>{
 const {cfg,t,S,V,N,C,fmt,pct}=ctx,esc=K.esc,o=Object.assign({colunas:5,opcoesColunas:[4,5,6,8],abertos:[]},cfg.matriz||{}),SEP='\u0001';
 const nCols=new Set(ctx.dados.map(x=>x[C])).size,abertos=new Set(o.abertos.map(a=>[].concat(a).join(SEP)));let linhas=ctx.dados,qtd=o.colunas,resto=new Set();
 el.classList.add('kd');
 el.innerHTML=`<div class="kd-topo"><div>${o.titulo?`<h2>${esc(o.titulo)}</h2>`:''}<div class="kd-note">${esc(o.nota||t.dicaMatriz)}</div></div><div class="kd-flt"><label>${t.colunas}<select>${[...new Set([...o.opcoesColunas,qtd])].sort((a,b)=>a-b).map(n=>`<option${n===qtd?' selected':''}>${n}</option>`).join('')}</select></label></div></div>`+
  (S.length>1?`<div class="kd-leg">${S.map(s=>`<span><i class="kd-dot" style="background:${s.cor}"></i>${esc(s.nome)}</span>`).join('')}</div>`:'')+`<div class="kd-mx"><div class="kd-grid"></div></div>`;
 const grid=el.querySelector('.kd-grid');
 el.querySelector('select').addEventListener('change',e=>{qtd=+e.target.value;dep.gaveta&&dep.gaveta.fechar();desenhar()});
 const barra=s=>{const T=s.reduce((a,b)=>a+b,0);if(S.length<2||T<=0)return '';const p=s.map(v=>Math.max(0,100*v/T));
  return `<div class="kd-sb" title="${S.map((z,i)=>`${esc(z.rotulo)} ${p[i].toFixed(0)}%`).join(' | ')}">${p.map((w,i)=>`<div style="width:${w}%;background:${S[i].cor}">${w>=22?`${esc(S[i].rotulo)} ${w.toFixed(0)}%`:''}</div>`).join('')}</div>`};
 function desenhar(){
  const foco=document.activeElement&&grid.contains(document.activeElement)?document.activeElement.dataset.f:null;
  /* Uma única passada monta todos os subtotais: caminho de níveis x coluna x série. */
  const cubo=new Map(),z=()=>S.map(()=>0),filhos=new Map();
  const cel=(cam,c)=>{const k=cam+'\u0002'+c;let r=cubo.get(k);if(!r)cubo.set(k,r=z());return r};
  const co=ctx.por(linhas,C),top=co.slice(0,qtd).map(x=>x[0]);resto=new Set(co.slice(qtd).map(x=>x[0]));
  linhas.forEach(x=>{const i=ctx.si(x),v=x[V],c=resto.has(x[C])?'\u0003':x[C];let cam='';
   for(let d=0;d<=N.length;d++){if(d){const pai=cam;cam=d===1?String(x[N[0]]):cam+SEP+x[N[d-1]];let f=filhos.get(pai);if(!f)filhos.set(pai,f=new Map());f.set(cam,(f.get(cam)||0)+v)}cel(cam,'')[i]+=v;cel(cam,c)[i]+=v}});
  const cols=[{k:'',l:`${ctx.escopo} · ${t.subtotal}`},...top.map(c=>({k:c,l:c})),...(resto.size?[{k:'\u0003',l:`${t.outros} (${resto.size})`}]:[])],G=cel('','').reduce((a,b)=>a+b,0);
  const cartao=(cam,c,cls,cor,tot)=>{const s=cubo.get(cam+'\u0002'+c.k)||z(),T=s.reduce((a,b)=>a+b,0),nada=s.every(v=>v===0),nome=[...(cam?cam.split(SEP):[t.total]),c.l].join(', ');
   return `<div class="kd-card ${cls}${nada?' zero':''}" style="--c:${cor}" ${nada?'':`tabindex="0" role="button" aria-label="${esc(nome)}: ${fmt(T)}"`} data-p="${esc(cam)}" data-c="${esc(c.k)}"><div class="t">${fmt(T)}</div><div class="p">${pct(T,G)} ${tot?t.doTotal:esc(cfg.escopoDe||t.de+' '+ctx.escopo)}</div>${S.length>1?`<div class="o">${ctx.txSerie(s)}</div>`:''}${barra(s)}</div>`};
  let h=`<div class="kd-hd p">${esc(cfg.niveis[0].rotulo)}</div>`+cols.map((c,i)=>`<div class="kd-hd${i?'':' s'}">${esc(c.l)}</div>`).join('');
  const ramo=(pai,d,cor)=>{let f=[...(filhos.get(pai)||[])];if(d===0)f.sort((a,b)=>ctx.ordem.indexOf(a[0])-ctx.ordem.indexOf(b[0]));else f.sort((a,b)=>b[1]-a[1]);
   f.forEach(([cam])=>{const nome=cam.split(SEP).pop(),cc=d?cor:ctx.cor(nome),ab=abertos.has(cam),tem=d<N.length-1,cls='kd-fam'+(d?' sub':''),dentro=`${d?'':'<i></i>'}<span>${esc(nome)}</span>`;
    h+=tem?`<button type="button" class="${cls}" style="--c:${cc};--d:${d}" data-f="${esc(cam)}" aria-expanded="${ab}">${dentro}<span class="car">${ab?'▾':'▸'} ${esc(cfg.niveis[d+1].curto||cfg.niveis[d+1].rotulo)}</span></button>`:`<div class="${cls}" style="--c:${cc};--d:${d}">${dentro}</div>`;
    cols.forEach((c,j)=>h+=cartao(cam,c,d?'sub'+(d>1?' d2':''):j?'':'st',cc));
    if(ab&&tem)ramo(cam,d+1,cc)})};
  ramo('',0);
  h+=`<div class="kd-tl">${t.total}</div>`+cols.map(c=>cartao('',c,'tt','var(--kd-blue)',1)).join('');
  grid.style.gridTemplateColumns=`230px repeat(${cols.length},minmax(128px,1fr))`;grid.style.minWidth=230+cols.length*135+'px';grid.innerHTML=h;
  if(foco!=null)[...grid.querySelectorAll('[data-f]')].filter(e=>e.dataset.f===foco).forEach(e=>e.focus({preventScroll:true}))}
 function detalhe(e){const cam=e.dataset.p?e.dataset.p.split(SEP):[],c=e.dataset.c;
  grid.querySelectorAll('.sel').forEach(x=>x.classList.remove('sel'));e.classList.add('sel');
  const r=linhas.filter(x=>cam.every((v,i)=>String(x[N[i]])===v)&&(c===''||(c==='\u0003'?resto.has(x[C]):String(x[C])===c)));
  const sel={linhas:r,titulo:cam.join(' › ')||t.total,sub:ctx.sub(c===''?ctx.escopo:c==='\u0003'?`${t.outros} (${[...resto].join(', ')})`:c),prof:cam.length,porColuna:c===''||c==='\u0003',aoFechar:()=>e.classList.remove('sel')};
  if(dep.aoSelecionar)dep.aoSelecionar(sel);else if(dep.gaveta)dep.gaveta.abrir(sel)}
 grid.addEventListener('click',e=>{const f=e.target.closest('[data-f]'),k=e.target.closest('.kd-card:not(.zero)');if(f){const c=f.dataset.f;abertos.has(c)?abertos.delete(c):abertos.add(c);f.focus({preventScroll:true});desenhar()}else if(k)detalhe(k)});
 grid.addEventListener('keydown',e=>{const k=e.target.closest('.kd-card:not(.zero)');if(k&&(e.key==='Enter'||e.key===' ')){e.preventDefault();detalhe(k)}});
 desenhar();
 return {el,atualizar:l=>{linhas=l;desenhar()}}};
})(window.KitDash);
