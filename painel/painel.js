/* Painel executivo · desenha dados.json (gerado todo dia por motor/painel_executivo.py).
   As fitas e a matriz são os componentes do kit/, sem alteração. Valores em R$ mil. */
(async()=>{
'use strict';
const $=(q,e=document)=>e.querySelector(q),$$=(q,e=document)=>[...e.querySelectorAll(q)];
let D,MAPA;
try{
  [D,MAPA]=window.PAINEL?[PAINEL.dados,PAINEL.mapa]:await Promise.all(['dados.json','mapa.json'].map(u=>fetch(u,{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error(u);return r.json()})));
}catch(e){$('#carrega').textContent='Os números não carregaram. Tente atualizar a página daqui a alguns minutos.';return}
$('#carrega').remove();

/* ---------- utilidades ---------- */
const C=D.cadastro,P=C.produtos,CAT=C.categorias.map(c=>c[0]),CANAL=C.canais.map(c=>c==='D2C'?'Venda direta':c==='B2B'?'Empresas':c),CLI=C.clientes,F=D.fechamento,NAD='\u2212',NB='\u00a0';
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const soma=a=>a.reduce((x,y)=>x+y,0),n=(v,c=0)=>Math.abs(v).toLocaleString('pt-BR',{minimumFractionDigits:c,maximumFractionDigits:c});
const neg=(v,c,d)=>v<0&&+(Math.abs(v)/d).toFixed(c)>0?NAD:'';
const rs=(v,c)=>{const a=Math.abs(v);if(a<.5)return 'R$'+NB+'0';const [d,u,k]=a>=999500?[1e6,'bi',c??2]:a>=999.5?[1e3,'mi',c??(a<9995?1:0)]:[1,'mil',0];return neg(v,k,d)+'R$'+NB+n(a/d,k)+NB+u};
const mi=v=>neg(v,0,1e3)+n(v/1e3);                                             // R$ milhões, sem unidade
const pc=(a,b=1,c=1)=>b?neg(100*a/b,c,1)+n(100*a/b,c)+'%':'n/d';
const seta=(d,tx)=>Math.abs(d)<1e-9?`<span class="neutro">${tx}</span>`:`<span class="${d>0?'bom':'ruim'}">${d>0?'▲':'▼'}${NB}${tx}</span>`;
const pts=v=>Math.abs(v)<1.95?'ponto':'pontos';
const varp=(a,b,c=1)=>b?seta(+(100*(a/b-1)).toFixed(c),n(100*(a/b-1),c)+'%'):'<span class="neutro">sem comparação</span>';
const MES=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'],dt=s=>s.split('-').reverse().join('/');
const DEF={mb:'Margem bruta\nReceita líquida menos materiais e fábrica. Ainda não desconta frete nem garantia.',dcm:'DCM, margem de contribuição direta\nO que sobra da receita líquida depois de materiais, fábrica, frete e garantia.',
  ebit:'EBIT, resultado operacional\nDCM menos despesas administrativas, ociosidade de fábrica e perda de crédito. Antes de juros e imposto de renda.',receita:'Receita líquida\nO que foi faturado, menos impostos sobre vendas, incentivos e devoluções.',
  caixa:'Caixa e aplicações\nSaldo no último dia do período. O mínimo é a reserva que a tesouraria não quer furar.'};
const def=(k,t)=>`<button type="button" class="def" data-t="${esc(DEF[k])}">${t}</button>`;

/* não deixa "R$" e o número em linhas diferentes */
const tx=s=>String(s).replace(/R\$ /g,'R$'+NB).replace(/(\d) (milhões|milhão|mi|bi|mil|p\.p\.)(?![a-zà-ú])/g,'$1'+NB+'$2');

/* ---------- fotos e ícones ---------- */
const local=window.PAINEL&&PAINEL.fotos,urlFoto=(u,l,sku)=>local?(local[sku]||''):u.replace(/\/ids\/(\d+)(-\d+-\d+)?\//,(m,i)=>`/ids/${i}-${l}-${l}/`);
/* recorta o produto da foto quadrada da loja. A: largura/altura da caixa. f: fração da caixa que ele ocupa */
const foto=(i,A,l,f=1)=>{const p=P[i];if(!p||!p[5])return `<span class="foto sem">${p?esc(p[0]):''}</span>`;
  const [sku,nome,m,,,u,x0,y0,x1,y1]=p,w=x1-x0,h=y1-y0,larg=w/h*f>A;
  return `<span class="foto" style="aspect-ratio:${w.toFixed(4)}/${h.toFixed(4)};${larg?'width:96%':`height:${(100*f).toFixed(1)}%`}"><img decoding="async" alt="${esc(`${nome}, ${C.marcas[m]}`)}" src="${esc(urlFoto(u,l,sku))}" style="width:${(100/w).toFixed(2)}%;height:${(100/h).toFixed(2)}%;left:${(-100*x0/w).toFixed(2)}%;top:${(-100*y0/h).toFixed(2)}%" data-sku="${esc(sku)}"></span>`};
const sigla=s=>{const p=s.replace(/\(.*\)/,'').split(/[\s]+/).filter(x=>x.length>2);return (p.length>1?p[0][0]+p[1][0]:s.slice(0,2)).toUpperCase()};
const icone=(c,cls='')=>{const [nome,,dom]=CLI[c],u=window.PAINEL?(PAINEL.icones&&PAINEL.icones[nome]):dom&&`https://www.google.com/s2/favicons?domain=${encodeURIComponent(dom)}&sz=128`;
  return `<span class="ico ${cls}" title="${esc(nome)}">${u?`<img alt="" src="${esc(u)}" data-sigla="${esc(sigla(nome))}" loading="lazy" decoding="async">`:esc(sigla(nome))}</span>`};
/* marcas: logo e cor vêm de config/imagens.csv. Sem logo, aparece o nome */
const MARCA=C.marcas.map((m,i)=>{const [u,cor,w,h]=(C.marcas_img||[])[i]||[];return {nome:m,cor:cor||['#5f93e6','#17365d'][i]||'#8793a3',u:u&&(window.PAINEL?PAINEL.marcas&&PAINEL.marcas[m]:u),w,h}});
const logo=(u,nome,w,h)=>u?`<img class="mk${w/h>2.6?' pal':''}" alt="${esc(nome)}" src="${esc(u)}" width="${w}" height="${h}" data-nome="${esc(nome)}" decoding="async">`:`<b class="mk-n">${esc(nome)}</b>`,marca=i=>logo(MARCA[i].u,MARCA[i].nome,MARCA[i].w,MARCA[i].h);
/* companhia que inspirou a simulação: o logo nunca aparece sem "não oficial" ou "valores fictícios" ao lado */
const cia=(c=>c?logo(window.PAINEL?PAINEL.marcas&&PAINEL.marcas[c[0]]:c[1],c[0],c[2],c[3]):'')(C.companhia);
if(cia)$('#insp').innerHTML=`<span>Simulação não oficial,<br>inspirada na</span>${cia}`;
/* uma barra só, dividida entre as marcas: a parte de cada uma na ponta e o logo embaixo */
const divide=(s,rot='')=>{const T=soma(s),k=s.map((v,i)=>[v,i]).filter(x=>x[0]>0);if(!(T>0)||s.some(v=>v<0))return '';const q=s.map(v=>Math.round(100*v/T)),d=100-soma(q);q[s.indexOf(Math.max(...s))]+=d;
  return `<div class="dm"${rot?` data-t="${esc(`${rot}\n${k.map(([v,i])=>`${MARCA[i].nome}: ${rs(v)}, ${pc(v,T)}`).join('\n')}`)}"`:''}><div class="lb">${k.map(([v,i],j)=>`<b style="order:${j?2:0}">${q[i]<1?'&lt;1':q[i]>99&&k.length>1?'&gt;99':q[i]}%</b>`).join('')}<div class="bm">${k.map(([v,i])=>`<i style="flex:${(v/T).toFixed(4)};background:${MARCA[i].cor}"></i>`).join('')}</div></div><div class="lm">${k.map(x=>marca(x[1])).join('')}</div></div>`};
document.addEventListener('error',e=>{const g=e.target;if(g.tagName!=='IMG')return;
  if(g.dataset.nome){const b=document.createElement('b');b.className='mk-n';b.textContent=g.dataset.nome;g.replaceWith(b);return}
  if(g.dataset.sigla)g.parentNode.textContent=g.dataset.sigla;
  else if(g.dataset.sku){const s=g.parentNode;s.className='foto sem';s.removeAttribute('style');s.textContent=g.dataset.sku}},true);

/* ---------- dica ---------- */
const dica=$('.dica');
const mostra=e=>{const a=e.target.closest&&e.target.closest('[data-t]');if(!a){dica.classList.remove('on');return}
  const [t,...r]=a.dataset.t.split('\n');dica.innerHTML=`<b>${esc(t)}</b>${r.map(x=>'<br>'+esc(x)).join('')}`;
  const b=a.getBoundingClientRect(),x=e.clientX||b.left+b.width/2,y=e.clientY||b.top,w=dica.offsetWidth,h=dica.offsetHeight;
  dica.style.left=Math.max(8,Math.min(innerWidth-w-8,x-w/2))+'px';dica.style.top=(y-h-16<8?y+22:y-h-16)+'px';dica.classList.add('on')};
['pointermove','pointerdown','focusin'].forEach(k=>document.addEventListener(k,mostra,{passive:true}));
addEventListener('scroll',()=>dica.classList.remove('on'),{passive:true});
const seg=(el,fn)=>el.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;$$('button',el).forEach(x=>x.setAttribute('aria-pressed',x===b));fn(b.dataset.v)});

/* ---------- período ---------- */
let per=D.periodos[0],X=D.dados[per.id];
const ops=D.periodos.map(p=>`<option value="${p.id}">${p.rotulo}</option>`).join('');
$('#per').innerHTML=ops;$$('.per-dentro').forEach((d,i)=>d.innerHTML=`<label class="so-leitor" for="per${i}">Período</label><select class="sel" id="per${i}">${ops}</select>`);
const sels=[$('#per'),...$$('.per-dentro select')];
sels.forEach(s=>s.addEventListener('change',()=>{sels.forEach(o=>o.value=s.value);per=D.periodos.find(p=>p.id===s.value);X=D.dados[per.id];document.body.classList.add('quieto');variavel()}));
$('#ate').textContent=`Dados até ${dt(D.data_base)}`;

/* ---------- placar ---------- */
function placar(){const k=X.k,[r,m,e]=[k.receita,k.mb,k.ebit],cx=X.caixa,ant=per.antes,pp=(a,b)=>seta(+(100*(a-b)).toFixed(1),n(100*(a-b),1)+NB+pts(100*(a-b)));
  const q=(r_,v,s,d)=>`<div class="kpi"><div class="r">${r_}</div><div class="v">${v}${s?`<small>${s}</small>`:''}</div><div class="d">${d.filter(Boolean).join('<br>')}</div></div>`;
  $('#placar').innerHTML=
   q(def('receita','Receita líquida'),rs(r[0]),'',[`${varp(r[0],r[1])} contra o orçado`,r[2]!=null&&`${varp(r[0],r[2])} contra ${ant}`])+
   q(def('mb','Margem bruta'),rs(m[0]),pc(m[0],r[0]),[`${pp(m[0]/r[0],m[1]/r[1])} contra o orçado`,r[2]!=null&&`${pp(m[0]/r[0],m[2]/r[2])} contra ${ant}`])+
   q(def('ebit','Resultado operacional (EBIT)'),rs(e[0]),pc(e[0],r[0]),[`${seta(e[0]-e[1],rs(Math.abs(e[0]-e[1])))} contra o orçado`,r[2]!=null&&`${seta(e[0]-e[2],rs(Math.abs(e[0]-e[2])))} contra ${ant}`])+
   q(def('caixa','Caixa no fim do período'),rs(cx[0]),'',[`${seta(cx[0]-cx[2],rs(Math.abs(cx[0]-cx[2])))} ${cx[0]>=cx[2]?'acima':'abaixo'} do mínimo`,cx[1]!=null&&`${seta(cx[0]-cx[1],rs(Math.abs(cx[0]-cx[1])))} no período`])}

/* ---------- 1. prateleira ---------- */
const ALT={'Geladeira duplex':180,'Geladeira inverse':187,'Geladeira french door':185,'Geladeira 1 porta':165,Freezer:150,Frigobar:63,'Lavadora superior':106,'Lavadora frontal':85,Secadora:80,'Fogão de piso':95,'Fogão de embutir':80,
  'Lava-louças compacta':62,'Lava-louças de piso':85,'Micro-ondas de bancada':30,'Micro-ondas de embutir':38};
const lider=(f)=>{const v=new Map(),m=X.mx;m.p.forEach((p,i)=>{if(f(p))v.set(p,(v.get(p)||0)+m.r[i])});return [...v].sort((a,b)=>b[1]-a[1])[0]?.[0]};
function prateleira(){const T=X.k.receita[0];
  $('#prat').innerHTML=CAT.map((c,i)=>{const [r,m,d]=X.cat[i],l=lider(p=>P[p][3]===i),f=Math.pow((ALT[P[l]?.[4]]||28)/187,.55);
   return `<div class="vao" role="listitem" style="--i:${i}"><div class="palco">${foto(l,.66,i<3?600:400,f)}</div>
    <div class="trilho"><div class="etq" data-t="${esc(`${c}: DCM de ${pc(d,r)}\nDe cada R$ 100 vendidos, sobram ${n(100*d/r,1).replace(',0','')} reais depois de materiais, fábrica, frete e garantia.`)}"><span>DCM: ${d<0?'faltam':'sobram'}</span><b>R$ ${n(100*d/r)}</b><span>de <em>cada</em> R$ 100</span></div></div>
    <div class="cat"><h4>${esc(c)}</h4><p><b>${rs(r)}</b><br>${pc(r,T,r/T<.095?1:0)} da receita<br>Margem bruta <b>${pc(m,r)}</b></p></div></div>`}).join('')}

/* ---------- 1. marcas ---------- */
function marcas(){const M=X.marca,T=soma(M.map(x=>x[0])),k=M.map((x,i)=>i).filter(i=>M[i][0]>0),c=C.companhia;
  $('#marcas').innerHTML=`<div class="bm">${k.map(i=>`<i style="flex:${(M[i][0]/T).toFixed(4)};background:${MARCA[i].cor}"></i>`).join('')}</div>${k.map(i=>{const [r,m,d,or,,,a]=M[i];return `<div class="mc"><div class="lg">${marca(i)}</div><div><b class="v">${rs(r)}</b><p>${pc(r,T,0)} da receita<br>${varp(r,or)} contra o orçado${a?`<br>${varp(r,a)} contra ${per.antes}`:''}</p><p>Margem bruta <b>${pc(m,r)}</b><br>DCM <b>${pc(d,r)}</b></p></div></div>`}).join('')}`;
  $('#n-companhia').innerHTML=c?`${cia}<span>A ${esc(c[0])} é a dona das duas marcas e a inspiração desta simulação. <b>Os valores são fictícios, criados a partir de dados públicos: não são resultados da companhia.</b></span>`:''}

/* ---------- 1. de cada R$ 100 (ano fechado) ---------- */
function cem(){const L=F.cem,g=L.slice(0,-1),res=L[L.length-1][1],T=Math.max(100,soma(g.map(x=>x[1]))),CO=['#17365d','#3a5a85','#6482aa','#8fa7c6','#c3cfe0','#a8123a'];
  $('#t-cem').textContent=res<0?`De cada R$ 100 vendidos em ${F.ano}, gastamos R$ ${n(100-res,2)}`:`De cada R$ 100 vendidos em ${F.ano}, ficaram R$ ${n(res,2)}`;
  $('#p-cem').textContent=`Materiais levam ${n(g[0][1])} de cada 100 reais. Por isso o dólar e as commodities mandam tanto no resultado.`;
  $('#cem').innerHTML=`<div class="fx">${g.map(([t,v],i)=>`<div style="flex:${v} 1 0;background:${CO[i]}${i===4?';color:var(--tinta)':''}" data-t="${esc(`${t}\nR$ ${n(v,2)} de cada R$ 100 de receita líquida`)}">${v>4.5?n(v,1):''}</div>`).join('')}${res>0?`<div style="flex:${res} 1 0;background:var(--bom)" data-t="Resultado operacional">${res>4?n(res,1):''}</div>`:''}</div>
   <div class="marca esq" style="left:${100*100/T}%">R$ 100 de receita</div>
   <ul>${g.map(([t,v],i)=>`<li><i style="background:${CO[i]}"></i><span>${t}</span><b>${i===5?'<span class="ruim">▼</span> ':''}R$ ${n(v,1)}</b></li>`).join('')}<li><i style="background:${res<0?'none;border:1.5px solid var(--ruim)':'var(--bom)'}"></i><span>Resultado operacional</span><b class="${res<0?'ruim':'bom'}">${res<0?'▼ '+NAD:'▲ '}R$ ${n(res,1)}</b></li></ul>`}

/* ---------- 1. mapa ---------- */
let corM='m',catM=-1,ufS=null,regS=null;
$('#mapa-cat').innerHTML='<option value="-1">Todas as categorias</option>'+CAT.map((c,i)=>`<option value="${i}">${esc(c)}</option>`).join('');
$('#mapa-cat').addEventListener('change',e=>{catM=+e.target.value;mapa()});seg($('#mapa-cor'),v=>{corM=v;mapa()});
const som=(u,k)=>{const x=X.uf[u];return !x||!x[k]?0:catM<0?soma(x[k]):x[k][catM]};
const junta=L=>({r:soma(L.map(u=>som(u,'r'))),m:soma(L.map(u=>som(u,'m'))),d:soma(L.map(u=>som(u,'d'))),a:soma(L.map(u=>som(u,'a'))),o:catM<0&&L.every(u=>X.uf[u]&&X.uf[u].o!=null)?soma(L.map(u=>X.uf[u].o)):null});
const mistura=(t,a=[226,235,250],b=[21,84,202])=>`rgb(${a.map((x,i)=>Math.round(x+(b[i]-x)*t)).join()})`;
const UFS=Object.keys(C.ufs).filter(u=>MAPA.uf[u]);
function mapa(){const el=$('#mapa'),W=el.clientWidth||600,k=1000/W,T=soma(UFS.map(u=>som(u,'r'))),maxR=Math.max(...UFS.map(u=>som(u,'r'))),nm=corM==='m'?'Margem bruta':'DCM, depois de frete e garantia';
  const tx=u=>som(u,'r')?som(u,corM)/som(u,'r'):0,L=UFS.filter(u=>som(u,'r')/T>.004).map(tx).sort((a,b)=>a-b),lo=Math.floor(200*L[Math.floor(L.length*.04)])/200,hi=Math.ceil(200*L[Math.ceil(L.length*.96)-1])/200,t=u=>Math.max(0,Math.min(1,(tx(u)-lo)/(hi-lo||1)));
  const R=u=>Math.sqrt(som(u,'r')/maxR)*Math.min(70,42*k),fs=Math.max(13,W/46)*k,ord=[...UFS].sort((a,b)=>som(b,'r')-som(a,'r'));
  const fora={RN:[1,0],PB:[1,0],PE:[1,.15],AL:[1,.1],SE:[1,.35],ES:[1,0],RJ:[1,.5],SC:[1,.1],DF:[.9,-.75]};
  el.innerHTML=`<svg viewBox="-6 -6 1046 ${MAPA.altura+12}" role="group" aria-label="Mapa do Brasil: cor pela ${nm}, círculo pela receita">${UFS.map(u=>`<g class="alvo" tabindex="0" role="button" data-u="${u}" aria-label="${esc(C.ufs[u][0])}: receita ${rs(som(u,'r'))}, ${nm} ${pc(som(u,corM),som(u,'r'))}" data-t="${esc(`${C.ufs[u][0]}\nReceita ${rs(som(u,'r'))} (${pc(som(u,'r'),T)})\nMargem bruta ${pc(som(u,'m'),som(u,'r'))} · DCM ${pc(som(u,'d'),som(u,'r'))}`)}"><path class="uf${ufS===u||regS===C.ufs[u][1]?' sel':''}" d="${MAPA.uf[u].d}" fill="${som(u,'r')?mistura(t(u)):'#eef1f6'}"/></g>`).join('')}
   ${ord.map(u=>{const [x,y]=MAPA.uf[u].c,r=R(u);return `<circle cx="${x}" cy="${y}" r="${Math.max(r,2.4*k).toFixed(1)}"/>`}).join('')}
   ${ord.map(u=>{const [x,y]=MAPA.uf[u].c,r=R(u),de=r>=fs*.92,f=fora[u];if(de)return `<text x="${x}" y="${y+fs*.35}" font-size="${fs}" fill="#fff">${u}</text>`;
     return f?`<text x="${x+f[0]*(Math.max(r,3*k)+5*k)}" y="${y+fs*.35+f[1]*fs*1.3}" font-size="${fs}" fill="#17365d" style="text-anchor:start;paint-order:stroke" stroke="#fff" stroke-width="${3*k}">${u}</text>`:`<text x="${x}" y="${y+r+fs*1.02}" font-size="${fs}" fill="#17365d" style="paint-order:stroke" stroke="#ffffffb0" stroke-width="${2.4*k}">${u}</text>`}).join('')}</svg>`;
  $('#rampa').innerHTML=`<span>${corM==='m'?'Margem bruta':'DCM'}: ${pc(lo,1,1)}</span><i style="background:linear-gradient(90deg,${mistura(0)},${mistura(1)})"></i><span>${pc(hi,1,1)} ou mais</span><span class="dir">Círculo: receita</span>`;
  ficha();regioes()}
function ficha(){const T=junta(UFS),L=ufS?[ufS]:regS?UFS.filter(u=>C.ufs[u][1]===regS):UFS,s=junta(L),nome=ufS?C.ufs[ufS][0]:regS||'Brasil',x=ufS&&X.uf[ufS],dif=c=>{if(!s.r||!T.r)return 'sem venda no período';const v=100*(s[c]/s.r-T[c]/T.r);return seta(+v.toFixed(1),n(v,1)+NB+pts(v))+' contra o país'};let lp,lc;
  if(x){lp=x.p;lc=x.c}else{const v=new Map();UFS.filter(u=>L.includes(u)&&X.uf[u]).forEach(u=>v.set(X.uf[u].c,(v.get(X.uf[u].c)||0)+soma(X.uf[u].r)));lp=!regS?lider(p=>catM<0||P[p][3]===catM):null;
    if(!regS){const c=new Map();X.mx.c.forEach((z,i)=>c.set(z,(c.get(z)||0)+X.mx.r[i]));lc=[...c].filter(z=>!CLI[z[0]][0].startsWith('Demais')).sort((a,b)=>b[1]-a[1])[0][0]}}
  $('#ficha').innerHTML=`<div class="cabe"><h4>${esc(nome)}</h4><span>${esc(ufS?C.ufs[ufS][1]:regS?`${L.length} estados`:catM<0?'todas as categorias':CAT[catM])}</span></div>
   <div class="nums"><div><span>Receita</span><b>${rs(s.r)}</b><em>${s.r===T.r?'':pc(s.r,T.r)+' do país<br>'}${s.a?varp(s.r,s.a)+' contra '+per.antes:''}</em></div><div><span>Margem bruta</span><b>${pc(s.m,s.r)}</b><em>${nome==='Brasil'?'':dif('m')}</em></div><div><span>${def('dcm','DCM')}</span><b>${pc(s.d,s.r)}</b><em>${nome==='Brasil'?'depois de frete e garantia':dif('d')}</em></div></div>
   ${s.o?`<p style="font-size:14px;margin:-4px 0 12px;color:var(--t2)">${seta(s.r-s.o,rs(Math.abs(s.r-s.o)))} ${s.r<s.o?'abaixo':'acima'} do orçado de ${rs(s.o)}</p>`:''}
   ${lp!=null?`<div class="lider"><div><span class="mini">${foto(lp,.74,240)}</span><div><small>${catM<0||!ufS?'Produto nº 1':'Produto nº 1, todas as categorias'}</small>${esc(P[lp][1])} <b>${esc(P[lp][0])}</b></div></div><div>${icone(lc)}<div><small>Maior cliente</small>${esc(CLI[lc][0])}</div></div></div>`:''}`}
function regioes(){const T=junta(UFS),G=[...new Set(UFS.map(u=>C.ufs[u][1]))].map(g=>[g,junta(UFS.filter(u=>C.ufs[u][1]===g))]).sort((a,b)=>b[1].r-a[1].r),mx=f=>Math.max(...G.map(g=>f(g[1]))),mn=f=>Math.min(...G.map(g=>f(g[1]))),mb=s=>s.m/s.r,dc=s=>s.d/s.r,ck=(v,f)=>v===mx(f)?'<small class="neutro">maior</small> ':v===mn(f)?'<small class="neutro">menor</small> ':'';
  $('#regioes').innerHTML=`<table class="t"><thead><tr><th scope="col">Região</th><th scope="col">Receita</th><th scope="col">Parte</th><th scope="col">Margem bruta</th><th scope="col">DCM</th></tr></thead><tbody>${G.map(([g,s])=>`<tr${g===regS?' class="f"':''}><td><button type="button" data-g="${esc(g)}">${esc(g)}</button></td><td>${rs(s.r)}</td><td>${pc(s.r,T.r,0)}</td><td>${ck(mb(s),mb)}${pc(s.m,s.r)}</td><td>${ck(dc(s),dc)}${pc(s.d,s.r)}</td></tr>`).join('')}</tbody></table>`}
const tocaUf=e=>{const g=e.target.closest('g.alvo');if(!g)return;const u=g.dataset.u;regS=null;ufS=ufS===u?null:u;mapa();$(`#mapa g[data-u="${u}"]`).focus({preventScroll:true})};
$('#mapa').addEventListener('click',tocaUf);$('#mapa').addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tocaUf(e)}});
$('#regioes').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;ufS=null;regS=regS===b.dataset.g?null:b.dataset.g;mapa()});

/* ---------- 1. clientes ---------- */
let todos=false;
/* clientes do mesmo grupo econômico viram um cartão só */
const GR=(()=>{const m=new Map();CLI.forEach((c,i)=>{const k=c[3]||'#'+i;m.set(k,[...(m.get(k)||[]),i])});return [...m].map(([k,l])=>({nome:k[0]==='#'?CLI[l[0]][0]:k,l}))})();
function clientes(){const T=X.k.receita[0],L=GR.map(g=>{const l=[...g.l].sort((a,b)=>X.cli[b][0]-X.cli[a][0]);return [l,l.map(i=>X.cli[i]).reduce((a,b)=>a.map((x,i)=>x==null||b[i]==null?null:x+b[i])),g.nome]}).filter(x=>x[1][0]>0).sort((a,b)=>b[1][0]-a[1][0]),mx=L[0][1][0],Q=innerWidth<700?6:10,Z=todos?L:L.slice(0,Q);
  $('#clis').innerHTML=Z.map(([l,[r,m,d,,,a,o,sal,rj],nome])=>{const i=l[0];return `<div class="cli">${icone(i)}<div class="n">${esc(nome)}<small>${esc(CANAL[CLI[i][1]])}${l.length>1?` · ${l.map(j=>esc(CLI[j][0].replace(/ \(.*/,''))).join(' e ')}`:''}</small></div><div class="v">${rs(r)}<small>${pc(r,T)} da receita</small></div><div class="bar"><i style="width:${(100*r/mx).toFixed(1)}%"></i></div>
    <div class="x">${o||a?`<span class="rc">Receita ${[o?`${varp(r,o,0)} contra o orçado`:'',a?`${varp(r,a,0)} contra ${per.antes}`:''].filter(Boolean).join(' e ')}</span>`:''}<span>Margem bruta <b>${pc(m,r)}</b></span><span>DCM <b>${pc(d,r)}</b></span><span>A receber <b>${rs(sal)}</b></span>${rj>1000?`<span class="ruim">▼ ${rs(rj)} em recuperação judicial</span>`:''}</div></div>`}).join('');
  $('#mais-clis').textContent=todos?`Mostrar só os ${Q} maiores`:`Ver todos os grupos de clientes (${L.length})`}
$('#mais-clis').addEventListener('click',()=>{todos=!todos;clientes()});

/* ---------- 2. gráficos mensais ---------- */
const M=D.mensal;
function eixo(W,n_,pad,lab){const pas=W<480?3:2;return lab.map((m,i)=>{const [a,b]=m.split('-'),x=pad+(W-pad)*(i+.5)/n_;return ((b-1)%pas===0?`<text x="${x}" y="206" text-anchor="middle"${b==='01'?' class="f"':''}>${MES[b-1]}</text>`:'')+(b==='01'||(i===0&&!lab.slice(1,4).some(z=>z.slice(5)==='01'))?`<text x="${x}" y="222" text-anchor="middle" class="f">${a}</text>`:'')}).join('')}
function mensais(){const q=innerWidth<700?13:24,s=a=>a.slice(-q),ms=s(M.meses);
  {const el=$('#g-rec'),W=el.clientWidth,H=228,pad=66,r=s(M.receita),o=s(M.receita_orc),mx=Math.max(...r,...o)*1.1,y=v=>22+164*(1-v/mx),bw=(W-pad)/ms.length,ix=r.indexOf(Math.max(...r));
   el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" height="${H}" role="group" aria-label="Receita líquida por mês, realizado e orçado">${[500e3,1e6].filter(v=>v<mx).map(v=>`<line x1="${pad}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="#e7ebf1"/><text x="0" y="${y(v)+4}">${rs(v,0)}</text>`).join('')}
    ${ms.map((m,i)=>{const x=pad+bw*i,[a,b]=m.split('-'),w=Math.min(26,bw*.62),x0=x+(bw-w)/2,pa=M.parcial&&i===ms.length-1;return `<g class="col" tabindex="0" data-t="${esc(`${MES[b-1]}/${a}${pa?' (mês em andamento)':''}\nRealizado ${rs(r[i])}\nOrçado ${rs(o[i])}\n${r[i]<o[i]?'Abaixo':'Acima'} em ${rs(Math.abs(r[i]-o[i]))}`)}"><rect class="toque" x="${x}" y="10" width="${bw}" height="178"/><rect x="${x0}" y="${y(r[i])}" width="${w}" height="${186-y(r[i])}" rx="2.5" fill="var(--azul)"${pa?' opacity=".5"':''}/><rect x="${x0-2.5}" y="${y(o[i])}" width="${w+5}" height="${186-y(o[i])}" fill="none" stroke="var(--orc)" stroke-width="1.5" rx="2.5"/></g>`}).join('')}
    <line x1="${pad}" x2="${W}" y1="186.5" y2="186.5" stroke="var(--tinta)"/><text class="f" x="${Math.min(W-34,Math.max(34,pad+bw*(ix+.5)))}" y="${Math.min(y(r[ix]),y(o[ix]))-6}" text-anchor="middle">${rs(r[ix])}</text>${eixo(W,ms.length,pad,ms)}</svg>`}
  {const el=$('#g-dcm'),W=el.clientWidth,H=228,pad=34,a=s(M.dcm).map((v,i)=>v/s(M.receita)[i]),o=s(M.dcm_orc).map((v,i)=>v/s(M.receita_orc)[i]),lo=Math.floor(Math.min(...a,...o)*50-.2)/50,hi=Math.ceil(Math.max(...a,...o)*50+.2)/50,y=v=>14+172*(1-(v-lo)/(hi-lo)),bw=(W-pad)/ms.length,x=i=>pad+bw*(i+.5);
   let ar='';for(let i=0;i<a.length-1;i++){const d0=a[i]-o[i],d1=a[i+1]-o[i+1],P0=(A,B,c)=>`<path d="${A}${B}Z" fill="${c<0?'#a8123a':'#13693f'}" fill-opacity=".19"/>`;
     if(d0*d1>=0)ar+=P0(`M${x(i)},${y(a[i])}L${x(i+1)},${y(a[i+1])}`,`L${x(i+1)},${y(o[i+1])}L${x(i)},${y(o[i])}`,d0+d1);
     else{const t=d0/(d0-d1),xm=x(i)+bw*t,ym=y(a[i]+(a[i+1]-a[i])*t);ar+=P0(`M${x(i)},${y(a[i])}L${xm},${ym}`,`L${x(i)},${y(o[i])}`,d0)+P0(`M${x(i+1)},${y(a[i+1])}L${xm},${ym}`,`L${x(i+1)},${y(o[i+1])}`,d1)}}
   const pior=a.map((v,i)=>v-o[i]),ip=pior.indexOf(Math.min(...pior)),u=a.length-1,ln=L=>L.map((v,i)=>`${i?'L':'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
   el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" height="${H}" role="group" aria-label="DCM como parte da receita, por mês">${Array.from({length:Math.round((hi-lo)*50)+1},(_,i)=>lo+i/50).map(v=>`<line x1="${pad}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="#e7ebf1"/><text x="0" y="${y(v)+4}">${pc(v,1,0)}</text>`).join('')}${ar}
    <path d="${ln(o)}" fill="none" stroke="var(--orc)" stroke-width="2"/><path d="${ln(a)}" fill="none" stroke="var(--azul)" stroke-width="2.6" stroke-linejoin="round"/>
    ${[...new Set([ip,u])].map(i=>`<circle cx="${x(i)}" cy="${y(a[i])}" r="4.5" fill="var(--azul)" stroke="#fff" stroke-width="2"/><text class="f" x="${Math.min(x(i),W-17)}" y="${y(a[i])+(i===ip||a[i]<o[i]-.001?20:-11)}" text-anchor="middle" style="paint-order:stroke" stroke="#fff" stroke-width="4">${pc(a[i])}</text>`).join('')}
    ${ms.map((m,i)=>{const [A,b]=m.split('-');return `<g class="col" tabindex="0" data-t="${esc(`${MES[b-1]}/${A}\nDCM ${pc(a[i])} da receita\nOrçado ${pc(o[i])}`)}"><rect class="toque" x="${pad+bw*i}" y="6" width="${bw}" height="184"/></g>`}).join('')}${eixo(W,ms.length,pad,ms)}</svg>`}}
$('#p-dcm').textContent=tx(M.frase);
$('#tab-mes').innerHTML=`<thead><tr>${['Mês','Receita','Orçado','Margem bruta','DCM','DCM orçada','EBIT','Peças, mil'].map(t=>`<th scope="col">${t}</th>`).join('')}</tr></thead><tbody>${M.meses.map((m,i)=>`<tr><td>${MES[m.slice(5)-1]}/${m.slice(0,4)}</td><td>${mi(M.receita[i])}</td><td>${mi(M.receita_orc[i])}</td><td>${pc(M.mb[i],M.receita[i])}</td><td>${pc(M.dcm[i],M.receita[i])}</td><td>${pc(M.dcm_orc[i],M.receita_orc[i])}</td><td>${mi(M.ebit[i])}</td><td>${n(M.pecas[i]/1e3)}</td></tr>`).reverse().join('')}</tbody>`;

/* ---------- pontes ---------- */
function ponte(el,L,real){let ac=0;const B=L.map(([t,v],i)=>{const tot=i===0||i===L.length-1,a=tot?0:ac,b=tot?v:ac+v;ac=b;return {t,v,a,b,tot,i}}),lo=Math.min(0,...B.map(x=>Math.min(x.a,x.b))),hi=Math.max(0,...B.map(x=>Math.max(x.a,x.b))),amp=hi-lo,l0=lo<0?lo-amp*.04:0,um=v=>hi<9950?neg(v,1,1e3)+n(v/1e3,1):mi(v);
  /* com todos os passos longe do zero, corta a escala para a diferença aparecer */
  const perto=Math.min(...B.map(x=>Math.min(x.b,x.tot?x.b:x.a))),corta=lo===0&&perto>hi*.5,c0=corta?perto-(hi-perto)*.55:l0,tr=Math.max(160,(el.clientWidth||600)-(innerWidth<700?124:200)),c1=hi+(hi-c0)*72/(tr-72),q=v=>100*(Math.max(v,c0)-c0)/(c1-c0);
  el.innerHTML=B.map(x=>{const e=q(Math.min(x.a,x.b)),d=q(Math.max(x.a,x.b)),cor=x.tot?(x.i||real?'background:var(--azul)':'border:2px solid var(--orc)'):`background:var(--${x.v>=0?'bom':'ruim'})`,rot=Math.abs(x.v)<(hi<9950?50:500)?'0':x.tot?um(x.v):(x.v>=0?'▲ +':'▼ ')+um(x.v);
   return `<div class="l${x.tot?' t':''}">${esc(x.t)}</div><div class="c" data-t="${esc(`${x.t}\n${x.tot?'':x.v>0?'+':''}${rs(x.v,1)}`)}">${!corta&&lo<0?`<u style="left:${q(0)}%"></u>`:''}${x.i?`<s style="left:${q(x.tot?x.v:x.a)}%"></s>`:''}<i style="left:${e}%;width:max(3px,${d-e}%);${cor}"></i><b class="${x.tot?'':x.v>=0?'bom':'ruim'}" style="left:calc(${d}% + 8px)">${rot}</b></div>`}).join('')+(corta?'<div></div><div class="nota" style="margin-top:4px">A escala começa perto do menor valor para a diferença aparecer.</div>':'')}

/* ---------- 2. custo ---------- */
function custo(){const U=D.custo;$('#t-custo').textContent=`O que puxou o custo em ${D.ano}`;$('#p-custo').textContent=tx(U.frase);
  $('#custo').innerHTML=U.linhas.map(l=>{const a=l.serie,lo=Math.min(...a),hi=Math.max(...a),x=i=>110*i/(a.length-1),y=v=>32-28*(v-lo)/(hi-lo||1),k=a.length-12;
   return `<div><div><b>${l.n}</b><small>${l.var>0?'subiu':'caiu'} ${n(100*l.var,1)}% contra ${D.ano-1} · ${tx(l.nota)}</small></div><svg viewBox="0 0 110 36" aria-hidden="true"><rect x="${x(k-.5)}" y="0" width="${110-x(k-.5)}" height="36" fill="#f4f6fa"/><path d="${a.map((v,i)=>`${i?'L':'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('')}" fill="none" stroke="var(--azul)" stroke-width="2"/><circle cx="110" cy="${y(a[a.length-1])}" r="3.2" fill="var(--azul)"/></svg><div class="e"><b class="${l.efeito>=0?'bom':'ruim'}">${l.efeito>=0?'▲ +':'▼ '+NAD}${n(l.efeito)}</b><small>R$ mi contra<br>o orçado</small></div></div>`}).join('')}

/* ---------- 2. matriz de cartões (kit) ---------- */
let mxC='canal',mxV='r',gavM=null;
seg($('#mx-col'),v=>{mxC=v;matriz()});seg($('#mx-val'),v=>{mxV=v;matriz()});
const SEP='\u0001',OUT='\u0003';
function matriz(){const m=X.mx,el=$('#matriz'),T=mxV==='r'?'receita':'margem bruta';if(gavM)gavM.el.remove();el.className='';el.innerHTML='';
  const L=m.p.map((p,i)=>({marca:C.marcas[P[p][2]],categoria:CAT[P[p][3]],tipo:P[p][4],produto:`${P[p][0]} · ${P[p][1]}`,canal:CANAL[CLI[m.c[i]][1]],cliente:CLI[m.c[i]][0],r:m.r[i],m:m.m[i],d:m.d[i],i:m.i[i],b:m.b[i],a:m.a?m.a[i]:0,p,c:m.c[i]}));
  const canal=mxC==='canal',dT=mxV==='r'?'da receita':'do total',cfg={idioma:'pt',periodo:per.rotulo,escopo:'Brasil',escopoDe:dT,valor:mxV,cores:['#17365d'],series:{campo:'marca',rotulo:'Marca',itens:MARCA.map(x=>({valor:x.nome,rotulo:x.nome,cor:x.cor}))},
   niveis:[{campo:'categoria',rotulo:'Categoria'},{campo:'tipo',rotulo:'Tipo',curto:'tipos'},{campo:'produto',rotulo:'Produto',curto:'produtos'}],coluna:canal?{campo:'canal',rotulo:'Canal'}:{campo:'cliente',rotulo:'Cliente'},
   entidade:canal?{campo:'cliente',rotulo:'Cliente',plural:'clientes'}:{campo:'produto',rotulo:'Produto',plural:'produtos'},textos:(pl=>({subtotal:'total',doTotal:dT,ambos:'as duas marcas',pz:`Quantos ${pl} fazem 80% da ${T}`,pzs:()=>'Classe A: os que somam os primeiros 80%. Classe B: até 95%. Classe C: o resto. A linha mostra o acumulado.',base:`do total de ${pl}`,cobre:`${T[0].toUpperCase()+T.slice(1)} da classe A`,classeAc:'da classe A nas duas marcas',linha80:'80%',ca:'A: primeiros 80%',cb:'B: de 80% a 95%',cc:'C: últimos 5%',ataque:'Os que formam os 80%',presentes:'compram as duas marcas'}))(canal?'clientes':'produtos'),
   exportar:[['marca','Marca'],['categoria','Categoria'],['tipo','Tipo'],['produto','Produto'],['canal','Canal'],['cliente','Cliente'],[mxV,`${mxV==='r'?'Receita líquida':'Margem bruta'} (R$ mil, fictício)`]],
   matriz:{colunas:canal?6:5,opcoesColunas:canal?[6]:[5,8,12],abertos:[]}};
  const ctx=KitDash.contexto(cfg,L);ctx.fmt=v=>rs(v);gavM=KitDash.Gaveta(ctx);const abre=gavM.abrir;gavM.abrir=s=>{abre(s);extra(gavM.el,s,canal)};
  const g=KitDash.Matriz(el,ctx,{gaveta:gavM});el.classList.toggle('so1',canal);
  const lg=$('.kd-leg',el);if(lg)lg.outerHTML=`<p class="ler"><span class="bm">${MARCA.map(x=>`<i style="flex:1;background:${x.cor}"></i>`).join('')}</span><span><b>A barra na base de cada cartão</b> divide a ${T} entre ${MARCA.map((x,i)=>marca(i)).join(' e ')}</span></p>`;
  const grid=$('.kd-grid',el),ve=new MutationObserver(()=>decora(grid,L,canal));decora(grid,L,canal);ve.observe(grid,{childList:true});
  $('#n-matriz').textContent=`Contorno vermelho: DCM abaixo de 2%, vende sem ganhar. M. bruta é a margem bruta. A seta compara ${mxV==='r'?'a receita':'a margem bruta em reais'} com o orçado onde ele existe (categoria por canal)${mxV==='r'?`; nos outros cartões, com ${per.antes}`:''}. Toque no nome para abrir os produtos e no cartão para ver o detalhe.`}
/* DCM baixa: menos de 2%, pelo número que aparece na tela */
const baixa=(d,r)=>r>0&&+(100*d/r).toFixed(1)<2;
/* gaveta do kit em linguagem de negócio: orçado, quanto cada parte deixa e o valor na ponta da barra */
function extra(raiz,s,canal){const L=s.linhas,so=k=>soma(L.map(x=>x[k])),r=so('r'),a=so('a'),uni=c=>[...new Set(L.map(x=>x[c]))],cats=uni('categoria'),cans=uni('canal'),nm=mxV==='r'?'Receita':'Margem bruta',
   k=(a,b,c)=>`<div class="kd-k"><span>${a}</span><b>${b}</b><span>${c}</span></div>`,dcm=(d,r)=>baixa(d,r)?`<span class="ruim">${d<0?'negativa':'baixa'}: ${pc(d,r)}</span>`:pc(d,r),
   or=canal&&(s.prof||0)<2?orcado(s.prof?cats[0]:'',cans.length===1?cans[0]:''):null,ka=a?k(`Receita contra ${per.antes}`,varp(r,a),`era ${rs(a)}`):'',
   g=c=>{const m=new Map();L.forEach(x=>{const o=m.get(x[c])||{r:0,m:0,d:0};o.r+=x.r;o.m+=x.m;o.d+=x.d;m.set(x[c],o)});return [...m].filter(z=>z[1].r>0).sort((a,b)=>b[1].r-a[1].r)},
   bl=(t,c)=>{const l=g(c);return l.length<2?'':`<tr class="gr"><th scope="colgroup" colspan="4">${t}</th></tr>`+l.slice(0,6).map(([x,o])=>`<tr><td>${c==='marca'?marca(C.marcas.indexOf(x)):esc(x)}</td><td>${rs(o.r)}</td><td>${pc(o.m,o.r)}</td><td>${dcm(o.d,o.r)}</td></tr>`).join('')},
   corpo=bl('Por marca','marca')+(cats.length>1?bl('Por categoria','categoria'):uni('tipo').length>1?bl('Por tipo','tipo'):bl('Por produto','produto'))+bl('Por cliente','cliente');
  const q=$('.kd-kpis .kd-k:nth-child(4)',raiz);if(q)q.outerHTML=or?k(`${nm} contra o orçado`,varp(so(mxV),or),`orçado de ${rs(or)}`):ka||k('Orçado','n/d','só existe por categoria e canal');
  $$('.kd-kpis .kd-k b[style]',raiz).forEach(x=>x.removeAttribute('style'));
  $('.kd-mix',raiz)?.remove();$$('.kd-leg span',raiz).forEach(x=>{const i=C.marcas.indexOf(x.textContent.trim());if(i>=0)x.innerHTML=marca(i)});
  $$('.kd-tops h3',raiz).forEach((x,i)=>{if(MARCA[i])x.innerHTML=`${esc(x.textContent.split(' · ')[0])} ${marca(i)}`});
  $('.kd-kpis',raiz).insertAdjacentHTML('afterend',`${divide(MARCA.map((_,i)=>soma(L.filter(x=>P[x.p][2]===i).map(x=>x[mxV]))))}<div class="kd-kpis kpi2">${or?ka:''}${k('Margem bruta',pc(so('m'),r),rs(so('m')))}${k('DCM',dcm(so('d'),r),`${rs(so('d'))} depois de frete e garantia`)}${k('Verba comercial',pc(so('i'),so('b')),'da receita bruta')}</div>${corpo?`<h3>Quanto cada parte deixa</h3><div class="rol"><table class="t"><thead><tr><th scope="col"></th><th scope="col">Receita</th><th scope="col">Margem bruta</th><th scope="col">DCM</th></tr></thead><tbody>${corpo}</tbody></table></div>`:''}`);
  $$('.kd-lin',raiz).forEach(l=>{const v=$('.v',l),[t,p]=v.innerHTML.split('<br>');if(!p)return;const V=p.split(' · ');$$('.b>div',l).forEach((b,i)=>{if(parseFloat(b.style.width)<=0){b.remove();return}const w=parseFloat(b.style.width)/100,x=V[i].match(/^(.*?)\s(−?R\$.*)$/)||[0,'',V[i]];b.style.width='';b.style.flex=`0 0 calc((100% - var(--pt))*${w.toFixed(4)})`;const d=document.createElement('div');d.className='bl';b.replaceWith(d);d.append(b);d.insertAdjacentHTML('beforeend',`<em><s>${x[1]} </s>${x[2]}</em>`)});v.innerHTML=t});
  /* no celular o Pareto vira lista, com o nome inteiro e a linha dos 80% no lugar certo */
  const sv=$('.kd-pz svg',raiz);if(sv){const d=document.createElement('div');if(raiz.clientWidth>=700){d.className='rol';sv.replaceWith(d);d.append(sv);return}
   const V=g(canal?'cliente':'produto').map(([x,o])=>[x,o[mxV]]).filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]),T=soma(V.map(x=>x[1])),mx=V[0][1];let ac=0,cortou=false;
   let q=0,c80=V.length;for(const [i,x] of V.entries()){q+=x[1];if(q/T>=.8){c80=i+1;break}}const N=Math.min(V.length,Math.max(12,c80+1));$('.kd-pz .kd-note',raiz).textContent='Classe A: os que somam os primeiros 80%. Classe B: até 95%. Classe C: o resto.';
   d.className='par';d.innerHTML='<ol>'+V.slice(0,N).map(([x,v])=>{const antes=ac/T;ac+=v;const cl=antes<.8?'A':antes<.95?'B':'C',corte=!cortou&&ac/T>=.8;if(corte)cortou=true;return `<li><span>${esc(x)}</span><b>${rs(v)}</b><i class="c${cl}" style="width:${(100*v/mx).toFixed(1)}%"></i><em>${pc(ac,T,0)} somados</em></li>${corte?`<li class="corte">Até aqui, mais de 80% da ${mxV==='r'?'receita':'margem bruta'}</li>`:''}`}).join('')+'</ol>'+(V.length>N?`<p>Mais ${V.length-N}, que somam ${pc(T-soma(V.slice(0,N).map(x=>x[1])),T,0)}.</p>`:'');sv.replaceWith(d)}}
const passa=matchMedia('(hover:hover)').matches;
function decora(grid,L,canal){const cols=[...new Set($$('.kd-card',grid).map(c=>c.dataset.c))],vis=new Set(cols),cubo=new Map(),som_=(k,x)=>{let o=cubo.get(k);if(!o)cubo.set(k,o={r:0,m:0,d:0,a:0,s:MARCA.map(()=>0)});o.s[P[x.p][2]]+=x[mxV];o.r+=x.r;o.m+=x.m;o.d+=x.d;o.a+=x.a;return o},cmp=canal?'canal':'cliente',lid=new Map();
  L.forEach(x=>{const c=vis.has(x[cmp])?x[cmp]:OUT;let cam='';['','categoria','tipo','produto'].forEach((k,d)=>{if(d)cam=d===1?x[k]:cam+SEP+x[k];som_(cam+'|',x);som_(cam+'|'+c,x);if(d){let z=lid.get(cam);if(!z)lid.set(cam,z=new Map());z.set(x.p,(z.get(x.p)||0)+x.r)}})});
  grid.style.setProperty('--n',cols.length);
  const mxs={};$$('.kd-card:not(.st):not(.tt)',grid).forEach(c=>{const d=c.dataset.p.split(SEP).length,o=cubo.get(c.dataset.p+'|'+c.dataset.c);if(o&&c.dataset.c)mxs[d]=Math.max(mxs[d]||1,o[mxV])});
  $$('.kd-card:not(.zero)',grid).forEach(c=>{const cam=c.dataset.p,co=c.dataset.c,o=cubo.get(cam+'|'+co);if(!o)return;const ni=cam?cam.split(SEP).length:0;let dv='';
   if(co)c.style.setProperty('--f',Math.min(1,Math.sqrt(Math.max(0,o[mxV])/(mxs[ni]||1))).toFixed(2));
   if(baixa(o.d,o.r))c.classList.add('semganho');
   /* produto é de uma marca só: o logo vai ao lado do nome e o cartão fica sem barra */
   const sb=$('.kd-sb',c);if(sb){const h=ni<3?divide(o.s,passa?`${mxV==='r'?'Receita':'Margem bruta'} por marca`:''):'';if(h)sb.outerHTML=h;else sb.remove()}
   const tm=soma(o.s);if(tm>0)c.setAttribute('aria-label',`${c.getAttribute('aria-label')}. ${o.s.map((v,i)=>v>0?`${MARCA[i].nome} ${pc(v,tm,0)}`:'').filter(Boolean).join(', ')}`);
   const or=canal&&ni<2?orcado(cam,co):null,w=c.classList.contains('st')||c.classList.contains('tt'),f=(a,b,t)=>{const z=100*(a/b-1),c=Math.abs(z)<9.95?1:0;return `${w?`<b>${z>=0?'▲':'▼'}${NB}${n(z,c)}%</b>`:varp(a,b,c)} <span>vs ${t}</span>`};
   const an=/^\d{4}$/.test(per.antes)?per.antes:'ano ant.';if(or)dv=f(o[mxV],or,'orçado');else if(mxV==='r'&&o.a>0&&X.mx.a)dv=o.a<o.r/50?'<b>novo</b> <span>no período</span>':f(o.r,o.a,an);
   if(dv)$('.t',c).insertAdjacentHTML('afterend',`<div class="dv">${dv}</div>`);
   $('.p',c).insertAdjacentHTML('afterend',`<div class="mb"><span>M. bruta</span><b>${pc(o.m,o.r)}</b></div><div class="mb"><span>${baixa(o.d,o.r)?'DCM baixa':'DCM'}</span><b${baixa(o.d,o.r)?' class="ruim"':''}>${pc(o.d,o.r)}</b></div>`)});
  $$('.kd-fam',grid).forEach(f=>{const nome=f.querySelector('span:not(.car)'),cam=f.dataset.f!=null?f.dataset.f:f.nextElementSibling.dataset.p,z=lid.get(cam);if(!z)return;const l=[...z].sort((a,b)=>b[1]-a[1])[0][0];
   f.insertAdjacentHTML('afterbegin',`<span class="th">${foto(l,.77,240)}</span>`);nome.classList.add('tx');if(cam.split(SEP).length===3){const [s,d]=nome.textContent.split(' · ');nome.innerHTML=`${esc(s)}<small>${esc(d)}</small>${marca(P[l][2])}`}});
  $$('.kd-hd',grid).slice(1).forEach((h,j)=>{const c=cols[j];if(!c)return;const ids=canal?X.cli.map((v,i)=>[i,v[0]]).filter(([i,v])=>v>0&&CANAL[CLI[i][1]]===c&&!CLI[i][0].startsWith('Demais')).sort((a,b)=>b[1]-a[1]).slice(0,3).map(x=>x[0]):c===OUT?[]:[CLI.findIndex(x=>x[0]===c)];h.insertAdjacentHTML('afterbegin',`<div class="icos">${ids.map(i=>icone(i,'p')).join('')}</div>`)})}
function orcado(cam,co){const k=mxV==='r'?0:1,ci=co?[CANAL.indexOf(co)]:CANAL.map((_,i)=>i),li=cam?[CAT.indexOf(cam)]:CAT.map((_,i)=>i);return ci[0]<0?null:soma(li.flatMap(a=>ci.map(b=>X.orc_cc[a][b][k])))}

/* ---------- 3. quadro do ano ---------- */
function quadro(){const Q=F.quadro,R=Q[0];$('#t-quadro').textContent=`O ano de ${F.ano} em ${['','','','','','','','','oito','nove','dez','onze'][Q.length]||Q.length} linhas`;$('#n-quadro').textContent=F.nota_ir;
  const cel=(v,i,t)=>`<td>${mi(v)}${t==='m'?`<br><small class="neutro">${pc(v,R[i])}</small>`:''}</td>`;
  $('#quadro').innerHTML=`<thead><tr><th scope="col"></th><th scope="col">Real</th><th scope="col">Orçado</th><th scope="col">Diferença</th><th scope="col">${F.ano-1}</th></tr></thead><tbody>${Q.map(([t,a,b,c,k])=>`<tr${k?' class="f"':''}><td>${t==='DCM'?def('dcm',t):t==='EBIT'?def('ebit',t):t==='Margem bruta'?def('mb',t):t}</td>${cel(a,1,k)}${cel(b,2,k)}<td>${seta(a-b,n(Math.abs(a-b)/1e3))}</td>${cel(c,3,k)}</tr>`).join('')}</tbody>`}

/* ---------- 3. fitas do caixa (kit) ---------- */
let gavF=null;
const T4=['1º tri','2º tri','3º tri','4º tri'];$('#fitas-per').innerHTML=[`Ano de ${F.ano}`,...T4].map((t,i)=>`<button type="button" data-v="${i-1}" aria-pressed="${!i}">${t}</button>`).join('');seg($('#fitas-per'),v=>fitas(+v));
function fitas(q){const Z=F.fitas,v=a=>q<0?soma(a):a[q],cx=q<0?Z.saldo[0]-Z.saldo[4]:Z.saldo[q]-Z.saldo[q+1],ORI=i=>{const c=CANAL[CLI[i][1]];return c==='Empresas'||c==='Atacado'?'Empresas e atacado':c},OU='Outras entradas';
  const E=[...Z.entradas.map((a,i)=>[ORI(i),CLI[i][0],v(a)]),[OU,'Seguro de crédito',v(Z.seguro)],[OU,'Rendimento das aplicações',v(Z.rendimento)],...(cx>0?[[OU,'Caixa que já estava guardado',cx]]:[])].filter(e=>e[2]>0);
  const U=[...Z.saidas.map(([g,t,...a])=>[g,t,v(a)]),...(cx<0?[['Reforço do caixa','Dinheiro que ficou guardado',-cx]]:[])].filter(u=>u[2]>0),S=soma(U.map(u=>u[2]));
  const L=E.flatMap(([o,c,e])=>U.map(([g,t,u])=>({origem:o,pagador:c,grupo:g,linha:t,v:e*u/S}))),COR={'Varejo nacional':'#17365d','Varejo regional':'#1554ca','Venda direta':'#5f93e6',Marketplace:'#a9c3ee','Empresas e atacado':'#7c8896',[OU]:'#c0c8d2'};
  const el=$('#fitas');if(gavF)gavF.el.remove();el.className='kd-painel';el.innerHTML='';
  const ord=[...new Set(E.map(e=>e[0]))].sort((a,b)=>(a===OU)-(b===OU)||soma(E.filter(e=>e[0]===b).map(e=>e[2]))-soma(E.filter(e=>e[0]===a).map(e=>e[2])));
  const ctx=KitDash.contexto({idioma:'pt',periodo:q<0?`Ano de ${F.ano}`:`${T4[q]} de ${F.ano}`,escopo:'Caixa',valor:'v',cores:['#17365d'],series:{campo:'origem',rotulo:'De onde veio',itens:ord.map(o=>({valor:o,rotulo:o,cor:COR[o]}))},
   niveis:[{campo:'grupo',rotulo:'Para onde foi'},{campo:'linha',rotulo:'Em quê'}],coluna:{campo:'origem',rotulo:'De onde veio'},entidade:{campo:'pagador',rotulo:'Quem pagou',plural:'quem pagou'},
   exportar:[['origem','De onde veio'],['pagador','Quem pagou'],['grupo','Para onde foi'],['linha','Em quê'],['v','Valor rateado (R$ mil, fictício)']],fitas:{agrupar:0,opcoesAgrupar:[0],rotuloSerie:'De onde veio'},gaveta:{pareto:false,top:8}},L);
  ctx.fmt=x=>rs(x);gavF=KitDash.Gaveta(ctx);KitDash.Fitas(el,ctx,{gaveta:gavF})}

/* ---------- 3. dívida, fora do resultado e decisões ---------- */
function fecho(){const d=F.divida,liq=d.bruta-d.caixa,o=F.fora,mx=Math.max(d.bruta,d.caixa,d.risco_sacado),b=(t,v,st)=>`<div class="ln"><span>${t}</span><div><i style="width:${(64*v/mx).toFixed(1)}%;${st}"></i><b>${rs(v)}</b></div></div>`;
  const at=F.ebit_caixa;
  $('#t-ec').textContent=at[at.length-1][1]<0?`Por que o caixa caiu ${rs(-at[at.length-1][1])}`:`Por que o caixa subiu ${rs(at[at.length-1][1])}`;ponte($('#ponte-caixa'),at,true);
  $('#n-giro').textContent=F.giro.seguro>0?`O seguro de crédito não se repete todo ano. Sem ele, o caixa teria ${at[at.length-1][1]-F.giro.seguro<0?'caído':'subido'} ${rs(Math.abs(at[at.length-1][1]-F.giro.seguro))}.`:'';
  $('#t-div').textContent=Math.abs(liq)<5e4?'A dívida líquida é zero. O risco sacado, não.':`Dívida líquida de ${rs(liq)}, sem contar o risco sacado`;
  $('#p-div').textContent=`O banco paga o fornecedor e a empresa paga o banco em até ${d.prazo} dias. Não entra na dívida, mas custou ${rs(d.encargo)} no ano.`;
  $('#div').innerHTML=b('Dívida com bancos',d.bruta,'background:var(--tinta)')+b('Caixa',d.caixa,'background:var(--azul)')+b('Risco sacado',d.risco_sacado,'background:repeating-linear-gradient(-45deg,#17365d 0 6px,#5f7899 6px 10px)');
  $('#fora').innerHTML=o.descoberto>0?`<b><span class="ruim">▼ ${rs(o.descoberto)}</span> ainda fora do resultado</b><p>Dos ${rs(o.congelado)} presos na recuperação judicial do Grupo Casas Bahia (${o.partes.map(([c,v])=>`${esc(c.replace(/ \(.*/,''))}${NB}${mi(v)}`).join(' e ')}), só ${rs(o.provisao)} têm provisão. O resto depende do seguro${o.ate?`, previsto até ${o.ate}`:''}.</p><p class="fonte">O pedido de recuperação é fato público, de <a href="https://www.bloomberglinea.com.br/negocios/casas-bahia-protocola-recuperacao-judicial-apos-quatro-anos-de-alerta-do-mercado/" rel="noopener">16/08/2026 (Bloomberg Línea)</a>. Saldos, provisão e seguro são simulados.</p>`:'';$('#fora').hidden=!(o.descoberto>0);
  $('#t-dec').textContent=`${['','Uma decisão','Duas decisões','Três decisões'][F.decisoes.length]||'Decisões'} para ${F.ano+1}`;
  $('#decs').innerHTML=F.decisoes.map(x=>`<article class="dec"><div class="tr"><div class="etq"><b>${rs(x.v)}</b><span>${esc(x.rotulo)}</span></div></div><h4>${esc(tx(x.t))}</h4><p><b>A conta.</b> ${esc(tx(x.conta))}</p><p class="ap">${esc(tx(x.apoio))}</p><div class="qm"><div><span>Dono:</span> ${esc(x.dono)}</div><div><span>Até</span> ${x.prazo}</div></div></article>`).join('')}

/* saldo de caixa dia a dia contra o mínimo */
function saldo(){const S=F.saldo,a=S.dias,mn=F.divida.minimo/1e3,el=$('#g-saldo'),W=el.clientWidth,H=170,pad=44,[im,dia]=S.menor,lo=Math.min(mn,a[im])*.9,hi=Math.max(...a)*1.03,x=i=>pad+(W-pad-42)*i/(a.length-1),y=v=>10+124*(1-(v-lo)/(hi-lo)),bi=a.length>365,ini=[0,31,59+bi,90+bi,120+bi,151+bi,181+bi,212+bi,243+bi,273+bi,304+bi,334+bi,a.length],u=a.length-1,perto=a[im]<mn*1.05,ml=mn.toLocaleString('pt-BR');
  $('#p-saldo').textContent=`Saldo de caixa, dia a dia, em R$ milhões. ${S.aviso||''}`;$('#t-saldo').textContent=a[im]<mn?`O caixa furou o mínimo em ${dia}`:perto?`O caixa encostou no mínimo em ${dia}`:`O menor caixa do ano foi em ${dia}`;
  const rot=(i,dy)=>`<circle cx="${x(i)}" cy="${y(a[i])}" r="4.5" fill="var(--azul)" stroke="#fff" stroke-width="2"/><text class="f" x="${Math.min(x(i),W-18)}" y="${y(a[i])+dy}" text-anchor="middle" style="paint-order:stroke" stroke="#fff" stroke-width="4">${n(a[i])}</text>`;
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" height="${H}" role="group" aria-label="Saldo de caixa dia a dia em ${F.ano}"><line x1="${pad}" x2="${W}" y1="${y(mn)}" y2="${y(mn)}" stroke="var(--orc)" stroke-width="1.5" stroke-dasharray="5 4"/><text x="0" y="${y(mn)-3}">mínimo</text><text x="0" y="${y(mn)+12}">${ml}</text>
   <path d="${a.map((v,i)=>`${i?'L':'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('')}" fill="none" stroke="var(--azul)" stroke-width="2" stroke-linejoin="round"/>${rot(im,20)}<circle cx="${x(u)}" cy="${y(a[u])}" r="4.5" fill="var(--azul)" stroke="#fff" stroke-width="2"/><text class="f" x="${x(u)+8}" y="${y(a[u])+4}">${n(a[u])}</text>
   ${MES.map((m,k)=>{const d=a.slice(ini[k],ini[k+1]);return `<g class="col" tabindex="0" data-t="${esc(`${m}/${F.ano}\nFim do mês R$ ${n(d[d.length-1])} mi\nMenor saldo R$ ${n(Math.min(...d))} mi`)}"><rect class="toque" x="${x(ini[k])}" y="4" width="${x(ini[k+1]-1)-x(ini[k])}" height="138"/></g>${W>430||k%2===0?`<text x="${(x(ini[k])+x(ini[k+1]-1))/2}" y="158" text-anchor="middle">${m}</text>`:''}`}).join('')}</svg>`}

/* ---------- montagem ---------- */
function variavel(){const f=X.frases,k=X.k,qt=v=>v>=1e6?n(v/1e6,1)+NB+'milhões de':n(v/1e3)+NB+'mil',rep=X.cat[CAT.indexOf('Peças de reposição')]?.at(-1)||0,ms=Math.max(1,Math.round((new Date(per.ate)-new Date(per.de))/2.63e9));
  $('#f-negocio').textContent=tx(f.negocio);$('#r-negocio').textContent=`${per.rotulo} · ${qt(X.pecas[0]-rep)} produtos${rep?` e ${qt(rep)} peças de reposição`:''}${per.meses_cheios&&ms>1?`, ${n(X.pecas[0]/ms/1e3)} mil unidades por mês`:''} · ${P.length} itens no catálogo, ${GR.length} grupos de clientes, 26 estados e DF`;
  $('#f-marcas').textContent=tx(f.marcas||'');$('#f-mapa').textContent=tx(f.mapa);$('#f-clientes').textContent=tx(f.clientes);$('#f-performance').textContent=tx(f.performance);$('#f-matriz').textContent=tx(f.matriz);
  $('#r-performance').textContent=$('#r-placar').textContent=`${per.rotulo} · comparado com o orçado e com ${per.antes}`;
  $('#p-rec').textContent=`${per.rotulo}: ${rs(k.receita[0])}, ${rs(Math.abs(k.receita[0]-k.receita[1]))} ${k.receita[0]<k.receita[1]?'abaixo':'acima'} do orçado.`;
  const d=k.dcm[0]-k.dcm[1];$('#t-ponte').textContent=`O que ${d<0?'tirou':'somou'} ${rs(Math.abs(d))} ${d<0?'da':'à'} DCM`;
  placar();prateleira();marcas();mapa();clientes();ponte($('#ponte-dcm'),X.ponte);matriz()}
cem();custo();quadro();
$('#f-fech').textContent=tx(F.frase);$('#r-fech').textContent=`Ano fechado de ${F.ano} · este capítulo não muda com o período escolhido`;$('#f-caixa').textContent=tx(F.frase_caixa);
$('#t-ebit').textContent=tx(F.causa.titulo);$('#p-ebit').textContent=`Do EBIT orçado ao realizado, em R$ milhões. ${F.causa.nota}`;ponte($('#ponte-ebit'),F.ponte_ebit);$('#n-fitas').textContent=tx(F.fitas.nota);
$('#rod-base').textContent=`Base refeita todo dia. Dados até ${dt(D.data_base)}, ${D.validacao}.`;
variavel();mensais();fitas(-1);fecho();saldo();
let larg=innerWidth,tm;addEventListener('resize',()=>{if(innerWidth===larg)return;larg=innerWidth;clearTimeout(tm);tm=setTimeout(()=>{mapa();mensais();saldo()},150)});
if(window.IntersectionObserver){const L=$$('.nav a'),ob=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)L.forEach(a=>a.setAttribute('aria-current',a.hash==='#'+e.target.id))}),{rootMargin:'-30% 0px -65% 0px'});$$('.cap').forEach(s=>ob.observe(s))}
document.documentElement.dataset.pronto='1';
})();
