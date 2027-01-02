/* KitDash · núcleo v1.0
   Contexto (dados validados, cores, formatos, textos) + gaveta de detalhes.
   É o mesmo arquivo nas skills grafico-fitas e matriz-de-cartoes: inclua UMA vez por página. */
(function(G){
if(G.KitDash)return;
const K=G.KitDash={versao:'1.0'};
const TXT={
pt:{total:'Total',outros:'Outros',vazio:'(sem classificação)',de:'de',doTotal:'do total',daSel:'da seleção',combinado:'Total combinado',vs:'vs',compart:'em comum',ambos:'AMBOS',varios:'2+',
 top:'Maiores',semValor:'Sem valor nesta seleção',exportar:'Exportar CSV',fechar:'✕ Fechar',por:'Por',emComum:'em comum',presentes:'presentes em mais de uma série',
 pz:'Concentração (Pareto 80/20)',pzs:(n,t,e)=>`top ${n} de ${t} ${e} · barras coloridas pela classe ABC · linha = % acumulado`,ate80:'para chegar a 80%',base:'% da base',cobre:'Valor coberto (classe A)',classeAc:'Classe A em comum',
 linha80:'80% do valor',ca:'A · primeiros 80%',cb:'B · 80 a 95%',cc:'C · últimos 5%',ataque:'Lista de ataque',classe:'classe',acum:'Acumulado',principal:'Principal',origem:'na taxonomia de origem',
 linhas:'linhas',todos:'Todos',detalhe:'Detalhe',agrupar:p=>`Agrupar < ${p}%`,mostrarTudo:'Mostrar tudo',limparFoco:'Limpar foco',foco:'Foco',
 negativos:v=>`${v} em fluxos negativos fora das fitas`,colunas:'Colunas',subtotal:'subtotal',expandir:'expandir',recolher:'recolher',
 dicaFitas:'A largura da fita é proporcional ao valor · a cor da série segue de ponta a ponta · clique num bloco do meio para focar · clique numa fita ou bloco final para ver o detalhe',
 dicaMatriz:'Clique no nome para abrir o nível seguinte · clique num cartão para ver o detalhe',apenas:'somente'},
en:{total:'Total',outros:'Other',vazio:'(unclassified)',de:'of',doTotal:'of total',daSel:'of selection',combinado:'Combined total',vs:'vs',compart:'shared',ambos:'BOTH',varios:'2+',
 top:'Top',semValor:'No value for this selection',exportar:'Export CSV',fechar:'✕ Close',por:'By',emComum:'shared',presentes:'present in more than one series',
 pz:'Concentration (Pareto 80/20)',pzs:(n,t,e)=>`top ${n} of ${t} ${e} · bars coloured by ABC class · line = cumulative %`,ate80:'to reach 80%',base:'% of base',cobre:'Value covered (class A)',classeAc:'Class A shared',
 linha80:'80% of value',ca:'A · first 80%',cb:'B · 80 to 95%',cc:'C · last 5%',ataque:'Attack list',classe:'class',acum:'Cumulative',principal:'Main',origem:'in source taxonomy',
 linhas:'rows',todos:'All',detalhe:'Detail',agrupar:p=>`Group < ${p}%`,mostrarTudo:'Show all',limparFoco:'Reset focus',foco:'Focused',
 negativos:v=>`${v} in negative flows left out of the ribbons`,colunas:'Columns',subtotal:'subtotal',expandir:'expand',recolher:'collapse',
 dicaFitas:'Ribbon width is proportional to value · ribbons keep the series colour end to end · click a middle block to focus · click a ribbon or final block for detail',
 dicaMatriz:'Click a name to open the next level · click a card for detail',apenas:'only'}};
const esc=K.esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const cortar=K.cortar=(s,n)=>(s=String(s)).length>n?s.slice(0,n-1)+'…':s;
K.PALETA=['#1554ca','#e26e22','#0b7455','#7d54c7','#b0306a','#0e7c9b','#9a6a00','#4b5b8f','#a33a2c','#4f7a28'];

/* {dims:{campo:[valores]},campos:[...],valor:'v',f:[[i,i,...,v]]} -> [{campo:valor,...,v}] */
K.decodificar=R=>R.f.map(r=>{const o={};R.campos.forEach((c,i)=>o[c]=R.dims[c][r[i]]);o[R.valor]=r[R.campos.length];return o});

/* Valida a configuração contra os dados. Falha alto: linha que não casa com nenhuma série sumiria dos totais. */
K.contexto=(cfg,brutos)=>{
 const t=Object.assign({},TXT[cfg.idioma||'pt'],cfg.textos||{}),pt=(cfg.idioma||'pt')==='pt',V=cfg.valor||'v';
 if(!brutos||!brutos.length)throw Error('KitDash: nenhum dado recebido');
 if(!cfg.niveis||!cfg.niveis.length)throw Error('KitDash: informe ao menos um item em "niveis"');
 if(!cfg.coluna)throw Error('KitDash: informe "coluna"');if(!cfg.entidade)throw Error('KitDash: informe "entidade"');
 const campos=[cfg.series&&cfg.series.campo,...cfg.niveis.map(n=>n.campo),cfg.coluna.campo,cfg.entidade.campo,cfg.entidade.alternativa&&cfg.entidade.alternativa.campo,cfg.origem&&cfg.origem.campo].filter(Boolean);
 campos.concat(V).forEach(c=>{if(!brutos.some(x=>x[c]!==undefined))throw Error(`KitDash: campo "${c}" não existe nos dados`)});
 const dados=brutos.map((x,i)=>{const o=Object.assign({},x);campos.forEach(c=>{if(o[c]==null||o[c]==='')o[c]=t.vazio});o[V]=Number(o[V]);if(!isFinite(o[V]))throw Error(`KitDash: valor inválido na linha ${i+1}`);return o});
 const S=cfg.series?cfg.series.itens.map((s,i)=>Object.assign({cor:['#1554ca','#6b7a8c','#0b7455','#e26e22'][i%4]},s)):[{valor:null,rotulo:cfg.escopo||t.total,cor:'#1554ca'}];
 S.forEach(s=>{s.corFita=s.corFita||s.cor;s.nome=s.nome||s.valor||s.rotulo});
 const im=new Map(S.map((s,i)=>[s.valor,i])),si=cfg.series?x=>im.get(x[cfg.series.campo]):()=>0;
 const fora=new Set(dados.filter(x=>si(x)===undefined).map(x=>x[cfg.series.campo]));
 if(fora.size)throw Error('KitDash: valores sem série configurada: '+[...fora].join(', '));
 const ctx={cfg,t,V,S,si,dados,N:cfg.niveis.map(n=>n.campo),C:cfg.coluna.campo,E:cfg.entidade.campo,escopo:cfg.escopo||t.total,periodo:cfg.periodo||''};
 const dec=s=>pt?s.replace('.',','):s,m=cfg.moeda===undefined?'$':cfg.moeda;
 ctx.fmt=x=>{const a=Math.abs(x),s=x<0&&a>=.5?'-':'';return s+m+dec(a>=1e9?(a/1e9).toFixed(a>=1e10?1:2)+'B':a>=999.5e3?(a/1e6).toFixed(a>=1e8?0:1)+'M':a>=1e3?(a/1e3).toFixed(0)+'K':a.toFixed(0))};
 ctx.pct=(a,b)=>b?dec((100*a/b).toFixed(1))+'%':'n/d';
 ctx.soma=a=>a.reduce((s,x)=>s+x[V],0);
 ctx.por=(a,k)=>{const M=new Map();a.forEach(x=>M.set(x[k],(M.get(x[k])||0)+x[V]));return [...M].sort((p,q)=>q[1]-p[1])};
 ctx.serie=a=>{const r=S.map(()=>0);a.forEach(x=>r[si(x)]+=x[V]);return r};
 ctx.porSerie=(a,k)=>{const M=new Map();a.forEach(x=>{let o=M.get(x[k]);if(!o)M.set(x[k],o=S.map(()=>0));o[si(x)]+=x[V]});return [...M].map(([n,s])=>({n,s,t:s.reduce((p,q)=>p+q,0)})).sort((p,q)=>q.t-p.t)};
 ctx.txSerie=(s,sep)=>S.length<2?'':S.map((z,i)=>`${esc(z.rotulo)}: ${ctx.fmt(s[i])}`).join(sep||' | ');
 /* A ordem e a cor do 1º nível saem da base COMPLETA, para não mudarem quando alguém filtra. */
 ctx.ordem=ctx.por(dados,ctx.N[0]).map(x=>x[0]);const P=cfg.cores||K.PALETA;ctx.cor=n=>P[Math.max(0,ctx.ordem.indexOf(n))%P.length];
 ctx.sub=x=>[x,ctx.periodo].filter(Boolean).join(' · ');
 return ctx};

K.csv=(ctx,linhas,nome)=>{const c=ctx.cfg,pt=(c.idioma||'pt')==='pt',sep=pt?';':',';
 const H=c.exportar||[c.series&&[c.series.campo,c.series.rotulo||'Série'],...c.niveis.map(n=>[n.campo,n.rotulo]),c.origem&&[c.origem.campo,c.origem.rotulo],[c.coluna.campo,c.coluna.rotulo],[c.entidade.campo,c.entidade.rotulo],c.entidade.alternativa&&[c.entidade.alternativa.campo,c.entidade.alternativa.rotulo],[ctx.V,'Valor']].filter(Boolean);
 const q=v=>{v=String(v==null?'':v);if(/^[=+@]/.test(v))v="'"+v;return '"'+v.replace(/"/g,'""')+'"'};
 const L=[H.map(h=>q(h[1])).join(sep)].concat(linhas.map(x=>H.map(h=>h[0]===ctx.V?(pt?x[h[0]].toFixed(2).replace('.',','):x[h[0]].toFixed(2)):q(x[h[0]])).join(sep)));
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+L.join('\r\n')],{type:'text/csv;charset=utf-8'}));a.download=nome||'selecao.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};

/* Gaveta lateral. abrir({linhas,titulo,sub,prof,porColuna}); prof = quantos níveis a seleção já fixou. */
K.Gaveta=ctx=>{
 const {t,S,fmt,pct,soma,por,porSerie,serie,cfg}=ctx,o=Object.assign({top:10,pareto:true,barras:40},cfg.gaveta||{});
 const raiz=document.createElement('div');raiz.className='kd';
 raiz.innerHTML=`<div class="kd-ov"></div><aside class="kd-gav" role="dialog" aria-modal="true" tabindex="-1"><div class="kd-gh"><div><div class="s"></div><h2></h2></div><div class="a"><button type="button" class="kd-btn" data-a="csv">${t.exportar}</button><button type="button" class="kd-btn" data-a="x">${t.fechar}</button></div></div><div class="kd-gb"></div></aside>`;
 document.body.appendChild(raiz);
 const $=q=>raiz.querySelector(q),ov=$('.kd-ov'),gv=$('.kd-gav');let atual=[],volta=null,aoFechar=null;
 const entPl=cfg.entidade.plural||cfg.entidade.rotulo.toLowerCase();
 const legenda=()=>S.length<2?'':`<div class="kd-leg">${S.map(s=>`<span><i class="kd-dot" style="background:${s.cor}"></i>${esc(s.rotulo)}</span>`).join('')}</div>`;
 const barras=(r,k,rot,marcar)=>{const L=porSerie(r,k),mx=Math.max(1,...L.map(x=>Math.max(...x.s.map(Math.abs))));
  return `<h3>${t.por} ${esc(rot)}${S.length>1?' · '+S.map(s=>esc(s.rotulo)).join(' '+t.vs+' '):''}</h3>${legenda()}`+L.map(x=>`<div class="kd-lin"><span>${esc(x.n)}${marcar&&S.length>1&&x.s.filter(v=>v>0).length>1?`<span class="kd-tag">${S.length>2?t.varios:t.ambos}</span>`:''}</span><div class="b">${x.s.map((v,i)=>`<div style="width:${100*Math.max(0,v)/mx}%;background:${S[i].cor}"></div>`).join('')}</div><span class="v"><b>${fmt(x.t)}</b>${S.length>1?'<br>'+S.map((s,i)=>`${esc(s.rotulo)} ${fmt(x.s[i])}`).join(' · '):''}</span></div>`).join('')};
 const lista=(r,E,tot,cor,comum)=>{const L=por(r,E).slice(0,o.top);if(!L.length)return `<div class="kd-note">${t.semValor}</div>`;const mx=Math.abs(L[0][1])||1;
  return '<ul class="kd-sl">'+L.map(([n,v],i)=>`<li><span class="n">${i+1}</span><div>${esc(n)}${comum.has(n)?`<span class="kd-tag">${S.length>2?t.varios:t.ambos}</span>`:''}<div class="bar"><div style="width:${Math.min(100,100*Math.abs(v)/mx)}%;background:${cor}"></div></div></div><span class="v">${fmt(v)}</span><span class="s">${pct(v,tot)}</span></li>`).join('')+'</ul>'};
 function pareto(r,E,kPrinc){
  let L=porSerie(r,E).filter(x=>x.t>0);const T=L.reduce((s,x)=>s+x.t,0);if(!L.length||T<=0)return null;
  let c=0;L.forEach(x=>{const antes=c/T;c+=x.t;x.ac=c/T;x.cl=antes<.8?'A':antes<.95?'B':'C'}); /* o item que cruza os 80% ainda é A */
  const A=L.filter(x=>x.cl==='A'),AV=A.reduce((s,x)=>s+x.t,0),dois=x=>x.s.filter(v=>v>0).length>1;
  const n=Math.min(o.barras,L.length),Z=L.slice(0,n),W=1000,H=300,pl=78,pr=46,pt=14,pb=96,ch=H-pt-pb,bw=(W-pl-pr)/n,mx=Z[0].t*1.08,cor={A:'#1554ca',B:'#e26e22',C:'#b7c3d3'},y=v=>pt+ch-ch*v/mx,yp=p=>pt+ch-ch*p;
  let g='';for(let i=0;i<=5;i++){const v=mx*i/5;g+=`<line x1="${pl}" x2="${W-pr}" y1="${y(v)}" y2="${y(v)}" stroke="#eef1f5"/><text x="${pl-6}" y="${y(v)+3}" text-anchor="end">${fmt(v)}</text><text x="${W-pr+6}" y="${yp(i/5)+3}">${i*20}%</text>`}
  Z.forEach((x,i)=>{const w=Math.min(64,bw*.7),x0=pl+i*bw+(bw-w)/2;g+=`<rect class="bar" data-i="${i}" x="${x0}" y="${y(x.t)}" width="${w}" height="${pt+ch-y(x.t)}" fill="${cor[x.cl]}" rx="2"/><text transform="translate(${x0+w/2},${pt+ch+8}) rotate(-45)" text-anchor="end">${esc(cortar(x.n,18))}</text>`});
  g+=`<line x1="${pl}" x2="${W-pr}" y1="${yp(.8)}" y2="${yp(.8)}" stroke="#0b7455" stroke-dasharray="5 4"/><text x="${W-pr-4}" y="${yp(.8)+13}" text-anchor="end" style="fill:#0b7455;font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:3px">${t.linha80}</text>`;
  g+=`<polyline points="${Z.map((x,i)=>`${pl+i*bw+bw/2},${yp(x.ac)}`).join(' ')}" fill="none" stroke="#17365d" stroke-width="2"/>`+Z.map((x,i)=>`<circle cx="${pl+i*bw+bw/2}" cy="${yp(x.ac)}" r="3" fill="#17365d"/>`).join('');
  const html=`<div class="kd-pz"><h3>${t.pz}</h3><div class="kd-note" style="margin:0 0 8px">${t.pzs(n,L.length,esc(entPl))}</div>
  <div class="kd-pzk"><div><span>${esc(entPl)} ${t.ate80}</span><b>${A.length}</b></div><div><span>${t.base}</span><b>${pct(A.length,L.length)}</b></div><div><span>${t.cobre}</span><b>${fmt(AV)}</b></div>${S.length>1?`<div><span>${t.classeAc}</span><b>${A.filter(dois).length}</b></div>`:''}</div>
  <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Pareto">${g}</svg>
  <div class="kd-leg" style="margin:4px 0 0">${[['A',t.ca],['B',t.cb],['C',t.cc]].map(([k,l])=>`<span><i class="kd-dot" style="background:${cor[k]}"></i>${l}</span>`).join('')}</div>
  <div style="font-size:12px;font-weight:700;color:var(--kd-navy);margin-top:10px">${t.ataque} · ${A.length} ${esc(entPl)} = ${pct(AV,T)}</div>
  <div class="kd-chips">${A.slice(0,60).map(x=>`<span>${esc(x.n)}${dois(x)?` <b>· ${S.length>2?t.varios:t.ambos}</b>`:''}<i>${fmt(x.t)}</i></span>`).join('')}${A.length>60?`<span>+${A.length-60}</span>`:''}</div><div class="kd-tip"></div></div>`;
  const ligar=()=>{const pz=$('.kd-pz'),tt=pz.querySelector('.kd-tip');pz.querySelectorAll('rect.bar').forEach(b=>{b.addEventListener('mousemove',e=>{const x=Z[+b.dataset.i],R=pz.getBoundingClientRect(),pr=por(r.filter(z=>z[E]===x.n),kPrinc)[0];
   tt.innerHTML=`<b>${esc(x.n)}</b><br>${fmt(x.t)} · ${t.classe} ${x.cl}<br>${t.acum}: ${pct(x.ac,1)}${S.length>1?'<br>'+ctx.txSerie(x.s):''}<br>${t.principal}: ${esc(pr[0])}`;
   tt.style.display='block';let l=e.clientX-R.left+12;if(l>R.width-290)l=Math.max(4,e.clientX-R.left-290);tt.style.left=l+'px';tt.style.top=(e.clientY-R.top+12)+'px'});b.addEventListener('mouseleave',()=>tt.style.display='none')})};
  return {html,ligar}}
 function abrir(sel){
  const r=atual=sel.linhas,E=ctx.E,s=serie(r),T=s.reduce((a,b)=>a+b,0),conj=S.map((_,i)=>new Set(r.filter(x=>ctx.si(x)===i).map(x=>x[E])));
  const comum=new Set();conj.forEach((c,i)=>c.forEach(n=>{if(conj.some((d,j)=>j!==i&&d.has(n)))comum.add(n)}));
  $('.kd-gh .s').textContent=sel.sub||'';$('.kd-gh h2').textContent=sel.titulo||'';gv.setAttribute('aria-label',sel.titulo||'');
  const k=(a,b,c,cor)=>`<div class="kd-k"><span>${a}</span><b${cor?` style="color:${cor}"`:''}>${b}</b>${c?`<span>${c}</span>`:''}</div>`;
  let h='<div class="kd-kpis">'+k(S.length>1?t.combinado:t.total,fmt(T),`${r.length.toLocaleString()} ${t.linhas}`);
  if(S.length>1)S.forEach((z,i)=>h+=k(esc(z.nome),fmt(s[i]),`${pct(s[i],T)} ${t.daSel}`,z.cor));
  if(S.length===2)h+=k(`${esc(S[0].rotulo)} ${t.vs} ${esc(S[1].rotulo)}`,s[0]>0&&s[1]>0?((s[0]/s[1]-1)*100).toFixed(0)+'%':'n/d',`${comum.size} ${esc(entPl)} ${t.compart}`);
  else h+=k(esc(entPl),new Set(r.map(x=>x[E])).size.toLocaleString(),S.length>2?`${comum.size} ${t.compart}`:'');
  h+='</div>';
  if(S.length>1&&T>0)h+=`<div class="kd-mix">${S.map((z,i)=>s[i]>0?`<div style="width:${100*s[i]/T}%;background:${z.cor}">${esc(z.rotulo)} ${pct(s[i],T)}</div>`:'').join('')}</div>`;
  /* quebra: 2º nível por padrão; se a seleção já está nele, o próximo; esgotados os níveis, a coluna */
  const p=Math.max(Math.min(1,cfg.niveis.length-1),sel.prof||0),nv=cfg.niveis[p],nCol=new Set(r.map(x=>x[ctx.C])).size;
  if(nv)h+=barras(r,nv.campo,nv.rotulo);
  if((!nv||sel.porColuna)&&nCol>0)h+=barras(r,ctx.C,cfg.coluna.rotulo,true);
  h+=`<div class="kd-tops">${S.map((z,i)=>`<div><h3>${t.top} ${esc(entPl)}${S.length>1?' · '+esc(z.rotulo):''}</h3>${lista(r.filter(x=>ctx.si(x)===i),E,s[i],z.cor,comum)}</div>`).join('')}</div>`;
  const pz=o.pareto?pareto(r,E,(nv||cfg.niveis[cfg.niveis.length-1]).campo):null;if(pz)h+=pz.html;
  if(cfg.origem){const q=cfg.origem.serie===undefined?r:r.filter(x=>x[cfg.series.campo]===cfg.origem.serie),L=por(q,cfg.origem.campo).slice(0,8),tq=soma(q);
   if(L.length)h+=`<h3>${esc(cfg.origem.rotulo)} ${t.origem}</h3><ul class="kd-sl">${L.map(([n,v],i)=>`<li><span class="n">${i+1}</span><div>${esc(n)}</div><span class="v">${fmt(v)}</span><span class="s">${pct(v,tq)}</span></li>`).join('')}</ul>`}
  if(comum.size)h+=`<h3>${esc(entPl[0].toUpperCase()+entPl.slice(1))} ${t.emComum} (${t.presentes})</h3><ul class="kd-sl">${porSerie(r.filter(x=>comum.has(x[E])),E).slice(0,o.top).map((x,i)=>`<li><span class="n">${i+1}</span><div>${esc(x.n)}</div><span class="v">${fmt(x.t)}</span><span class="s">${esc(S[0].rotulo)} ${pct(x.s[0],x.t)}</span></li>`).join('')}</ul>`;
  $('.kd-gb').innerHTML=h;if(pz)pz.ligar();
  if(!gv.classList.contains('on'))volta=document.activeElement;aoFechar=sel.aoFechar||null;
  gv.classList.add('on');ov.classList.add('on');gv.scrollTop=0;gv.focus({preventScroll:true})}
 function fechar(){if(!gv.classList.contains('on'))return;gv.classList.remove('on');ov.classList.remove('on');if(aoFechar)aoFechar();aoFechar=null;if(volta&&volta.isConnected)volta.focus({preventScroll:true})}
 ov.addEventListener('click',fechar);$('[data-a=x]').addEventListener('click',fechar);$('[data-a=csv]').addEventListener('click',()=>K.csv(ctx,atual,'selecao_detalhe.csv'));
 document.addEventListener('keydown',e=>{if(e.key==='Escape')fechar()});
 return {abrir,fechar,el:raiz}};
})(window);
