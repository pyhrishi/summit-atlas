/* ===================== Trekker features ===================== */
const byName=Object.fromEntries(P.map(p=>[p.n,p]));
const isTrek=d=>d.kind==='trek';
const flightH=d=>dBl(d)/750+.6;
const doorDays=d=>d.days+2*(flightH(d)<2.6?.5:1);
const weekendOK=d=>isTrek(d)&&doorDays(d)<=4.5;
function toast(t){let el=$('toast');if(!el){el=document.createElement('div');el.id='toast';el.className='toast';document.body.appendChild(el)}el.textContent=t;el.classList.add('on');clearTimeout(el._t);el._t=setTimeout(()=>el.classList.remove('on'),2600)}
function sheet(id,title,html,foot=''){let dlg=$(id);if(!dlg){dlg=document.createElement('dialog');dlg.className='sheet';dlg.id=id;document.body.appendChild(dlg);dlg.addEventListener('click',e=>{if(e.target===dlg||e.target.closest('[data-close]'))dlg.close()})}
 dlg.innerHTML=`<div class="sh"><h3>${esc(title)}</h3><button class="x" data-close aria-label="Close">${ic('x')}</button></div><div class="sb">${html}</div>${foot?`<div class="sf">${foot}</div>`:''}`;if(!dlg.open)dlg.showModal();dlg.scrollTop=0;return dlg}

/* ---------- 5 · season strip ---------- */
const SOUTH_MONSOON=d=>d.g==='Himalaya'&&!/Ladakh|Tibet|Mustang|Dolpo/.test(d.r+' '+d.n);
function seasonHTML(d){const m=d.mo||4095;return `<div class="season" role="img" aria-label="Season by month">${MON.map((mn,i)=>{const best=(m>>i)&1,mons=!best&&SOUTH_MONSOON(d)&&i>=5&&i<=8,snow=!best&&d.e>=4500&&(i<=1||i===11);return `<span class="${best?'b':mons?'mo':snow?'sn':''}"><i></i>${mn[0]}</span>`}).join('')}</div><div class="slg"><span><i class="b"></i>Best</span>${SOUTH_MONSOON(d)?'<span><i class="mo"></i>Monsoon</span>':''}${d.e>=4500?'<span><i class="sn"></i>Snowbound</span>':''}<span><i></i>Possible / off-season</span></div>`}

/* ---------- 1–3 · itinerary, elevation profile, altitude check ---------- */
function terrainProfile(d){const pts=d.pts;let segs=[],tot=0;for(let i=0;i<pts.length-1;i++){const l=gc0(pts[i],pts[i+1]);segs.push(l);tot+=l}if(!tot)return null;const N=60,out=[];
 for(let k=0;k<=N;k++){let t=k/N*tot,i=0;while(i<segs.length-1&&t>segs[i]){t-=segs[i];i++}const f=segs[i]?Math.min(1,t/segs[i]):0,la=pts[i][0]+(pts[i+1][0]-pts[i][0])*f,lo=pts[i][1]+(pts[i+1][1]-pts[i][1])*f;out.push([k/N,typeof topoH==='function'?topoH(lo,la):0])}
 const mx=Math.max(...out.map(o=>o[1]))||1;return out.map(([x,h])=>[x,h/mx*d.e*.97])}
function profileSVG(d,opts={}){const it=IT[d.n],W=640,H=opts.h||190,x0=40,y0=16,w=W-x0-14,h=H-y0-34;let pts,lbl=[];
 if(it){pts=[[0,it[0][1]]];it.forEach((s,i)=>{if(s[2])pts.push([i+.5,s[2]]);pts.push([i+1,s[1]])});lbl=it.map((s,i)=>[i+1,s[1]]);pts=pts.map(([x,y])=>[x/it.length,y])}
 else{pts=terrainProfile(d);if(!pts)return ''}
 const maxY=Math.max(d.e,...pts.map(p=>p[1]))+400,minY=Math.max(0,Math.min(...pts.map(p=>p[1]))-500),X=x=>x0+x*w,Y=y=>y0+h-(y-minY)/(maxY-minY)*h;
 const line='M'+pts.map(p=>X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1)).join('L'),area=line+`L${X(1)} ${Y(minY)}L${X(0)} ${Y(minY)}Z`;
 const z=Y(Math.max(minY,Math.min(maxY,3500)));let s=`<svg viewBox="0 0 ${W} ${H}" class="prof" role="img" aria-label="Elevation profile of ${esc(d.n)}"><defs><linearGradient id="pg${d.id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff8a65" stop-opacity=".35"/><stop offset="1" stop-color="#ff8a65" stop-opacity="0"/></linearGradient></defs>`;
 if(maxY>3500)s+=`<rect x="${x0}" y="${y0}" width="${w}" height="${Math.max(0,z-y0)}" fill="#f2b25e" opacity=".07"/><line x1="${x0}" x2="${x0+w}" y1="${z}" y2="${z}" stroke="#f2b25e" stroke-opacity=".45" stroke-dasharray="3 4"/><text x="${x0+w}" y="${z-5}" text-anchor="end" font-size="11" fill="#f2b25e">3,500 m · altitude sickness possible above</text>`;
 [2000,3000,4000,5000,6000].filter(v=>v>minY&&v<maxY).forEach(v=>{s+=`<text x="${x0-6}" y="${Y(v)+4}" text-anchor="end" font-size="10" fill="#6d747e">${v/1000}k</text>`});
 s+=`<path d="${area}" fill="url(#pg${d.id})"/><path d="${line}" fill="none" stroke="${opts.col||'#ff8a65'}" stroke-width="2.2" stroke-linejoin="round"/>`;
 if(it){lbl.forEach(([i,y])=>{const xx=X(i/it.length);s+=`<circle cx="${xx}" cy="${Y(y)}" r="3" fill="#eceef1"/>`;if(it.length<=14)s+=`<text x="${xx}" y="${y0+h+14}" text-anchor="middle" font-size="10" fill="#9aa1ab">${i}</text>`});s+=`<text x="${x0}" y="${H-4}" font-size="10" fill="#6d747e">Day · dots are where you sleep</text>`}
 else s+=`<text x="${x0}" y="${H-4}" font-size="10" fill="#6d747e">Terrain along the approximate route, scaled to the highest point</text>`;
 const top=pts.reduce((a,b)=>b[1]>a[1]?b:a);s+=`<text x="${Math.min(X(top[0]),x0+w-40)}" y="${Y(top[1])-8}" text-anchor="middle" font-size="12" font-weight="600" fill="#ffd7c8">${fmt(Math.max(top[1],it?0:d.e))} m</text>`;
 return s+'</svg>'}
function altCheck(d){const it=IT[d.n];if(!it)return '';const flags=[];let rest=0;for(let i=1;i<it.length;i++){const a=it[i-1][1],b=it[i][1];if(b>=3000&&b-a>500)flags.push([i+1,b-a]);if(b===a&&b>=3000)rest++}
 const hi=Math.max(...it.map(s=>s[2]||s[1]));const ok=!flags.length;
 return `<div class="acheck ${ok?'ok':'warn'}"><b>${ok?'Altitude-safe pacing':'Big height gains on '+flags.length+' day'+(flags.length>1?'s':'')}</b><span>${ok?'No night is more than 500 m higher than the one before once above 3,000 m.':flags.map(f=>`Day ${f[0]}: +${fmt(f[1])} m sleeping height`).join(' · ')+'. Consider an extra night lower down.'} ${rest?`${rest} rest/acclimatisation day${rest>1?'s':''} built in.`:hi>=4000?'No rest day in this outline; add one above 3,500 m.':''}</span></div>`}
function itinHTML(d){const it=IT[d.n];if(!it)return '';return `<ol class="itin">${it.map((s,i)=>`<li><b>Day ${i+1}</b><span>${esc(s[0])}</span><em>${s[2]&&s[2]!==s[1]?`↑${fmt(s[2])} · `:''}sleep ${fmt(s[1])} m</em></li>`).join('')}</ol><p class="fine2">Typical outline; operators vary. Altitudes rounded.</p>`}

/* ---------- 6 · permits & cost ---------- */
function permitHTML(d){const days=(IT[d.n]||[]).length||d.days,c=costOf(d,days);return `<div class="permits">${permitsOf(d).map(([t,x])=>`<div><b>${esc(t)}</b><span>${esc(x)}</span></div>`).join('')}</div>${c?`<div class="cost"><span>Rough on-trail cost, ${days} days</span><b>₹${fmt(c[0])}–${fmt(c[1])}</b><small>Guide, stays and meals in ${c[2]}; excludes flights and gear. A planning estimate, not a quote.</small></div>`:''}<p class="fine2">Rules as of 2026 — confirm with the official office before you go.</p>`}

/* ---------- 7 · packing list ---------- */
function packingOf(d){const it=IT[d.n],hi=d.e,days=(it||[]).length||d.days||1,wet=SOUTH_MONSOON(d)&&((d.mo>>6)&1||(d.mo>>7)&1),cold=hi>=4500,G=[];
 G.push(['Essentials',['Trekking backpack (40–50 L) + rain cover','Water bottles or bladder (2–3 L)','Headlamp + spare batteries','Sunglasses (category 3–4)','Sunscreen SPF 50 + lip balm','First-aid kit and blister care','Power bank','ID, permits and cash in small notes']]);
 G.push(['Clothing',['Moisture-wicking base layers ×2','Fleece mid-layer','Trekking trousers ×2','Waterproof shell jacket','Warm hat and sun cap','Liner + insulated gloves',cold?'Down jacket (rated below −10 °C)':'Light insulated jacket','Trekking socks ×'+Math.min(5,2+Math.ceil(days/3))]]);
 G.push(['Footwear',['Broken-in waterproof trekking boots','Camp sandals or light shoes',d.dif>=4?'Gaiters + microspikes':'Gaiters (optional)']]);
 G.push(['Sleeping',[cold?'Sleeping bag rated −10 °C or lower':hi>=3500?'Sleeping bag rated −5 °C':'Light sleeping bag or liner','Earplugs and eye mask']]);
 if(wet)G.push(['Monsoon',['Poncho or rain trousers','Dry bags for clothes','Leech socks (lower forests)','Quick-dry towel']]);
 if(hi>=3500)G.push(['Altitude',['Ask your doctor about altitude medication','Pulse oximeter (optional)','Electrolyte sachets']]);
 if(d.dif>=4)G.push(['Technical',['Trekking poles','Helmet if the route has rockfall','Ice axe / crampons if your operator advises']]);
 return G}
function packSheet(d){const key='pack:'+d.id;let done={};try{done=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
 const G=packingOf(d),total=G.reduce((a,g)=>a+g[1].length,0);
 const dlg=sheet('ps',`Packing · ${short(d.n)}`,`<p class="muted">${fmt(d.e)} m high point · ${d.days} days · tick as you pack.</p><div class="pbar"><i id="pbi"></i></div>`+G.map(([t,l])=>`<div class="lbl">${esc(t)}</div>${l.map(x=>`<label class="tick"><input type="checkbox" data-k="${esc(x)}" ${done[x]?'checked':''}><span>${esc(x)}</span></label>`).join('')}`).join(''),`<button class="btn" id="pcopy">${ic('book')}Copy list</button><button class="btn pri" data-close>Done</button>`);
 const upd=()=>{const n=Object.values(done).filter(Boolean).length;$('pbi').style.width=(n/total*100)+'%'};upd();
 dlg.querySelectorAll('input[type=checkbox]').forEach(cb=>cb.onchange=()=>{done[cb.dataset.k]=cb.checked;try{localStorage.setItem(key,JSON.stringify(done))}catch(e){}upd()});
 $('pcopy').onclick=()=>{navigator.clipboard&&navigator.clipboard.writeText(G.map(([t,l])=>t+'\n'+l.map(x=>'- '+x).join('\n')).join('\n\n')).then(()=>toast('Packing list copied')).catch(()=>{})}}

/* ---------- 4 · trip planner ---------- */
function planSheet(d){const it=IT[d.n],trekDays=it?it.length:d.days,fl=flightH(d),travel=fl<2.6?1:2,acc=d.e>=4500&&!(it&&it.some((s,i)=>i&&s[1]===it[i-1][1]))?1:0,buf=d.e>=5000||d.dif>=4?1:0;
 const next=()=>{const now=new Date(),m=d.mo||4095;for(let k=1;k<=12;k++){const dt=new Date(now.getFullYear(),now.getMonth()+k,1);if((m>>dt.getMonth())&1)return dt}return new Date(now.getFullYear(),now.getMonth()+1,1)};
 const iso=x=>x.toISOString().slice(0,10);
 const render=start=>{const s=new Date(start),add=n=>{const x=new Date(s);x.setDate(x.getDate()+n);return x},f=x=>x.toLocaleDateString('en-IN',{day:'numeric',month:'short',weekday:'short'});let k=0;const rows=[];
  rows.push([f(add(k)),`Travel Bengaluru → trailhead (~${fl.toFixed(1)} h flight + road)`]);k+=travel;
  if(acc){rows.push([f(add(k)),'Acclimatisation day at the gateway town']);k+=acc}
  if(it)it.forEach((st,i)=>{rows.push([f(add(k+i)),`Day ${i+1}: ${st[0]} · sleep ${fmt(st[1])} m`])});else rows.push([`${f(add(k))} → ${f(add(k+trekDays-1))}`,`${trekDays} trekking days`]);k+=trekDays;
  if(buf){rows.push([f(add(k)),'Buffer day for weather or a missed pass']);k+=buf}
  rows.push([f(add(k)),'Travel home to Bengaluru']);k+=travel;
  const c=costOf(d,trekDays);const inBest=((d.mo||4095)>>s.getMonth())&1;
  $('plo').innerHTML=`<div class="kpis"><div class="kpi"><b>${k}</b><span>days door to door</span></div><div class="kpi"><b>${c?'₹'+Math.round(c[0]/1000)+'–'+Math.round(c[1]/1000)+'k':'—'}</b><span>rough on-trail cost</span></div></div>${inBest?'':`<div class="acheck warn"><b>Off-season start</b><span>${MON[s.getMonth()]} is outside this trek's best months (${esc(d.m||'')}).</span></div>`}<ol class="itin">${rows.map(r=>`<li><b>${esc(r[0])}</b><span>${esc(r[1])}</span></li>`).join('')}</ol>`};
 sheet('pls',`Plan · ${short(d.n)}`,`<label class="fld"><span>Start date</span><input type="date" id="pld" value="${iso(next())}"></label><div id="plo"></div>${permitHTML(d)}`,`<button class="btn" id="plp">${ic('check')}Packing list</button><button class="btn pri" id="plc">Copy plan</button>`);
 render($('pld').value);$('pld').onchange=e=>render(e.target.value);$('plp').onclick=()=>packSheet(d);
 $('plc').onclick=()=>{const t=`${d.n} plan\n`+[...$('plo').querySelectorAll('li')].map(li=>li.innerText.replace('\n',' — ')).join('\n');navigator.clipboard&&navigator.clipboard.writeText(t).then(()=>toast('Plan copied')).catch(()=>{})}}

/* ---------- 8 · fitness readiness ---------- */
function fitSheet(d){const Q=[['km','How far do you walk or run in a week?',[['0–5 km',0],['5–15 km',8],['15–30 km',16],['30 km +',24]]],['hike','Your longest hike in the last 6 months',[['None',0],['2–4 h',8],['4–7 h',16],['7 h +',24]]],['str','Stairs, squats or gym days per week',[['0',0],['1–2',8],['3–4',14],['5 +',18]]],['alt','Highest you have slept',[['Below 2,500 m',0],['2,500–3,500 m',8],['3,500–4,500 m',14],['Above 4,500 m',20]]]];let A={};try{A=JSON.parse(localStorage.getItem('fit')||'{}')}catch(e){}
 const need=Math.min(95,d.dif*16+(d.e>=5000?12:d.e>=4000?6:0)+(d.days>10?6:0));
 const render=()=>{const sc=Q.reduce((a,q)=>a+(A[q[0]]??-999),0);if(sc<0){$('fto').innerHTML='';return}const gap=need-sc,wk=gap<=0?0:Math.min(12,Math.max(4,Math.ceil(gap/6)+2));
  $('fto').innerHTML=`<div class="ready"><svg viewBox="0 0 120 70"><path d="M10 60A50 50 0 0 1 110 60" fill="none" stroke="#353940" stroke-width="10" stroke-linecap="round"/><path d="M10 60A50 50 0 0 1 110 60" fill="none" stroke="${gap<=0?'#6fd3a6':gap<15?'#f2b25e':'#ff8a65'}" stroke-width="10" stroke-linecap="round" pathLength="100" stroke-dasharray="${Math.min(100,sc/need*100)} 100"/></svg><b>${gap<=0?'Ready':gap<15?'Almost there':'Train first'}</b><span>Your score ${sc} · this trek asks about ${need}</span></div>${wk?`<div class="lbl">${wk}-week plan</div><ol class="itin">${Array.from({length:wk},(_,i)=>{const ph=i<wk/3?'Base':i<wk*2/3?'Build':'Peak';const hrs=Math.round(2+i*.6);return `<li><b>Week ${i+1}</b><span>${ph}: ${3+Math.min(2,Math.floor(i/3))} walks or runs, one ${hrs} h hike with a ${Math.min(12,4+i)} kg pack, 2 leg-strength sessions${i===wk-1?'; taper and rest':''}</span></li>`}).join('')}</ol>`:'<p class="muted">Keep one long hike a week until you go.</p>'}`};
 const dlg=sheet('fs2',`Am I ready? · ${short(d.n)}`,Q.map(([k,t,o])=>`<div class="lbl">${esc(t)}</div><div class="chips">${o.map(([l,v])=>`<button class="chip" data-q="${k}" data-v="${v}" aria-pressed="${A[k]===v}">${esc(l)}</button>`).join('')}</div>`).join('')+'<div id="fto"></div><p class="fine2">A rough self-check, not medical advice.</p>');
 dlg.querySelectorAll('[data-q]').forEach(b=>b.onclick=()=>{A[b.dataset.q]=+b.dataset.v;try{localStorage.setItem('fit',JSON.stringify(A))}catch(e){}dlg.querySelectorAll(`[data-q="${b.dataset.q}"]`).forEach(x=>x.setAttribute('aria-pressed',x===b));render()});render()}

/* ---------- 9 · similar treks ---------- */
function similar(d,n=8){return P.filter(p=>p.kind===d.kind&&p.id!==d.id).map(p=>[p,Math.abs(p.e-d.e)/1500+Math.abs((p.dif||0)-(d.dif||0))*.6+Math.abs((p.days||0)-(d.days||0))/6+(p.g===d.g?0:.5)+(p.t===3?.15:0)]).sort((a,b)=>a[1]-b[1]).slice(0,n).map(x=>x[0])}

/* ---------- 11 · compare ---------- */
let cmpA=null;
function compareSheet(a,b){const row=(l,f)=>`<tr><th>${l}</th><td>${f(a)}</td><td>${f(b)}</td></tr>`;
 sheet('cs2','Compare',`<div class="cmph"><b>${esc(short(a.n))}</b><b style="color:var(--ice)">${esc(short(b.n))}</b></div><table class="cmp">${row('Days',x=>x.days)}${row('Distance',x=>x.km+' km')}${row('Highest point',x=>fmt(x.e)+' m')}${row('Difficulty',x=>x.dif+' / 5')}${row('Best months',x=>esc(x.m))}${row('Country',x=>esc(x.c))}${row('Door to door',x=>'≈'+Math.round(doorDays(x))+' days')}${row('Rough cost',x=>{const c=costOf(x,(IT[x.n]||[]).length||x.days);return c?'₹'+Math.round(c[0]/1000)+'–'+Math.round(c[1]/1000)+'k':'—'})}</table><div class="lbl">Elevation</div><div class="ovl">${profileSVG(a,{h:170})}${profileSVG(b,{h:170,col:'#a9d4f2'})}</div>`,`<button class="btn pri" data-close>Done</button>`)}

/* ---------- detail hook ---------- */
function featDetail(d){const el=$('dfeat');if(!el)return;let h='';
 if(isTrek(d)){
  h+=`<div class="fsec"><h4>${ic('cal')}When to go</h4>${seasonHTML(d)}</div>`;
  h+=`<div class="fsec"><h4>${ic('route')}Elevation</h4>${profileSVG(d)}${altCheck(d)}</div>`;
  if(IT[d.n])h+=`<details class="fsec" open><summary><h4>${ic('foot')}Day by day</h4></summary>${itinHTML(d)}</details>`;
  h+=`<details class="fsec"><summary><h4>${ic('book')}Permits & cost</h4></summary>${permitHTML(d)}</details>`;
  h+=`<div class="tools"><button class="tl" data-a="plan">${ic('cal')}<span>Plan trip</span></button><button class="tl" data-a="pack">${ic('check')}<span>Packing</span></button><button class="tl" data-a="fit">${ic('gauge')}<span>Am I ready?</span></button><button class="tl" data-a="fly">${ic('plane')}<span>Fly route</span></button><button class="tl" data-a="cmp">${ic('layers')}<span>${cmpA&&cmpA!==d.id?'Compare now':'Compare'}</span></button><button class="tl" data-a="log">${ic('flag')}<span>I did this</span></button></div>`;
  if(cmpA&&cmpA!==d.id&&byId[cmpA])h+=`<button class="cmpbar" data-a="cmp">${ic('layers')}Compare with ${esc(short(byId[cmpA].n))}</button>`;
  const sim=similar(d);h+=`<div class="lbl">${ic('sparkles')}Treks like this</div><div class="like">${sim.map(p=>`<button data-id="${p.id}"><b>${esc(p.n)}</b><span>${p.days} days · ${fmt(p.e)} m · ${p.dif}/5</span></button>`).join('')}</div>`}
 else{h+=`<div class="tools"><button class="tl" data-a="pano">${ic('earth')}<span>Summit view</span></button>${d.t===1?`<button class="tl" data-a="story">${ic('book')}<span>Story</span></button>`:''}<button class="tl" data-a="log">${ic('flag')}<span>I saw it</span></button></div>`}
 if(isTrek(d)&&d.t===1)h=h.replace('<div class="tools">',`<div class="tools"><button class="tl" data-a="story">${ic('book')}<span>Story</span></button>`);
 el.innerHTML=h;
 el.onclick=e=>{const b=e.target.closest('[data-a]'),l=e.target.closest('.like button');if(l){openD(l.dataset.id,1);return}if(!b)return;const a=b.dataset.a;
  if(a==='plan')planSheet(d);else if(a==='pack')packSheet(d);else if(a==='fit')fitSheet(d);else if(a==='fly'){$('dd').close();flyRoute(d)}else if(a==='pano')panoSheet(d);else if(a==='story'){$('dd').close();story(d)}else if(a==='log')logSheet(d);
  else if(a==='cmp'){if(cmpA&&cmpA!==d.id&&byId[cmpA]){compareSheet(byId[cmpA],d);cmpA=null}else{cmpA=d.id;toast('Now open another trek and tap Compare');featDetail(d)}}}}

/* ---------- 12 · weekend filter (list tools) ---------- */
const _tools=tools;tools=function(){_tools();$('ltools').insertAdjacentHTML('afterbegin',`<button class="chip wk" data-wk="1" aria-pressed="${!!st.wk}">${ic('clock')}Weekend from Bengaluru</button>`)};
$('ltools').addEventListener('click',e=>{const b=e.target.closest('[data-wk]');if(!b)return;e.stopImmediatePropagation();st.wk=!st.wk;if(st.wk){st.k='trek';sortBy='near'}apply()},true);
const _pass=pass;pass=p=>_pass(p)&&(!st.wk||weekendOK(p));

/* ---------- 13 · nature calendar ---------- */
let natM=new Date().getMonth()+1;
function nature(){const sec=$('nature');if(!sec)return;const items=NATURE.filter(x=>x.m.includes(natM));
 sec.innerHTML=`<div class="sec-h"><h2>Nature calendar</h2><p>What's in bloom and on the move</p></div><div class="qchips nmon">${MON.map((m,i)=>`<button class="chip" data-nm="${i+1}" aria-pressed="${natM===i+1}">${m}</button>`).join('')}</div><div class="ngrid">${items.length?items.map(x=>`<div class="ncard"><b>${esc(x.t)}</b><p>${esc(x.d)}</p><div class="nl">${x.k.filter(k=>byName[k]).map(k=>`<button data-id="${byName[k].id}">${esc(k)}</button>`).join('')}</div></div>`).join(''):'<p class="muted">A quiet month in the high mountains: try the winter snow treks or the desert valleys.</p>'}</div>`;
 const qc=sec.querySelector('.qchips'),on=qc&&qc.querySelector('[aria-pressed=true]');if(on)qc.scrollLeft=Math.max(0,on.offsetLeft-qc.offsetLeft-(qc.clientWidth-on.offsetWidth)/2)}
document.addEventListener('click',e=>{const m=e.target.closest('[data-nm]');if(m){natM=+m.dataset.nm;nature();return}const n=e.target.closest('#nature [data-id]');if(n)openD(n.dataset.id)});

/* ---------- 10 · Discover deck ---------- */
function discover(){let deck=P.filter(p=>p.pk||p.t===1).map(p=>[p,Math.random()*(p.t===1?1.6:p.t===2?1.1:.8)]).sort((a,b)=>b[1]-a[1]).map(x=>x[0]).filter(p=>!marks[p.id]);let i=0;
 let ov=$('disc');if(!ov){ov=document.createElement('div');ov.id='disc';ov.className='disc';document.body.appendChild(ov)}ov.classList.add('on');document.body.style.overflow='hidden';
 const card=p=>`<div class="dcard" data-id="${p.id}"><div class="dimg">${p.kind==='peak'?peakArt(p,400,600,{k:'x',cx:.5}):trekArt(p,400,600)}</div><div class="dgrad"></div><div class="dtxt"><small>${p.kind==='peak'?'Peak':'Trek'} · ${esc(p.r)} · ${TIER[p.t]}</small><h3>${esc(p.n)}</h3><p>${esc(p.d)}</p><span>${p.kind==='peak'?fmt(p.e)+' m':p.days+' days · '+p.km+' km · to '+fmt(p.e)+' m'}</span></div><i class="stamp yes">DREAM</i><i class="stamp no">SKIP</i></div>`;
 const draw=()=>{const a=deck[i],b=deck[i+1];if(!a){ov.innerHTML=`<div class="dhead"><b>Discover</b><button class="x" id="dx">${ic('x')}</button></div><div class="dempty">You've seen them all for now.</div>`;$('dx').onclick=close;return}
  ov.innerHTML=`<div class="dhead"><b>Discover</b><span>${i+1} / ${deck.length}</span><button class="x" id="dx" aria-label="Close">${ic('x')}</button></div><div class="dstack">${b?card(b).replace('dcard','dcard back'):''}${card(a)}</div><div class="dbtns"><button id="dno" aria-label="Skip">${ic('x')}</button><button id="dinfo" aria-label="Details">${ic('book')}</button><button id="dyes" aria-label="Add to Dream list">${ic('heart')}</button></div><p class="dhint">Swipe right to dream, left to skip</p>`;
  [a,b].forEach(p=>{if(p&&p.pk)packURL(p).then(u=>{const el=ov.querySelector(`.dcard[data-id="${p.id}"] .dimg`);if(el)el.innerHTML=`<img src="${u}" alt="">`}).catch(()=>{})});
  const top=ov.querySelector('.dcard:not(.back)');let sx=0,dx=0,drag=false;
  top.addEventListener('pointerdown',e=>{drag=true;sx=e.clientX;top.setPointerCapture(e.pointerId);top.style.transition='none'});
  top.addEventListener('pointermove',e=>{if(!drag)return;dx=e.clientX-sx;top.style.transform=`translateX(${dx}px) rotate(${dx/18}deg)`;top.classList.toggle('ly',dx>40);top.classList.toggle('ln',dx<-40)});
  top.addEventListener('pointerup',()=>{drag=false;top.style.transition='';if(dx>90)go(1);else if(dx<-90)go(-1);else{top.style.transform='';top.classList.remove('ly','ln');if(Math.abs(dx)<6){close();openD(a.id)}}dx=0});
  $('dno').onclick=()=>go(-1);$('dyes').onclick=()=>go(1);$('dinfo').onclick=()=>{close();openD(a.id)};$('dx').onclick=close};
 const go=dir=>{const a=deck[i],top=ov.querySelector('.dcard:not(.back)');if(dir>0){marks[a.id]='w';save();dock();buzz()}top.style.transform=`translateX(${dir*600}px) rotate(${dir*30}deg)`;top.style.opacity=0;setTimeout(()=>{i++;draw()},220)};
 const close=()=>{ov.classList.remove('on');document.body.style.overflow='';renderList();drawMap()};draw()}
$('br').innerHTML=`${ic('sparkles')}<span class="lb">Discover</span>`;$('br').setAttribute('aria-label','Discover');$('br').onclick=discover;

/* ---------- 14 · fly the route ---------- */
let flyAnim=null;
function flyRoute(d){const rg=regionOf(d);if(!d.pts||d.pts.length<2){toast("No route line for this trek yet");return}if(!rg){toast('This trek is outside the 3D regions');return}$('hero').scrollIntoView({behavior:'smooth'});
 switchRegion(rg,()=>{sel=d.id;select(d.id,'Flying the route');const pts=[];for(let a=0;a<d.pts.length-1;a++)for(let s=0;s<10;s++){const f=s/10;pts.push([d.pts[a][1]+(d.pts[a+1][1]-d.pts[a][1])*f,d.pts[a][0]+(d.pts[a+1][0]-d.pts[a][0])*f])}pts.push([d.pts.at(-1)[1],d.pts.at(-1)[0]]);
  const wu=(GX1-GX0)*CO,T0=performance.now(),dur=Math.max(9000,pts.length*400);idle=false;anim=null;cancelAnimationFrame(flyAnim);
  const P3=t=>{const k=Math.min(pts.length-1.001,t*(pts.length-1)),i=Math.floor(k),f=k-i,[lo,la]=[pts[i][0]+(pts[i+1][0]-pts[i][0])*f,pts[i][1]+(pts[i+1][1]-pts[i][1])*f];return{x:(lo-LON0)*CO,z:LAT0-la,y:hAt(lo,la)/111000*EX}};
  const stop=()=>{cancelAnimationFrame(flyAnim);flyAnim=null;glc.removeEventListener('pointerdown',stop)};glc.addEventListener('pointerdown',stop);
  const step=now=>{const t=Math.max(0,Math.min(1,(now-T0)/dur)),a=P3(t),b=P3(Math.min(1,t+.04)),dx=b.x-a.x,dz=b.z-a.z;if(Math.hypot(dx,dz)>1e-4){const az=Math.atan2(-dx,-dz);let da=az-cam.az;da=Math.atan2(Math.sin(da),Math.cos(da));cam.az+=da*.05}
   cam.tx+=(a.x-cam.tx)*.12;cam.tz+=(a.z-cam.tz)*.12;cam.ty+=(a.y-cam.ty)*.12;cam.dist+=(wu*.055-cam.dist)*.05;cam.pol+=(1.12-cam.pol)*.05;if(t<1)flyAnim=requestAnimationFrame(step);else{stop();toast('Route complete')}};
  flyAnim=requestAnimationFrame(step)})}

/* ---------- 15 · sunrise mode ---------- */
let SUN=null,RIM=null,HEMI=null;
function solar(date,lat,lon){const rad=Math.PI/180,d=(date-Date.UTC(2000,0,1,12))/864e5,g=(357.529+.98560028*d)*rad,q=280.459+.98564736*d,L=(q+1.915*Math.sin(g)+.02*Math.sin(2*g))*rad,e=(23.439-3.6e-7*d)*rad,ra=Math.atan2(Math.cos(e)*Math.sin(L),Math.cos(L)),dec=Math.asin(Math.sin(e)*Math.sin(L)),gmst=(18.697374558+24.06570982441908*d)%24,lst=(gmst*15+lon)*rad,ha=lst-ra,
 el=Math.asin(Math.sin(lat*rad)*Math.sin(dec)+Math.cos(lat*rad)*Math.cos(dec)*Math.cos(ha)),az=Math.atan2(-Math.sin(ha),Math.tan(dec)*Math.cos(lat*rad)-Math.sin(lat*rad)*Math.cos(ha));return{el:el/rad,az:(az/rad+360)%360}}
function applySun(date){if(!SUN)return;const lat=LAT0,lon=LON0,s=solar(date,lat,lon),r=Math.PI/180,ce=Math.cos(Math.max(-5,s.el)*r);
 SUN.position.set(Math.sin(s.az*r)*ce*30,Math.max(.4,Math.sin(Math.max(-5,s.el)*r)*30),-Math.cos(s.az*r)*ce*30);
 const el=s.el,warm=el<-6?0:el<0?(el+6)/6:el<12?1:Math.max(0,1-(el-12)/18);const day=Math.max(0,Math.min(1,(el+4)/20));
 SUN.color.setRGB(1,.62+.38*(1-warm)*day+.1*warm,.45+.55*(1-warm)*day);SUN.intensity=el<-6?.15:.4+2.8*Math.min(1,(el+6)/14);
 HEMI.intensity=.12+.5*day;HEMI.color.setRGB(.35+.25*day,.38+.3*day,.55+.25*day);RIM.intensity=.25+.3*(1-day);
 const top=el<-6?'#05060c':`hsl(${215-warm*190},${40+warm*30}%,${8+day*22}%)`,mid=el<-6?'#0b0c14':`hsl(${20+warm*0},${30+warm*40}%,${6+warm*12+day*10}%)`;mw.style.background=`linear-gradient(${top},${mid} 55%,#0e0e13)`;
 $('sunt').textContent=`${date.toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'})} · sun ${el>=0?Math.round(el)+'° up':'below horizon'}`}
function sunPanel(){let pn=$('sunp');if(pn){pn.remove();if(SUN){SUN.color.set(0xffc0a0);SUN.intensity=3;SUN.position.set(-22,9,-6);HEMI.intensity=.45;RIM.intensity=.55;mw.style.background=''}return}
 pn=document.createElement('div');pn.id='sunp';pn.className='sunp';const now=new Date();
 pn.innerHTML=`<div class="sunrow"><b>Light</b><span id="sunt"></span><button class="x" id="sunx" aria-label="Close">${ic('x')}</button></div><input type="range" id="sunr" min="0" max="1439" step="5" aria-label="Time of day"><div class="sunrow"><input type="date" id="sund" value="${now.toISOString().slice(0,10)}" aria-label="Date"><button class="chip" id="sunplay">${ic('sun')}Play sunrise</button></div>`;mw.appendChild(pn);
 const tz=Math.round(LON0/15);const dt=()=>{const [y,m,d]=$('sund').value.split('-').map(Number),mins=+$('sunr').value;return new Date(Date.UTC(y,m-1,d,0,mins)-tz*36e5)};
 $('sunr').value=String(now.getHours()*60+now.getMinutes());applySun(dt());$('sunr').oninput=()=>applySun(dt());$('sund').onchange=()=>applySun(dt());$('sunx').onclick=sunPanel;
 $('sunplay').onclick=()=>{let v=4*60+30;const st0=performance.now();const tick=n=>{v=270+((n-st0)/1000)*22;$('sunr').value=String(Math.round(v));applySun(dt());if(v<8*60+30&&$('sunp'))requestAnimationFrame(tick)};requestAnimationFrame(tick)}}
(()=>{const b=document.createElement('button');b.id='zs';b.setAttribute('aria-label','Sunrise and light');b.innerHTML=ic('sun');document.querySelector('.gctl').prepend(b);b.onclick=sunPanel})();

/* ---------- 16 · summit panorama: full screen, turn around on the summit ---------- */
const PV={};
function panoSheet(d){if(!TOPO){toast('Terrain is still loading');return}
 let dlg=$('pv');if(!dlg){dlg=document.createElement('dialog');dlg.id='pv';dlg.className='pvw';document.body.appendChild(dlg)}
 dlg.innerHTML=`<div class="pvtop"><button class="pvx" data-pv="close" aria-label="Close">${ic('x')}</button><div class="pvt"><b>${esc(short(d.n))}</b><span id="pvs">Summit view · working it out…</span></div><button class="pvc" data-pv="pop" aria-expanded="false" aria-label="Which peaks to show">${ic('sliders')}</button><button class="pvc" data-pv="compass" aria-pressed="false" aria-label="Compass: follow where your phone points">${ic('gauge')}</button></div>
 <div class="pvpop" id="pvpop" hidden><div class="pvpl">Show</div><div class="pvseg" id="pvm"><button data-m="all" aria-pressed="true">All peaks</button><button data-m="icons" aria-pressed="false">Icons only</button></div><div class="pvpl">Up to</div><div class="pvseg" id="pvk"><button data-k="50">50 km</button><button data-k="150">150 km</button><button data-k="260" aria-pressed="true">260 km</button></div><p>Skyline modelled from coarse terrain and the listed peaks: good for naming peaks, not for navigation. Sun position is for today.</p></div>
 <div class="pvcmp"><canvas id="pvcc" aria-hidden="true"></canvas><div class="pvhd" id="pvhd"></div></div>
 <div class="pvstage" id="pvst" tabindex="-1"><canvas id="pvcv" aria-label="Panorama from ${esc(d.n)}. Drag to turn, pinch to zoom, tap a peak."></canvas><div class="pvload" id="pvld"><i></i>Working out the view</div><div class="pvzoom"><button data-pv="zin" aria-label="Zoom in">${ic('plus')}</button><button data-pv="zout" aria-label="Zoom out">${ic('minus')}</button></div></div>
 <div class="pvbot"><div class="pvcard" id="pvcard" hidden></div>
  <div class="pvctl"><div class="pvseg pvlight" id="pvl">${[['rise','Sunrise','sunrise'],['now','Now',''],['set','Sunset','sunset'],['night','Night','']].map(([k,l])=>`<button data-l="${k}" aria-pressed="${k==='now'}">${l}<em id="pvt-${k}"></em></button>`).join('')}</div></div></div>`;
 if(!dlg.open)dlg.showModal();$('pvst').focus({preventScroll:true});document.body.style.overflow='hidden';
 pvStop();Object.assign(PV,{d,hd:0,fov:innerWidth<700?62:80,sel:null,mode:'all',km:260,vel:0,comp:false,tgt:null,ready:false,dirty:true,light:'now',stars:null,anim:null,zoomA:null});
 requestAnimationFrame(()=>setTimeout(()=>{pvCompute(d);pvInit()},30));
}
function pvStop(){if(PV.raf)cancelAnimationFrame(PV.raf);PV.raf=0;pvCompassOff()}
function pvClose(){pvStop();const dlg=$('pv');if(dlg&&dlg.open)dlg.close();if(!$('dd').open)document.body.style.overflow=''}
const PVBANDS=[0,8000,25000,60000,120000,260001];
function pvCompute(d,o){o=o||PV;
 const D2R=Math.PI/180,R=6371000,lat0=d.lat,lon0=d.lon,h0=d.e+2,cl=Math.cos(lat0*D2R),MAXD=260000,M=111320;
 const near=P.filter(p=>p.kind==='peak'&&p.id!==d.id&&Math.abs(p.lat-lat0)<3.4&&Math.abs((p.lon-lon0)*cl)<3.4).map(p=>[p.lat,p.lon,p.e]);near.push([lat0,lon0,d.e]);
 // ridge texture fades to zero at a listed summit, so every marker sits on its own top
 const K=.32,ridge=(lo,la,h)=>h<400?0:Math.min(1,h/4000)*(150*Math.sin(lo*41.3+la*17.9)+100*Math.sin(lo*97.1-la*63.7)+55*Math.sin(lo*211.7+la*173.3));
 const HT=(lo,la)=>{let h=topoH(lo,la),gap=1e9;const ca=Math.cos(la*D2R);for(let i=0;i<near.length;i++){const q=near[i],dy=(q[0]-la)*M,dx=(q[1]-lo)*M*ca,dd=K*Math.sqrt(dx*dx+dy*dy),v=q[2]-dd;if(v>h-300&&dd<gap)gap=dd;if(v>h)h=v}const r=ridge(lo,la,h)*Math.min(1,gap/900);return h+(r>0?r*.6:r)};
 const DS=[];for(let s=300;s<MAXD;s+=Math.max(150,s*.02))DS.push(s);
 const NA=720,NB=PVBANDS.length-1,lay=[...Array(NB)].map(()=>new Float32Array(NA).fill(-90)),layH=[...Array(NB)].map(()=>new Float32Array(NA)),prof=new Float32Array(NA*DS.length);
 for(let a=0;a<NA;a++){const az=a/2*D2R,ca=Math.cos(az),sa=Math.sin(az);let b=0;
  for(let k=0;k<DS.length;k++){const s=DS[k],la=lat0+s/M*ca,lo=lon0+s/M*sa/cl,hh=HT(lo,la),v=Math.atan2(hh-h0-s*s/(2*R)*.87,s)/D2R;prof[a*DS.length+k]=v;while(s>=PVBANDS[b+1])b++;if(v>lay[b][a]){lay[b][a]=v;layH[b][a]=hh}}}
 const pk=[];P.forEach(p=>{if(p.kind!=='peak'||p.id===d.id)return;const dist=gc0([lat0,lon0],[p.lat,p.lon])*1000;if(dist<1200||dist>MAXD)return;
  const y=Math.sin((p.lon-lon0)*D2R)*Math.cos(p.lat*D2R),x=cl*Math.sin(p.lat*D2R)-Math.sin(lat0*D2R)*Math.cos(p.lat*D2R)*Math.cos((p.lon-lon0)*D2R),az=(Math.atan2(y,x)/D2R+360)%360,ang=Math.atan2(p.e-h0-dist*dist/(2*R)*.87,dist)/D2R;
  const ai=Math.round(az*2)%NA;let blk=-90;for(let k=0;k<DS.length&&DS[k]<dist-2500;k++)blk=Math.max(blk,prof[ai*DS.length+k]);
  if(ang>blk-.35)pk.push({p,az,ang,dist})});
 Object.assign(o,{lay,layH,pk,NA,ready:true});if(o!==PV)return o;pvSunTimes(d);
 const hi=pk.slice().sort((a,b)=>b.p.e-a.p.e)[0];PV.hd=hi?hi.az:0;
}
function pvSunTimes(d){const noon=Date.UTC(new Date().getUTCFullYear(),new Date().getUTCMonth(),new Date().getUTCDate(),12)-d.lon/15*36e5;let rise=null,set=null,prev=null;
 for(let t=noon-12*36e5;t<=noon+12*36e5;t+=4*6e4){const el=solar(t,d.lat,d.lon).el;if(prev!=null){if(prev<-.8&&el>=-.8&&rise==null)rise=t;if(prev>=-.8&&el<-.8&&rise!=null)set=t}prev=el}
 PV.times={rise:rise?rise+12*6e4:noon-6*36e5,set:set?set-12*6e4:noon+6*36e5,now:Date.now(),night:(set||noon+6*36e5)+150*6e4};
 const f=t=>new Date(t).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});['rise','set'].forEach(k=>{const el=$('pvt-'+k);if(el)el.textContent=' '+f(PV.times[k])})}
function pvSun(){const t=PV.times?PV.times[PV.light]:Date.now();return solar(PV.light==='now'?Date.now():t,PV.d.lat,PV.d.lon)}
const PVKEYS=[[-14,'#05070f','#0b0e1c','#151624','#262638','#09090e','#7f8aa3',1],[-5,'#0c1130','#2a2548','#a65a58','#463a55','#110f18','#e3a093',.45],[1.5,'#1b2347','#6c5878','#f2a274','#6e5c78','#17151d','#ffc1a2',0],[9,'#1f3457','#4a6587','#d3c9c0','#7f8aa1','#1b1f27','#f6f1ee',0],[35,'#1a3a68','#4b78a8','#bcd1e2','#8c9bb2','#1f252d','#ffffff',0]];
const pvHex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),pvMix=(a,b,f)=>{const x=pvHex(a),y=pvHex(b);return '#'+x.map((v,i)=>Math.round(v+(y[i]-v)*f).toString(16).padStart(2,'0')).join('')};
function pvPal(el){let i=0;while(i<PVKEYS.length-2&&el>PVKEYS[i+1][0])i++;const A=PVKEYS[i],B=PVKEYS[i+1],f=Math.max(0,Math.min(1,(el-A[0])/(B[0]-A[0])));
 const o={};['top','mid','hor','far','near','snow'].forEach((k,j)=>o[k]=pvMix(A[j+1],B[j+1],f));o.stars=A[7]+(B[7]-A[7])*f;return o}
function pvVis(){return PV.pk.filter(q=>q.dist<=PV.km*1000&&(PV.mode==='all'||q.p.t===1))}
function pvInit(){const cv=$('pvcv'),st=$('pvst');if(!cv)return;$('pvld').hidden=true;
 const v=pvVis();pvInfo();
 // vertical scale: fit the distant skyline into the stage
 const sx0=innerWidth/PV.fov;let hi=-90,lo=90;for(let b=1;b<PV.lay.length;b++)for(let a=0;a<PV.NA;a++){const y=PV.lay[b][a];if(y>-60){if(y>hi)hi=y;if(b>=2&&y<lo)lo=y}}v.forEach(q=>{if(q.ang>hi)hi=q.ang});
 if(lo>hi-1)lo=hi-1;PV.aHi=hi;PV.ve=Math.max(1.6,Math.min(7,(st.clientHeight*.38)/((hi-lo)*sx0)));
 pvEvents(cv);PV.dirty=true;{const end=PV.hd;PV.hd=(end-35+360)%360;PV.anim={t0:performance.now()+120,from:PV.hd,by:35,ms:1300}}const loop=()=>{PV.raf=requestAnimationFrame(loop);pvTick()};loop()}
const pvWrap=a=>((a%360)+540)%360-180;
function pvTick(){
 if(PV.comp&&PV.tgt!=null){const df=pvWrap(PV.tgt-PV.hd);if(Math.abs(df)>.05){PV.hd=(PV.hd+df*.18+360)%360;PV.dirty=true}}
 else if(Math.abs(PV.vel)>.01&&!PV.drag){PV.hd=(PV.hd+PV.vel+360)%360;PV.vel*=.92;PV.dirty=true}
 if(PV.zoomA){const t=Math.min(1,(performance.now()-PV.zoomA.t0)/260),e=1-Math.pow(1-t,3);PV.fov=PV.zoomA.from+(PV.zoomA.to-PV.zoomA.from)*e;if(t>=1)PV.zoomA=null;PV.dirty=true}
 if(PV.anim){const t=Math.max(0,Math.min(1,(performance.now()-PV.anim.t0)/(PV.anim.ms||450))),e=1-Math.pow(1-t,3);PV.hd=(PV.anim.from+PV.anim.by*e+360)%360;if(t>=1)PV.anim=null;PV.dirty=true}
 if(PV.dirty){PV.dirty=false;pvDraw()}}
function pvDraw(){const cv=$('pvcv'),st=$('pvst'),cc=$('pvcc');if(!cv||!st)return;const dpr=Math.min(2,devicePixelRatio||1),W=st.clientWidth,H=st.clientHeight;
 if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){cv.width=W*dpr;cv.height=H*dpr;cv.style.width=W+'px';cv.style.height=H+'px'}
 const c=cv.getContext('2d');c.setTransform(dpr,0,0,dpr,0,0);
 const sx=W/PV.fov,sy=sx*PV.ve,ROWS=W<500?5:6,RH=38,band=10+ROWS*RH,top=band+26,X=az=>W/2+pvWrap(az-PV.hd)*sx,Y=a=>top+(PV.aHi-a)*sy;
 // sky
 const sun=pvSun(),pal=pvPal(sun.el),yHz=Y(0),g=c.createLinearGradient(0,0,0,Math.max(H*.6,yHz+40));g.addColorStop(0,pal.top);g.addColorStop(.55,pal.mid);g.addColorStop(1,pal.hor);c.fillStyle=g;c.fillRect(0,0,W,H);
 // glow where the sun is near the horizon
 if(sun.el>-12&&sun.el<14){const gx=X(sun.az),gy=Y(Math.max(-2,sun.el)),gr=Math.max(W,H)*.55,gg=c.createRadialGradient(gx,gy,0,gx,gy,gr),al=1-Math.abs(sun.el-1)/14;gg.addColorStop(0,`rgba(255,170,120,${(.55*al).toFixed(3)})`);gg.addColorStop(1,'rgba(255,170,120,0)');c.fillStyle=gg;c.fillRect(0,0,W,H)}
 // stars, fixed to the sky so they turn with you
 if(pal.stars>.02){if(!PV.stars){const r=rng(hash(PV.d.n));PV.stars=[...Array(420)].map(()=>[r()*360,2+r()*55,r()*1.1+.3,r()])}
  PV.stars.forEach(([az,al,sz,tw])=>{const x=X(az);if(x<0||x>W)return;const y=(al-2)/55*Math.min(yHz,H);if(y<0||y>yHz-6)return;c.globalAlpha=pal.stars*(.35+tw*.65);c.fillStyle='#fff';c.fillRect(x,y,sz,sz)});c.globalAlpha=1}
 // the sun (or the moon side of the sky at night)
 if(sun.el>-1.5){const sxp=X(sun.az),syp=Y(sun.el);if(sxp>-60&&sxp<W+60){const r0=Math.max(6,sx*.55),sg=c.createRadialGradient(sxp,syp,0,sxp,syp,r0*7);sg.addColorStop(0,'rgba(255,236,200,.9)');sg.addColorStop(.15,'rgba(255,210,160,.35)');sg.addColorStop(1,'rgba(255,190,140,0)');c.fillStyle=sg;c.beginPath();c.arc(sxp,syp,r0*7,0,7);c.fill();c.fillStyle=sun.el<6?'#ffd9b0':'#fff7e8';c.beginPath();c.arc(sxp,syp,r0,0,7);c.fill()}}
 // ridges, far to near
 const NBd=PV.lay.length;
 for(let b=NBd-1;b>=0;b--){const L=PV.lay[b],LH=PV.layH[b],f0=b/(NBd-1),col=pvMix(pal.near,pal.far,Math.pow(f0,.8)),pts=[];
  for(let x=-2;x<=W+2;x+=2){const az=(PV.hd+(x-W/2)/sx+720)%360,f=az*2,i=Math.floor(f)%PV.NA,j=(i+1)%PV.NA,u=f-Math.floor(f),v=L[i]*(1-u)+L[j]*u,h=LH[i]*(1-u)+LH[j]*u;pts.push([x,v<-60?H+5:Y(v),h])}
  c.beginPath();pts.forEach(([x,y],k)=>k?c.lineTo(x,y):c.moveTo(x,y));c.lineTo(W+2,H+5);c.lineTo(-2,H+5);c.closePath();
  const cg=c.createLinearGradient(0,top,0,H);cg.addColorStop(0,col);cg.addColorStop(1,pvMix(pal.near,'#000000',.35));c.fillStyle=cg;c.fill();
  // snow on the high ridges: a band under the skyline that thickens with height
  if(b>0){const zs=Math.min(1.6,sy/16)*(1-f0*.6);c.beginPath();pts.forEach(([x,y],k)=>k?c.lineTo(x,y):c.moveTo(x,y));
   for(let k=pts.length-1;k>=0;k--){const [x,y,h]=pts[k],az=PV.hd+(x-W/2)/sx,jag=.55+.3*Math.sin(az*1.9+b)+.15*Math.sin(az*7.3+b*2);c.lineTo(x,y+Math.max(0,Math.min(16,(h-4800)/90))*zs*jag)}c.closePath();
   c.fillStyle=pal.snow;c.globalAlpha=.78-f0*.45;c.fill()}
  c.beginPath();pts.forEach(([x,y],k)=>k?c.lineTo(x,y):c.moveTo(x,y));c.strokeStyle=pvMix(col,'#ffffff',.35);c.globalAlpha=b?.5:.15;c.lineWidth=1;c.stroke();c.globalAlpha=1}
 // haze line at the true horizon
 // peaks
 const vis=pvVis(),inV=vis.map(q=>({q,x:X(q.az),y:Y(q.ang)})).filter(o=>o.x>-20&&o.x<W+20);PV.hits=[];
 const rows=[...Array(ROWS)].map(()=>[]),order=inV.slice().sort((a,b)=>(b.q===PV.sel)-(a.q===PV.sel)||a.q.p.t-b.q.p.t||b.q.p.e-a.q.p.e),lab=[];
 order.forEach(o=>{const p=o.q.p;c.font='600 13px Inter,sans-serif';const nm=short(p.n),w1=c.measureText(nm).width;c.font='500 11px Inter,sans-serif';const sub=`${fmt(p.e)} m · ${Math.round(o.q.dist/1000)} km`,w=Math.max(w1,c.measureText(sub).width)+14;
  const lx=Math.max(w/2+4,Math.min(W-w/2-4,o.x));
  for(let r=ROWS-1;r>=0;r--){if(o.y<10+r*RH+RH)continue;if(rows[r].every(s=>lx+w/2+6<s[0]||lx-w/2-6>s[1])){rows[r].push([lx-w/2,lx+w/2]);lab.push({o,r,lx,w,nm,sub});return}}});
 // leader lines first, then markers, then labels
 lab.forEach(l=>{const ly=10+l.r*RH+RH-4;c.strokeStyle=l.o.q===PV.sel?'rgba(255,138,101,.9)':'rgba(255,255,255,.28)';c.lineWidth=1;c.beginPath();c.moveTo(l.lx,ly);c.lineTo(l.o.x,Math.max(ly,l.o.y-7));c.stroke()});
 inV.forEach(o=>{const p=o.q.p,isS=o.q===PV.sel,s=Math.max(3.5,Math.min(7,3+(p.e-3000)/1100));
  if(isS){c.beginPath();c.arc(o.x,o.y,s+8,0,7);c.strokeStyle='rgba(255,138,101,.95)';c.lineWidth=2;c.stroke()}
  c.beginPath();c.moveTo(o.x,o.y-s);c.lineTo(o.x+s*.95,o.y+s*.65);c.lineTo(o.x-s*.95,o.y+s*.65);c.closePath();c.fillStyle=p.t===1?'#ff8a65':'#e8eef4';c.fill();c.lineWidth=1.2;c.strokeStyle='#0d0e10';c.stroke();
  PV.hits.push({q:o.q,x:o.x,y:o.y,r:16})});
 lab.forEach(l=>{const y0=10+l.r*RH,p=l.o.q.p,isS=l.o.q===PV.sel;
  const fade=isS?1:Math.max(.62,1-l.o.q.dist/600000);c.globalAlpha=fade;c.fillStyle=isS?'rgba(58,32,26,.95)':'rgba(10,11,16,.66)';c.beginPath();c.roundRect(l.lx-l.w/2,y0,l.w,RH-6,9);c.fill();if(isS){c.strokeStyle='#ff8a65';c.lineWidth=1;c.stroke()}
  c.textAlign='center';c.textBaseline='alphabetic';c.font='600 13px Inter,sans-serif';c.fillStyle=p.t===1?'#ffb59c':'#eceef1';c.fillText(l.nm,l.lx,y0+15);c.font='500 11px Inter,sans-serif';c.fillStyle='#a9b0ba';c.fillText(l.sub,l.lx,y0+28);c.globalAlpha=1;
  PV.hits.push({q:l.o.q,rect:[l.lx-l.w/2,y0,l.w,RH-6]})});
 // compass strip
 if(cc){const CW=cc.parentElement.clientWidth,CH=cc.parentElement.clientHeight;if(cc.width!==Math.round(CW*dpr)){cc.width=CW*dpr;cc.height=CH*dpr;cc.style.width=CW+'px';cc.style.height=CH+'px'}
  const k=cc.getContext('2d');k.setTransform(dpr,0,0,dpr,0,0);k.clearRect(0,0,CW,CH);const csx=CW/PV.fov,NAMES={0:'N',45:'NE',90:'E',135:'SE',180:'S',225:'SW',270:'W',315:'NW'};
  const a0=Math.floor((PV.hd-PV.fov/2)/5)*5;for(let a=a0;a<=PV.hd+PV.fov/2+5;a+=5){const x=CW/2+pvWrap(a-PV.hd)*csx,n=((a%360)+360)%360,big=n%45===0,mid=n%15===0;
   k.strokeStyle=big?'#eceef1':mid?'#7d848e':'#4a4f58';k.lineWidth=big?1.6:1;k.beginPath();k.moveTo(x,CH-4);k.lineTo(x,CH-(big?14:mid?10:6));k.stroke();
   if(big){k.font='700 13px Inter,sans-serif';k.textAlign='center';k.fillStyle=n===0?'#ff8a65':'#eceef1';k.fillText(NAMES[n],x,CH-19)}else if(mid&&csx*15>34){k.font='500 10px Inter,sans-serif';k.textAlign='center';k.fillStyle='#7d848e';k.fillText(n+'°',x,CH-19)}}
  vis.forEach(q=>{if(q.p.t!==1)return;const x=CW/2+pvWrap(q.az-PV.hd)*csx;if(x<0||x>CW)return;k.fillStyle='#ff8a65';k.beginPath();k.arc(x,CH-2,2,0,7);k.fill()});
  const hd=Math.round(PV.hd)%360;$('pvhd').textContent=`${pvCard(hd)} ${hd}°`}
}
const pvCard=a=>['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW','NNW'][Math.round(((a%360)+360)%360/22.5)%16];
function pvSelect(q){PV.sel=q;const card=$('pvcard');if(!q){card.hidden=true;$('pv').classList.remove('hassel');PV.dirty=true;return}
 const p=q.p,dh=p.e-PV.d.e,az=Math.round(q.az)%360;
 card.innerHTML=`<div class="pvci"><small>${p.t===1?'Icon · ':''}${esc(p.c)} · ${Math.abs(dh)<15?'about your height':dh>0?`${fmt(dh)} m higher than you`:`${fmt(-dh)} m below you`}</small><b>${esc(short(p.n))}</b><span>${fmt(p.e)} m · ${Math.round(q.dist/1000)} km · ${pvCard(az)} ${az}°</span></div><button class="pvcx" data-pv="unsel" aria-label="Clear">${ic('x')}</button>
  <div class="pvca"><button class="btn sm pri" data-pv="open">Details</button><button class="btn sm" data-pv="from">${ic('earth')}Look from there</button></div>`;
 card.hidden=false;$('pv').classList.add('hassel');PV.anim={t0:performance.now(),from:PV.hd,by:pvWrap(q.az-PV.hd)};PV.vel=0;PV.comp&&pvCompassOff();PV.dirty=true}
function pvEvents(cv){const ptr=new Map();let down=null,pinch=null;
 cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);ptr.set(e.pointerId,{x:e.clientX,y:e.clientY});PV.anim=null;PV.vel=0;PV.drag=true;
  if(ptr.size===1)down={x:e.clientX,y:e.clientY,t:performance.now(),lx:e.clientX,lt:performance.now(),moved:false};
  if(ptr.size===2){const [a,b]=[...ptr.values()];pinch={d:Math.hypot(a.x-b.x,a.y-b.y),f:PV.fov}}};
 cv.onpointermove=e=>{if(!ptr.has(e.pointerId))return;ptr.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(pinch&&ptr.size===2){const [a,b]=[...ptr.values()],dd=Math.hypot(a.x-b.x,a.y-b.y);PV.fov=Math.max(12,Math.min(120,pinch.f*pinch.d/Math.max(20,dd)));PV.dirty=true;if(down)down.moved=true;return}
  if(!down)return;const dx=e.clientX-down.lx,now=performance.now();if(Math.abs(e.clientX-down.x)>6||Math.abs(e.clientY-down.y)>6)down.moved=true;
  if(down.moved){if(PV.comp)pvCompassOff();const sx=cv.clientWidth/PV.fov;PV.hd=(PV.hd-dx/sx+360)%360;PV.vel=-dx/sx/Math.max(8,now-down.lt)*16;PV.dirty=true}down.lx=e.clientX;down.lt=now};
 const up=e=>{ptr.delete(e.pointerId);if(ptr.size<2)pinch=null;if(ptr.size)return;PV.drag=false;
  if(down&&!down.moved&&performance.now()-down.t<400){const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;let best=null,bd=1e9;
   (PV.hits||[]).forEach(h=>{if(h.rect){const [rx,ry,rw,rh]=h.rect;if(x>=rx&&x<=rx+rw&&y>=ry&&y<=ry+rh){best=h;bd=-1}}else{const dd=Math.hypot(h.x-x,h.y-y);if(dd<h.r&&dd<bd){best=h;bd=dd}}});
   PV.vel=0;pvSelect(best?best.q:null)}down=null};
 cv.onpointerup=up;cv.onpointercancel=up;
 cv.onwheel=e=>{e.preventDefault();if(e.ctrlKey||Math.abs(e.deltaY)>Math.abs(e.deltaX))PV.fov=Math.max(12,Math.min(120,PV.fov*Math.exp(e.deltaY*.0015)));else PV.hd=(PV.hd+e.deltaX*PV.fov/cv.clientWidth+360)%360;PV.dirty=true};
 const dlg=$('pv');
 dlg.onclick=e=>{const b=e.target.closest('[data-pv],[data-m],[data-k],[data-l]');if(!b){if(!e.target.closest('.pvpop')&&$('pvpop')&&!$('pvpop').hidden){$('pvpop').hidden=true}return}
  if(b.dataset.l){PV.light=b.dataset.l;$('pvl').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));if(b.dataset.l!=='now'&&b.dataset.l!=='night'){const s=pvSun();PV.anim={t0:performance.now(),from:PV.hd,by:pvWrap(s.az-PV.hd)}}PV.dirty=true;return}
  if(b.dataset.m){PV.mode=b.dataset.m;$('pvm').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));if(PV.sel&&!pvVis().includes(PV.sel))pvSelect(null);pvInfo();PV.dirty=true;return}
  if(b.dataset.k){PV.km=+b.dataset.k;$('pvk').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));if(PV.sel&&!pvVis().includes(PV.sel))pvSelect(null);pvInfo();PV.dirty=true;return}
  const a=b.dataset.pv;if(a==='pop'){const pp=$('pvpop');pp.hidden=!pp.hidden;b.setAttribute('aria-expanded',!pp.hidden);return}if(a==='zin'||a==='zout'){PV.zoomA={t0:performance.now(),from:PV.fov,to:Math.max(12,Math.min(120,PV.fov*(a==='zin'?.65:1.55)))};return}if(a==='close')pvClose();else if(a==='unsel')pvSelect(null);else if(a==='open'){const id=PV.sel.p.id;pvClose();openD(id)}else if(a==='from'){const p=PV.sel.p;panoSheet(p)}else if(a==='compass'){PV.comp?pvCompassOff():pvCompassOn()}};
 dlg.oncancel=e=>{e.preventDefault();pvClose()};
 if(!PV.rs){PV.rs=1;addEventListener('resize',()=>{PV.dirty=true})}}
function pvInfo(){const v=pvVis();$('pvs').textContent=`${fmt(PV.d.e)} m · ${v.length} ${v.length===1?'peak':'peaks'} in sight`}
function pvOri(e){let h=null;if(typeof e.webkitCompassHeading==='number')h=e.webkitCompassHeading;else if(e.absolute&&e.alpha!=null)h=360-e.alpha;if(h==null)return;
 const so=(screen.orientation&&screen.orientation.angle)||window.orientation||0;PV.tgt=((h+so)%360+360)%360;PV.gotOri=true}
async function pvCompassOn(){try{if(typeof DeviceOrientationEvent!=='undefined'&&typeof DeviceOrientationEvent.requestPermission==='function'){const r=await DeviceOrientationEvent.requestPermission();if(r!=='granted'){toast('Compass access was not allowed');return}}}catch(e){toast('Could not turn on the compass');return}
 if(typeof DeviceOrientationEvent==='undefined'){toast('No compass on this device');return}
 PV.comp=true;PV.gotOri=false;PV.vel=0;PV.anim=null;addEventListener('deviceorientationabsolute',pvOri,true);addEventListener('deviceorientation',pvOri,true);
 const b=document.querySelector('[data-pv=compass]');if(b)b.setAttribute('aria-pressed','true');toast('Point your phone at the mountains');
 setTimeout(()=>{if(PV.comp&&!PV.gotOri){pvCompassOff();toast('No compass reading on this device')}},2500)}
function pvCompassOff(){if(!PV.comp)return;PV.comp=false;PV.tgt=null;removeEventListener('deviceorientationabsolute',pvOri,true);removeEventListener('deviceorientation',pvOri,true);const b=document.querySelector('[data-pv=compass]');if(b)b.setAttribute('aria-pressed','false')}

/* ---------- 17 · photo story ---------- */
function story(d){let ov=$('story');if(!ov){ov=document.createElement('div');ov.id='story';ov.className='story';document.body.appendChild(ov)}
 const near=P.filter(p=>p.g===d.g&&p.id!==d.id&&p.t<=2).sort((a,b)=>gc0([a.lat,a.lon],[d.lat,d.lon])-gc0([b.lat,b.lon],[d.lat,d.lon])).slice(0,6);
 ov.innerHTML=`<button class="x sx" id="stx" aria-label="Close">${ic('x')}</button>
 <section class="s1"><div class="sbg" id="sbg">${d.kind==='peak'?peakArt(d,800,1200,{k:'s',cx:.5}):trekArt(d,800,1200)}</div><div class="sov"><small>${esc(d.r)} · ${esc(d.c)}</small><h2>${esc(d.n)}</h2><p>${esc(d.d)}</p><span class="scroll">Scroll ↓</span></div></section>
 <section class="s2"><div class="big2">${fmt(d.e)}<small> m</small></div><p>${d.kind==='peak'?'above sea level':'highest point on the trail'} · ${fmt(Math.round(d.e*3.28084))} ft</p><div class="sfacts">${d.kind==='trek'?`<div><b>${d.days}</b><span>days</span></div><div><b>${d.km}</b><span>km</span></div><div><b>${d.dif}/5</b><span>difficulty</span></div>`:`<div><b>${fmt(Math.round(dBl(d)))}</b><span>km from Bengaluru</span></div>${d.pr?`<div><b>${fmt(d.pr)}</b><span>m prominence</span></div>`:''}<div><b>${TIER[d.t]}</b><span>rank</span></div>`}</div></section>
 ${d.x?`<section class="s3"><p>${esc(d.x)}</p><small>From Wikipedia</small></section>`:''}
 ${d.kind==='trek'?`<section class="s4">${profileSVG(d)}</section>`:''}
 <section class="s5"><h3>Nearby</h3><div class="like">${near.map(p=>`<button data-id="${p.id}"><b>${esc(p.n)}</b><span>${p.kind==='peak'?fmt(p.e)+' m':p.days+'-day trek'}</span></button>`).join('')}</div><button class="btn pri" id="stdream">${ic('heart')}${marks[d.id]==='w'?'On your Dream list':'Add to Dream list'}</button></section>`;
 ov.classList.add('on');ov.scrollTop=0;document.body.style.overflow='hidden';if(d.pk)packURL(d).then(u=>{$('sbg').innerHTML=`<img src="${u}" alt="">`}).catch(()=>{});
 $('stx').onclick=()=>{ov.classList.remove('on');document.body.style.overflow=''};ov.querySelector('.s5 .like').onclick=e=>{const b=e.target.closest('button');if(b){ov.classList.remove('on');document.body.style.overflow='';openD(b.dataset.id)}};
 $('stdream').onclick=()=>{marks[d.id]='w';save();dock();buzz();$('stdream').innerHTML=`${ic('heart')}On your Dream list`}}

/* ---------- 18–19 · journal + badges ---------- */
let JDB=null;const jdb=()=>JDB||(JDB=new Promise((res,rej)=>{try{const r=indexedDB.open('summit-journal',1);r.onupgradeneeded=()=>r.result.createObjectStore('j',{keyPath:'k'});r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)}catch(e){rej(e)}}));
const jAll=()=>jdb().then(db=>new Promise(res=>{const out=[];db.transaction('j').objectStore('j').openCursor().onsuccess=e=>{const c=e.target.result;if(c){out.push(c.value);c.continue()}else res(out)}})).catch(()=>[]);
const jPut=v=>jdb().then(db=>new Promise(res=>{const tx=db.transaction('j','readwrite');tx.objectStore('j').put(v);tx.oncomplete=res}));
const jDel=k=>jdb().then(db=>new Promise(res=>{const tx=db.transaction('j','readwrite');tx.objectStore('j').delete(k);tx.oncomplete=res}));
function logSheet(d){const today=new Date().toISOString().slice(0,10);
 const dlg=sheet('lg',`${d.kind==='trek'?'I did':'I saw'} ${short(d.n)}`,`<label class="fld"><span>Date</span><input type="date" id="lgd" value="${today}"></label><label class="fld"><span>Notes</span><textarea id="lgn" rows="4" placeholder="Who you went with, the best moment, what you'd do differently"></textarea></label><label class="fld"><span>Photo</span><input type="file" id="lgp" accept="image/*"></label>`,`<button class="btn" data-close>Cancel</button><button class="btn pri" id="lgs">Save to journal</button>`);
 $('lgs').onclick=async()=>{const f=$('lgp').files[0];let blob=null;if(f){try{const bm=await createImageBitmap(f),sc=Math.min(1,1200/bm.width),c=document.createElement('canvas');c.width=bm.width*sc;c.height=bm.height*sc;c.getContext('2d').drawImage(bm,0,0,c.width,c.height);blob=await new Promise(r=>c.toBlob(r,'image/jpeg',.82))}catch(e){blob=f}}
  try{await jPut({k:Date.now()+'-'+d.id,id:d.id,date:$('lgd').value,notes:$('lgn').value,photo:blob})}catch(e){toast('Could not save on this device');return}marks[d.id]='b';save();dock();renderList();dlg.close();toast('Saved to your journal');buzz()}}
const BADGES=[['first','First steps','Log your first trek',(T)=>T.length>=1],['4k','High camp','Trek to 4,000 m',(T)=>T.some(t=>t.e>=4000)],['5k','Thin air','Trek to 5,000 m',(T)=>T.some(t=>t.e>=5000)],['pass','Pass hunter','Cross 3 passes',(T)=>T.filter(t=>/Pass|La\b|Col|Khal/.test(t.n)).length>=3],['bc','Base camper','Reach 2 base camps',(T)=>T.filter(t=>/Base Camp|BC/.test(t.n)).length>=2],['lake','Lake chaser','Reach 3 high lakes',(T)=>T.filter(t=>/Lake|Tal\b|Kund|Tso|Lakes/.test(t.n)).length>=3],['100','Century','Walk 100 km of trails',(T)=>T.reduce((a,t)=>a+t.km,0)>=100],['500','Long haul','Walk 500 km of trails',(T)=>T.reduce((a,t)=>a+t.km,0)>=500],['3c','Border crosser','Trek in 3 countries',(T)=>new Set(T.map(t=>t.c)).size>=3],['in3','Indian Himalaya','Trek in 3 Indian regions',(T)=>new Set(T.filter(t=>/India/.test(t.c)).map(t=>t.r)).size>=3],['8k','Giant spotter','Mark an 8,000er as seen',(T,Pk)=>Pk.some(p=>p.e>=8000)],['dream','Dreamer','Put 25 places on your Dream list',(T,Pk,W)=>W.length>=25]];
async function mine(){const W=P.filter(p=>marks[p.id]==='w'),B=P.filter(p=>marks[p.id]==='b'),T=B.filter(isTrek),Pk=B.filter(p=>!isTrek(p));const J=(await jAll()).sort((a,b)=>b.date.localeCompare(a.date));
 const kmT=T.reduce((a,t)=>a+t.km,0),hi=T.reduce((a,t)=>Math.max(a,t.e),0),gain=T.reduce((a,t)=>{const it=IT[t.n];if(!it)return a+Math.max(0,t.e-2000);let g=0;for(let i=1;i<it.length;i++){g+=Math.max(0,(it[i][2]||it[i][1])-it[i-1][1])}return a+g},0);
 const row=p=>`<button class="mrow" data-id="${p.id}"><span>${esc(p.n)}</span><em>${p.kind==='peak'?fmt(p.e)+' m':p.days+' days'}</em></button>`;
 const dlg=sheet('ts2','My mountains',`<div class="kpis"><div class="kpi"><b>${T.length}</b><span>treks done</span></div><div class="kpi"><b>${fmt(kmT)} km</b><span>walked</span></div><div class="kpi"><b>${hi?fmt(hi)+' m':'—'}</b><span>highest point reached</span></div><div class="kpi"><b>${fmt(gain)} m</b><span>climbed (approx.)</span></div></div>
 <div class="lbl">${ic('crown')}Badges · ${BADGES.filter(b=>b[3](T,Pk,W)).length}/${BADGES.length}</div><div class="badges">${BADGES.map(([k,t,x,f])=>`<div class="badge2 ${f(T,Pk,W)?'on':''}"><i>${ic(f(T,Pk,W)?'crown':'flag')}</i><b>${t}</b><span>${x}</span></div>`).join('')}</div>
 <div class="lbl">${ic('book')}Journal</div>${J.length?J.map(j=>{const p=byId[j.id];return `<div class="jent" data-k="${esc(j.k)}">${j.photo?`<img data-k="${esc(j.k)}" alt="">`:''}<div><b>${esc(p?p.n:'Removed entry')}</b><small>${esc(j.date)}</small><p>${esc(j.notes||'')}</p><button class="jdel" data-del="${esc(j.k)}">Delete</button></div></div>`}).join(''):'<p class="muted">Tap “I did this” on any trek to start your journal.</p>'}
 <div class="lbl">${ic('heart')}Dream list · ${W.length}</div>${W.length?W.map(row).join(''):'<p class="muted">Swipe right in Discover, or tap Dream on any place.</p>'}
 <div class="lbl">${ic('check')}Been there · ${B.length}</div>${B.length?B.map(row).join(''):'<p class="muted">Nothing yet.</p>'}
 <div class="lbl">${ic('earth')}Offline</div><p class="muted" id="offs">Save the app and all photos on this device so it works on the trail with no signal.</p><button class="btn" id="offb">${ic('check')}Save for offline</button>`,`<button class="btn pri" data-close>Done</button>`);
 J.forEach(j=>{if(j.photo){const im=dlg.querySelector(`img[data-k="${CSS.escape(j.k)}"]`);if(im)im.src=URL.createObjectURL(j.photo)}});
 dlg.onclick=async e=>{if(e.target===dlg||e.target.closest('[data-close]')){dlg.close();return}const r=e.target.closest('.mrow');if(r){dlg.close();openD(r.dataset.id);return}const del=e.target.closest('[data-del]');if(del){await jDel(del.dataset.del);mine()}};
 $('offb').onclick=saveOffline}
$('bt').onclick=mine;

/* ---------- 20 · offline ---------- */
async function saveOffline(){if(!('serviceWorker' in navigator)||!navigator.serviceWorker.controller&&location.protocol!=='https:'){toast('Offline saving works on the GitHub site, opened in a browser');return}
 try{await navigator.serviceWorker.ready;const c=await caches.open('summit-img');const urls=[...P.filter(p=>p.pk).flatMap(p=>[PH(p),PHS(p)])];let k=0;const todo=urls.slice();const worker=async()=>{while(todo.length){const u=todo.shift();try{if(!(await c.match(u)))await c.add(u)}catch(e){}k++;if(k%20==0||k===urls.length)$('offs').textContent=`Saving photos… ${k}/${urls.length}`}};await Promise.all([1,2,3,4,5,6].map(worker));$('offs').textContent='Saved. The app and all photos now work offline on this device.';toast('Saved for offline')}catch(e){toast('Could not save offline here')}}
if('serviceWorker' in navigator&&location.protocol==='https:'&&!/claude\.ai|claudeusercontent/.test(location.host)){try{const had=!!navigator.serviceWorker.controller;let done=false;navigator.serviceWorker.addEventListener('controllerchange',()=>{if(had&&!done){done=true;location.reload()}});navigator.serviceWorker.register('sw.js',{updateViaCache:'none'}).then(r=>{r.update().catch(()=>{});document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')r.update().catch(()=>{})})}).catch(()=>{})}catch(e){}}

nature();
window.SA={P,openD,st,apply,get F(){return F},byId};
