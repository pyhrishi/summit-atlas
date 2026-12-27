/* ===================== Trekker & mountaineer features, part 2 =====================
   live weather windows · real trail data · offline trail map + GPS trek mode · climbing mode · next-trek hub · safety */
const slugOf=n=>n.normalize('NFKD').replace(/[^\x00-\x7f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');
const lsGet=(k,d)=>{try{const v=localStorage.getItem(k);return v?JSON.parse(v):d}catch(e){return d}};
const lsSet=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const kmFmt=k=>k<10?k.toFixed(1):fmt(k);
const naismith=(km,up)=>km/4+up/600;
const hm=h=>{let H=Math.floor(h),M=Math.round((h-H)*60/5)*5;if(M===60){H++;M=0}return H?`${H} h${M?` ${M} min`:''}`:`${Math.max(5,M)} min`};

/* ---------- trail data (built by tools/trails.py in GitHub Actions) ---------- */
const TRAIL={};
function loadTrail(d){if(!isTrek(d))return Promise.resolve(null);const s=slugOf(d.n);if(TRAIL[s])return TRAIL[s];
 return TRAIL[s]=fetch(`data/trails/${s}.json?v=${DATA.v}`).then(r=>r.ok?r.json():null).then(T=>{if(T){T.slug=s;prepTrail(T,d)}return T}).catch(()=>null)}
function prepTrail(T,d){const R=T.route;T.cum=[0];for(let i=1;i<R.length;i++)T.cum.push(T.cum[i-1]+gc0(R[i-1],R[i]));T.len=T.cum.at(-1);
 // give the 3D view and fly-through the real route
 if(R.length>2&&!d.pts0){d.pts0=d.pts;const step=Math.max(1,Math.floor(R.length/80));d.pts=R.filter((_,i)=>i%step===0).concat([R.at(-1)])}}
/* elevation at a route distance, from the DEM profile */
function profAt(T,km){const P_=T.prof;if(!P_||!P_.length)return null;let i=0;while(i<P_.length-1&&P_[i+1][0]<km)i++;const a=P_[i],b=P_[Math.min(P_.length-1,i+1)];if(b[0]===a[0])return a[1];return a[1]+(b[1]-a[1])*(km-a[0])/(b[0]-a[0])}
function climbBetween(T,k0,k1){const P_=T.prof;if(!P_)return[0,0];let up=0,dn=0,prev=profAt(T,k0);for(const [k,h] of P_){if(k<=k0||k>=k1)continue;if(h>prev)up+=h-prev;else dn+=prev-h;prev=h}const e=profAt(T,k1);if(e>prev)up+=e-prev;else dn+=prev-e;return[up,dn]}

/* real elevation profile with stop markers */
const routedOK=T=>{const [a,b]=(T.routed||'0/1').split('/').map(Number);return !b||a/b>=.6};
function realProfileSVG(T,d){const P_=T.prof;if(!P_||P_.length<3)return '';const W=380,H=180,x0=40,y0=18,w=W-x0-14,h=H-y0-36,L=P_.at(-1)[0]||1;
 const hs=P_.map(p=>p[1]),pad=Math.min(300,Math.max(40,(Math.max(...hs)-Math.min(...hs))*.25)),maxY=Math.max(...hs)+pad,minY=Math.max(0,Math.min(...hs)-pad),X=k=>x0+k/L*w,Y=v=>y0+h-(v-minY)/(maxY-minY)*h;
 const line='M'+P_.map(p=>X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1)).join('L');let s=`<svg viewBox="0 0 ${W} ${H}" class="prof" role="img" aria-label="Elevation profile along the route"><defs><linearGradient id="rp${T.slug}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff8a65" stop-opacity=".4"/><stop offset="1" stop-color="#ff8a65" stop-opacity="0"/></linearGradient></defs>`;
 if(maxY>3500){const z=Y(Math.max(minY,3500));s+=`<rect x="${x0}" y="${y0}" width="${w}" height="${Math.max(0,z-y0)}" fill="#f2b25e" opacity=".07"/><line x1="${x0}" x2="${x0+w}" y1="${z}" y2="${z}" stroke="#f2b25e" stroke-opacity=".45" stroke-dasharray="3 4"/>`}
 const span=maxY-minY,step=span>3000?1000:span>1200?500:span>500?200:span>200?100:50;for(let v=Math.ceil(minY/step)*step;v<maxY;v+=step)s+=`<line x1="${x0}" x2="${x0+w}" y1="${Y(v)}" y2="${Y(v)}" stroke="#ffffff" stroke-opacity=".05"/><text x="${x0-6}" y="${Y(v)+4}" text-anchor="end" font-size="10" fill="#6d747e">${step<500?fmt(v):(v/1000).toFixed(v%1000?1:0)+'k'}</text>`;
 const kstep=L>100?25:L>40?10:L>15?5:L>5?2:L>2?1:.5;for(let k=kstep;k<L;k+=kstep)s+=`<text x="${X(k)}" y="${y0+h+14}" text-anchor="middle" font-size="10" fill="#6d747e">${k}</text>`;
 s+=`<path d="${line}L${X(L)} ${Y(minY)}L${X(0)} ${Y(minY)}Z" fill="url(#rp${T.slug})"/><path d="${line}" fill="none" stroke="#ff8a65" stroke-width="2" stroke-linejoin="round"/>`;
 const seen=new Set(),hasDays=(T.wps||[]).some(w=>w.day>0);(T.wps||[]).forEach(wp=>{if((hasDays&&wp.day==null)||wp.k==='rest'||seen.has(wp.km))return;seen.add(wp.km);const v=profAt(T,wp.km);s+=`<circle cx="${X(wp.km)}" cy="${Y(v)}" r="3.2" fill="#eceef1"/>`});
 const top=P_.reduce((a,b)=>b[1]>a[1]?b:a);s+=`<text x="${Math.min(Math.max(X(top[0]),x0+30),x0+w-30)}" y="${Y(top[1])-8}" text-anchor="middle" font-size="12" font-weight="600" fill="#ffd7c8">${fmt(top[1])} m</text>`;
 s+=`<text x="${x0}" y="${H-4}" font-size="10" fill="#6d747e">km along the real route · dots are ${hasDays?'overnight stops':'places on the way'}</text></svg>`;
 if(!routedOK(T))return s+'<p class="fine2">Parts of this route are not yet mapped on OpenStreetMap, so the line crosses terrain directly; heights along it are indicative only.</p>';return s+`<div class="kpis tk"><div class="kpi"><b>${kmFmt(T.km)} km</b><span>route length</span></div><div class="kpi"><b>↑${fmt(T.gain||0)} m</b><span>total climb</span></div><div class="kpi"><b>↓${fmt(T.loss||0)} m</b><span>total descent</span></div></div>`}

function stopsHTML(T,d){const it=IT[d.n];if(!T.days||!it)return '';return `<ol class="itin stops">${T.days.map((x,i)=>{const wp=T.wps[i+1],st=it[i];return `<li><b>Day ${x.d}</b><span>${esc(st?st[0]:wp.n)}${wp&&wp.m?'':' <small class="aprx">location approx.</small>'}</span><em>${x.km>=.3?`${kmFmt(x.km)} km · ↑${fmt(x.up)} ↓${fmt(x.dn)} m · ${hm(naismith(x.km,x.up))} walking`:'Stay put / side hike'}${st?` · sleep ${fmt(st[1])} m`:''}</em></li>`}).join('')}</ol><p class="fine2">Distances and climbs measured on the OpenStreetMap trail and terrain data; walking times use Naismith's rule (4 km/h plus 1 h per 600 m up) — add breaks and altitude slowdowns.</p>`}

/* ---------- live weather (Open-Meteo, no key) ---------- */
const WXC={0:['Clear','sun'],1:['Mostly clear','sun'],2:['Partly cloudy','cloud'],3:['Overcast','cloud'],45:['Fog','fog'],48:['Rime fog','fog'],51:['Drizzle','rain'],53:['Drizzle','rain'],55:['Drizzle','rain'],56:['Freezing drizzle','rain'],57:['Freezing drizzle','rain'],61:['Rain','rain'],63:['Rain','rain'],65:['Heavy rain','rain'],66:['Freezing rain','rain'],67:['Freezing rain','rain'],71:['Snow','snow'],73:['Snow','snow'],75:['Heavy snow','snow'],77:['Snow grains','snow'],80:['Showers','rain'],81:['Showers','rain'],82:['Violent showers','rain'],85:['Snow showers','snow'],86:['Heavy snow showers','snow'],95:['Thunderstorm','storm'],96:['Thunderstorm, hail','storm'],99:['Thunderstorm, hail','storm']};
const WXI={sun:'<svg viewBox="0 0 24 24" class="wi"><circle cx="12" cy="12" r="4.5" fill="#f2c46b"/><g stroke="#f2c46b" stroke-width="2" stroke-linecap="round"><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></g></svg>',cloud:'<svg viewBox="0 0 24 24" class="wi"><path d="M7 18h10a4 4 0 0 0 .4-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 18z" fill="#aeb6c1"/></svg>',fog:'<svg viewBox="0 0 24 24" class="wi"><g stroke="#aeb6c1" stroke-width="2" stroke-linecap="round"><path d="M4 9h16M3 13h18M5 17h14"/></g></svg>',rain:'<svg viewBox="0 0 24 24" class="wi"><path d="M7 14h10a4 4 0 0 0 .4-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 14z" fill="#8d97a5"/><g stroke="#6fb3ff" stroke-width="2" stroke-linecap="round"><path d="M8 17l-1 3M12 17l-1 3M16 17l-1 3"/></g></svg>',snow:'<svg viewBox="0 0 24 24" class="wi"><path d="M7 13h10a4 4 0 0 0 .4-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 13z" fill="#aeb6c1"/><g fill="#eaf2ff"><circle cx="8" cy="17" r="1.4"/><circle cx="12" cy="19.5" r="1.4"/><circle cx="16" cy="17" r="1.4"/></g></svg>',storm:'<svg viewBox="0 0 24 24" class="wi"><path d="M7 13h10a4 4 0 0 0 .4-8 5.5 5.5 0 0 0-10.6 1.5A3.3 3.3 0 0 0 7 13z" fill="#7f8896"/><path d="M12 13l-2.5 5h3l-1.5 4 4-6h-3l1.5-3z" fill="#f2c46b"/></svg>'};
const pLevels=[[1500,850],[3000,700],[4200,600],[5600,500],[7200,400],[9200,300]];
function hpaFor(m){let a=pLevels[0],b=pLevels.at(-1);for(let i=0;i<pLevels.length-1;i++)if(m>=pLevels[i][0]&&m<=pLevels[i+1][0]){a=pLevels[i];b=pLevels[i+1];break}if(m<=pLevels[0][0])return[pLevels[0][1],pLevels[0][1],0];if(m>=b[0])return[b[1],b[1],0];return[a[1],b[1],(m-a[0])/(b[0]-a[0])]}
async function wxPoints(d){const pts=[];
 if(isTrek(d)){const T=await loadTrail(d),it=IT[d.n];
  if(T&&T.wps&&T.wps.length>1){const w0=T.wps[0];pts.push({n:'Trailhead',lat:w0.lat,lon:w0.lon,e:w0.ele||T.prof?.[0]?.[1]||Math.round(d.e*.55)});
   let hiS=null;(T.wps||[]).forEach(w=>{if(w.sleep&&(!hiS||w.sleep>hiS.sleep))hiS=w});if(hiS)pts.push({n:`Highest camp · ${short(hiS.n)}`,lat:hiS.lat,lon:hiS.lon,e:hiS.sleep});
   const top=(T.prof||[]).reduce((a,b)=>b[1]>(a?a[1]:-1)?b:a,null);if(top){let best=T.route[0],bd=1e9;T.route.forEach((p,i)=>{const dd=Math.abs(T.cum[i]-top[0]);if(dd<bd){bd=dd;best=p}});pts.push({n:'High point',lat:best[0],lon:best[1],e:Math.max(top[1],d.e)})}}
  else{const p0=d.pts0?d.pts0[0]:d.pts[0];pts.push({n:'Trailhead',lat:p0[0],lon:p0[1],e:Math.round(it?it[0][1]:d.e*.6)});pts.push({n:'High point',lat:d.lat,lon:d.lon,e:d.e})}}
 else{const C=CLIMB[d.n];if(C&&C.c&&C.c.length>1)pts.push({n:short(C.c[0][0]),lat:d.lat-.03,lon:d.lon,e:C.c[0][1]});else pts.push({n:'Base (4,000 m)',lat:d.lat-.05,lon:d.lon,e:Math.min(4500,d.e-1500)});pts.push({n:'Summit',lat:d.lat,lon:d.lon,e:d.e})}
 return pts.filter(p=>p.e>0)}
async function fetchWx(d){const key='wx:'+d.id,c=lsGet(key,null);if(c&&Date.now()-c.t<45*60e3)return c;const pts=await wxPoints(d);
 const levels=[...new Set(pts.flatMap(p=>hpaFor(p.e).slice(0,2)))];const hv=['freezing_level_height','wind_speed_10m','wind_gusts_10m',...levels.flatMap(l=>[`wind_speed_${l}hPa`,`temperature_${l}hPa`])].join(',');
 const u=`https://api.open-meteo.com/v1/forecast?latitude=${pts.map(p=>p.lat.toFixed(3)).join(',')}&longitude=${pts.map(p=>p.lon.toFixed(3)).join(',')}&elevation=${pts.map(p=>Math.round(p.e)).join(',')}&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum,precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max,sunrise,sunset&hourly=${hv}&timezone=auto&forecast_days=7&wind_speed_unit=kmh`;
 try{const r=await fetch(u);if(!r.ok)throw 0;let j=await r.json();if(!Array.isArray(j))j=[j];const out={t:Date.now(),pts,days:j.map((x,i)=>wxDays(x,pts[i]))};lsSet(key,out);return out}
 catch(e){if(c)return{...c,stale:1};throw e}}
function wxDays(x,pt){const D=x.daily,Hh=x.hourly,[l1,l2,f]=hpaFor(pt.e),useP=pt.e>=3800;
 return D.time.map((t,i)=>{const hrs=Hh.time.map((ht,k)=>[ht,k]).filter(([ht])=>ht.startsWith(t)&&+ht.slice(11,13)>=6&&+ht.slice(11,13)<=18).map(a=>a[1]);
  const mx=(arr)=>arr?Math.max(...hrs.map(k=>arr[k]??0)):null,mn=(arr)=>arr?Math.min(...hrs.map(k=>arr[k]??99)):null;
  let wind=D.wind_speed_10m_max[i],gust=D.wind_gusts_10m_max[i];if(useP){const a=Hh[`wind_speed_${l1}hPa`],b=Hh[`wind_speed_${l2}hPa`];if(a&&b){wind=mx(a)*(1-f)+mx(b)*f;gust=Math.max(gust||0,wind*1.3)}}
  let tmin=D.temperature_2m_min[i],tmax=D.temperature_2m_max[i];
  const fz=Hh.freezing_level_height?Math.round(hrs.reduce((a,k)=>a+(Hh.freezing_level_height[k]||0),0)/Math.max(1,hrs.length)):null;
  const chill=wind>4.8?13.12+.6215*tmin-11.37*Math.pow(wind,.16)+.3965*tmin*Math.pow(wind,.16):tmin;
  const snow=D.snowfall_sum[i]||0,pr=D.precipitation_sum[i]||0,pp=D.precipitation_probability_max?D.precipitation_probability_max[i]:null,code=D.weather_code[i];
  const why=[];let lv=0;const bump=(l,t)=>{lv=Math.max(lv,l);why.push(t)};
  const wl=pt.e>=7000?[35,55]:pt.e>=5000?[30,50]:[30,50];
  if(wind>=wl[1])bump(2,`very windy (${Math.round(wind)} km/h)`);else if(wind>=wl[0])bump(1,`windy (${Math.round(wind)} km/h)`);
  if(gust>=80)bump(2,`gusts ${Math.round(gust)} km/h`);
  if(snow>=10)bump(2,`heavy snow (${Math.round(snow)} cm)`);else if(snow>=2)bump(1,`snow (${Math.round(snow)} cm)`);
  if(!snow&&pr>=15)bump(2,`heavy rain (${Math.round(pr)} mm)`);else if(!snow&&pr>=4)bump(1,`rain (${Math.round(pr)} mm)`);
  if(code>=95)bump(2,'thunderstorms');
  if(chill<=-35)bump(2,`wind chill ${Math.round(chill)}°`);else if(chill<=-22)bump(1,`wind chill ${Math.round(chill)}°`);
  return{t,code,tmin,tmax,wind,gust,snow,pr,pp,fz,chill,lv,why,sr:D.sunrise[i],ss:D.sunset[i]}})}
function wxWindow(days){const L=days.map(d=>typeof d==="number"?d:d.lv);let best=null;for(let i=0;i<L.length;i++){if(L[i]>0)continue;let j=i;while(j+1<L.length&&L[j+1]===0)j++;if(!best||j-i>best[1]-best[0])best=[i,j];i=j}return best}
const dname=(t,i)=>i===0?'Today':i===1?'Tmrw':new Date(t+'T12:00').toLocaleDateString('en-IN',{weekday:'short'});
async function wxRender(d,box,sel=0){box.innerHTML='<div class="wxload"><div class="ln"></div><div class="ln" style="width:70%"></div></div>';
 let W;try{W=await fetchWx(d)}catch(e){box.innerHTML='<p class="muted">Live weather needs a connection. It will appear here when you are online.</p>';return}
 const draw=k=>{const days=W.days[k],pt=W.pts[k],win=wxWindow(days.slice(0,7)),worst=Math.max(...W.days.map(ds=>ds[0].lv));
  // overall verdict across all points for each day
  const all=days.map((_,i)=>Math.max(...W.days.map(ds=>ds[i]?ds[i].lv:0)));const aw=wxWindow(all);
  box.innerHTML=`<div class="wxv lv${all[0]}"><b>${all[0]===0?'Good to go today':all[0]===1?'Go with care today':'Not a good day up high'}</b><span>${aw?`Best window: ${aw[0]===aw[1]?dname(days[aw[0]].t,aw[0]):dname(days[aw[0]].t,aw[0])+'–'+dname(days[aw[1]].t,aw[1])}`:'No clear window in the next 7 days'}${W.stale?' · showing saved forecast':''}</span></div>
  <div class="chips wxp">${W.pts.map((p,i)=>`<button class="chip" data-wp="${i}" aria-pressed="${i===k}">${esc(p.n)} · ${fmt(p.e)} m</button>`).join('')}</div>
  <div class="wxs">${days.map((x,i)=>{const c=WXC[x.code]||['—','cloud'];return `<div class="wxd lv${x.lv}" title="${esc(x.why.join(', ')||'Fine')}"><span class="dn">${dname(x.t,i)}</span>${WXI[c[1]]}<b>${Math.round(x.tmax)}°</b><span class="tl">${Math.round(x.tmin)}°</span><span class="wd">${Math.round(x.wind)}<small> km/h</small></span>${x.snow>=.5?`<span class="sn">${Math.round(x.snow)} cm</span>`:x.pr>=1?`<span class="rn">${Math.round(x.pr)} mm</span>`:'<span class="sn"> </span>'}<i></i></div>`}).join('')}</div>
  <div class="wxn">${days[0].why.length?`<span><b>Today at ${fmt(pt.e)} m:</b> ${esc(days[0].why.join(', '))}.</span>`:`<span><b>Today at ${fmt(pt.e)} m:</b> ${esc((WXC[days[0].code]||['Fine'])[0].toLowerCase())}, feels like ${Math.round(days[0].chill)}° at dawn.</span>`}${days[0].fz?`<span>Freezing level ≈ ${fmt(Math.round(days[0].fz/100)*100)} m</span>`:''}<span>Sunrise ${days[0].sr.slice(11)} · sunset ${days[0].ss.slice(11)}</span></div>
  <p class="fine2">Forecast from Open-Meteo, adjusted to each height${pt.e>=3800?'; wind from the pressure level at that altitude':''}. Mountain weather changes fast — check again the evening before.</p>`;
  box.querySelectorAll('[data-wp]').forEach(b=>b.onclick=()=>draw(+b.dataset.wp))};
 draw(Math.min(sel,W.pts.length-1))}

/* ---------- climbing mode ---------- */
let PMETA=null;const peakMeta=()=>PMETA||(PMETA=fetch('data/peakmeta.json?v='+DATA.v).then(r=>r.ok?r.json():{}).catch(()=>({})));
function climbClass(d){const C=CLIMB[d.n];if(C)return C.g;if(d.e>=8000)return '8,000 m expedition';if(d.e>=7000)return 'Major high-altitude expedition';if(d.e>=6000)return 'Expedition peak — permit, glacier skills and a guide';if(d.e>=5000)return 'High peak — usually glaciated, needs mountaineering skills';if(d.e>=3500)return 'Mountain — route difficulty varies';return 'Hill or mountain walk'}
function pushSVG(C,d){const c=C.c.map(x=>[x[0],/^(summit|uhuru|west summit)/i.test(x[0])?Math.max(x[1],d.e):x[1]]);const W=640,H=200,x0=44,w=W-x0-16,y0=28,h=H-y0-40,mn=Math.min(...c.map(x=>x[1]))-300,mx=Math.max(...c.map(x=>x[1]))+200,X=i=>x0+i/(c.length-1)*w,Y=v=>y0+h-(v-mn)/(mx-mn)*h;
 let s=`<svg viewBox="0 0 ${W} ${H}" class="prof" role="img" aria-label="Camps on the normal route">`;
 const line='M'+c.map((x,i)=>`${X(i)} ${Y(x[1])}`).join('L');s+=`<path d="${line}L${X(c.length-1)} ${y0+h}L${X(0)} ${y0+h}Z" fill="#a9d4f2" fill-opacity=".12"/><path d="${line}" fill="none" stroke="#a9d4f2" stroke-width="2.2"/>`;
 [5000,6000,7000,8000].filter(v=>v>mn&&v<mx).forEach(v=>{s+=`<line x1="${x0}" x2="${x0+w}" y1="${Y(v)}" y2="${Y(v)}" stroke="#fff" stroke-opacity=".06"/><text x="${x0-6}" y="${Y(v)+4}" text-anchor="end" font-size="10" fill="#6d747e">${v/1000}k</text>`});
 if(mx>7900){const z=Y(8000);s+=`<text x="${x0+4}" y="${z-4}" font-size="10" fill="#ff8a65">death zone</text>`}
 c.forEach((x,i)=>{const top=i===c.length-1;s+=`<circle cx="${X(i)}" cy="${Y(x[1])}" r="${top?5:4}" fill="${top?'#ff8a65':'#eceef1'}"/><text x="${X(i)}" y="${Y(x[1])-10}" text-anchor="${i===0?'start':top?'end':'middle'}" font-size="11" fill="#eceef1" font-weight="600">${fmt(x[1])}</text><text x="${X(i)}" y="${y0+h+16+(i%2)*12}" text-anchor="${i===0?'start':top?'end':'middle'}" font-size="10" fill="#9aa1ab">${esc(x[0].length>18?x[0].slice(0,17)+'…':x[0])}</text>`});
 return s+'</svg>'}
async function climbHTML(d,box){const C=CLIMB[d.n],M=(await peakMeta())[d.q]||{};let h='';
 if(C&&C.ok===false)h+=`<div class="acheck warn"><b>${esc(C.g)}</b><span>${esc(C.note||'')}</span></div>`;
 else if(C){h+=`<div class="crt"><small>Normal route</small><b>${esc(C.r)}</b><span>${esc(C.g)}</span></div>`;
  h+=`<div class="cchips">${C.s?`<span>${ic('cal')}${esc(C.s)}</span>`:''}${C.days?`<span>${ic('clock')}${C.days>1?'~'+C.days+' days':'1 day'}</span>`:''}${C.cost?`<span>${ic('book')}${C.cost[2]==='INR'?'₹':C.cost[2]==='EUR'?'€':C.cost[2]==='CHF'?'CHF ':'US$'}${fmt(C.cost[0])}–${fmt(C.cost[1])} guided</span>`:''}${C.o2?`<span>${ic('gauge')}Oxygen: ${esc(C.o2)}</span>`:''}</div>`;
  if(C.c&&C.c.length>1)h+=pushSVG(C,d);
  if(C.sk)h+=`<div class="permits"><div><b>Skills you need</b><span>${esc(C.sk)}</span></div>${C.note?`<div><b>Good to know</b><span>${esc(C.note)}</span></div>`:''}</div>`}
 else h+=`<div class="crt"><small>Climbing</small><b>${esc(climbClass(d))}</b><span>No curated route notes yet for this peak.</span></div>`;
 const facts=[];if(M.fa)facts.push(['First ascent',new Date(M.fa).getFullYear()+(M.by&&M.by.length?' · '+M.by.slice(0,3).join(', '):'')]);if(d.pr)facts.push(['Prominence',fmt(d.pr)+' m']);if(M.iso)facts.push(['Isolation',fmt(M.iso)+' km']);if(M.rg)facts.push(['Range',M.rg]);
 if(facts.length)h+=`<div class="rows2">${facts.map(([a,b])=>`<div><span>${a}</span><b>${esc(b)}</b></div>`).join('')}</div>`;
 const near=P.filter(t=>isTrek(t)).map(t=>[t,Math.min(...(t.pts0||t.pts).map(p=>gc0(p,[d.lat,d.lon])))]).filter(x=>x[1]<45).sort((a,b)=>a[1]-b[1]).slice(0,3);
 const nearPk=P.filter(p=>p.kind==='peak'&&p.id!==d.id&&CLIMB[p.n]&&CLIMB[p.n].ok!==false&&gc0([p.lat,p.lon],[d.lat,d.lon])<70).slice(0,4);
 if(near.length||nearPk.length)h+=`<div class="like">${near.map(([t,k])=>`<button data-id="${t.id}"><b>${esc(t.n)}</b><span>Trek · ${Math.round(k)} km away</span></button>`).join('')}${nearPk.map(p=>`<button data-id="${p.id}"><b>${esc(p.n)}</b><span>Climb · ${fmt(p.e)} m</span></button>`).join('')}</div>`;
 h+='<p class="fine2">Typical figures for planning; routes, camp heights, fees and conditions change. Confirm with your operator and the permit office.</p>';
 box.innerHTML=h;box.querySelectorAll('.like button').forEach(b=>b.onclick=()=>openD(b.dataset.id,1))}

/* ---------- safety ---------- */
const RESCUE=[[/Nepal/,[['Police','100'],['Tourist Police','1144'],['Ambulance','102']]],[/India/,[['Emergency','112'],['Ambulance','108'],['Police','100']]],[/Bhutan/,[['Ambulance','112'],['Police','113']]],[/Pakistan/,[['Rescue','1122'],['Police','15']]],[/China|Tibet/,[['Police','110'],['Ambulance','120']]],[/Tanzania|Kenya|Russia|Georgia|Argentina|Chile|France|Italy|Switzerland|Austria|Germany|Spain|Turkey|Iran/,[['Emergency','112']]],[/United States|Canada/,[['Emergency','911']]]];
const rescueFor=d=>{const r=RESCUE.find(([re])=>re.test(d.c||''));return r?r[1]:[['Emergency','112']]};
async function shareLoc(d){toast('Getting your location…');navigator.geolocation?navigator.geolocation.getCurrentPosition(async p=>{const {latitude:la,longitude:lo,altitude:al,accuracy:ac}=p.coords;const txt=`I'm on ${d?d.n:'a trek'} at ${la.toFixed(5)}, ${lo.toFixed(5)}${al?` (${Math.round(al)} m)`:''}, ±${Math.round(ac)} m, ${new Date().toLocaleString('en-IN')}. Map: https://maps.google.com/?q=${la.toFixed(5)},${lo.toFixed(5)}`;
 if(navigator.share){try{await navigator.share({text:txt});return}catch(e){}}location.href='sms:?&body='+encodeURIComponent(txt)},()=>toast('Location unavailable — check GPS permission'),{enableHighAccuracy:true,timeout:20000}):toast('No GPS on this device')}
async function safetySheet(d){const T=isTrek(d)?await loadTrail(d):null,R=rescueFor(d),med=(T&&T.med)||[];
 sheet('saf',`Safety · ${short(d.n)}`,`<button class="sos" id="sfs">${ic('pin')}Share my location</button>
 <div class="lbl">Emergency numbers · ${esc(d.c)}</div><div class="calls">${R.map(([l,n])=>`<a href="tel:${n}"><b>${n}</b><span>${l}</span></a>`).join('')}</div>
 <p class="muted">Phone signal is patchy in the mountains. A satellite messenger works everywhere, and helicopter rescue needs insurance that covers the height you are going to.</p>
 ${med.length?`<div class="lbl">Nearest help to the route</div>${med.slice(0,9).map(m=>`<div class="medr"><i class="m-${m.t}">${m.t==='heli'?'H':m.t==='air'?'✈':'+'}</i><div><b>${esc(m.n)}</b><span>${{heli:'Helipad',air:'Airstrip',hosp:'Hospital',clinic:'Health post'}[m.t]} · ${m.km<1?'on the route':kmFmt(m.km)+' km from the route'}</span></div>${m.ph?`<a class="btn" href="tel:${esc(m.ph)}">Call</a>`:''}<a class="btn" target="_blank" rel="noopener" href="https://maps.google.com/?q=${m.lat},${m.lon}">Map</a></div>`).join('')}<p class="fine2">From OpenStreetMap; small health posts may be seasonal.</p>`:''}
 <div class="lbl">Altitude sickness · know the signs</div>
 <div class="ams"><div class="a1"><b>AMS — slow down</b><span>Headache plus nausea, tiredness, dizziness or poor sleep. Do not go higher; rest. If it gets worse, go down.</span></div>
 <div class="a3"><b>HACE — go down now</b><span>Confusion, unusual behaviour, stumbling (cannot walk heel-to-toe in a line), severe headache, drowsiness.</span></div>
 <div class="a3"><b>HAPE — go down now</b><span>Breathless at rest, wet or frothy cough, chest tightness, blue lips, much slower than others.</span></div></div>
 <ul class="rules"><li>Above 3,000 m, sleep no more than 300–500 m higher each night.</li><li>Take a rest day every 3–4 days, or every 1,000 m gained.</li><li>Climb high, sleep low. Drink enough, skip alcohol.</li><li>Never go up with symptoms. Never leave someone with symptoms alone.</li><li>Going down 500–1,000 m is the treatment that works.</li></ul>
 <p class="fine2">General guidance, not medical advice. Talk to a doctor about altitude medication before you go.</p>`,`<button class="btn pri" data-close>Done</button>`);$('sfs').onclick=()=>shareLoc(d)}

/* ---------- offline trail map + GPS trek mode ---------- */
const mercY=lat=>{const s=Math.sin(Math.max(-85,Math.min(85,lat))*Math.PI/180);return Math.log((1+s)/(1-s))/2};
function mkProj(T){const b=T.dem?T.dem.b:T.bbox,[s,w,n,e]=b,yN=mercY(n),yS=mercY(s);const W=T.dem?T.dem.w:900,H=T.dem?T.dem.h:Math.max(200,Math.round(900*(yN-yS)/((e-w)*Math.PI/180)));
 return{W,H,x:lon=>(lon-w)/(e-w)*W,y:lat=>(yN-mercY(lat))/(yN-yS)*H,lon:x=>w+x/W*(e-w),lat:y=>{const m=yN-y/H*(yN-yS);return Math.atan(Math.sinh(m))*180/Math.PI},mpp:(e-w)*111320*Math.cos((n+s)/2*Math.PI/180)/W}}
const RAMP=[[0,[38,52,44]],[1200,[52,66,52]],[2400,[78,82,64]],[3400,[104,96,80]],[4300,[124,118,112]],[5000,[150,150,156]],[5600,[214,220,228]],[7000,[246,248,252]]];
const rampC=h=>{let i=0;while(i<RAMP.length-1&&h>RAMP[i+1][0])i++;const a=RAMP[i],b=RAMP[Math.min(RAMP.length-1,i+1)],f=b[0]===a[0]?0:Math.max(0,Math.min(1,(h-a[0])/(b[0]-a[0])));return[0,1,2].map(k=>a[1][k]+(b[1][k]-a[1][k])*f)};
function heightsFrom(img){const c=document.createElement('canvas');c.width=img.width;c.height=img.height;const x=c.getContext('2d',{willReadFrequently:true});x.drawImage(img,0,0);const px=x.getImageData(0,0,c.width,c.height).data,Hf=new Float32Array(c.width*c.height);for(let i=0;i<Hf.length;i++)Hf[i]=px[i*4]*256+px[i*4+1]+px[i*4+2]/256-32768;return Hf}
function baseLayer(Hf,W,H,mpp){const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d'),im=x.createImageData(W,H),o=im.data,az=315*Math.PI/180,al=45*Math.PI/180,Lx=-Math.sin(az)*Math.cos(al)*-1,Ly=-Math.cos(az)*Math.cos(al),Lz=Math.sin(al),zf=1.6;
 for(let j=0;j<H;j++)for(let i=0;i<W;i++){const k=j*W+i,l=Hf[j*W+Math.max(0,i-1)],r=Hf[j*W+Math.min(W-1,i+1)],u=Hf[Math.max(0,j-1)*W+i],dn=Hf[Math.min(H-1,j+1)*W+i],dzdx=(r-l)/(2*mpp)*zf,dzdy=(dn-u)/(2*mpp)*zf,nl=Math.hypot(dzdx,dzdy,1),sh=Math.max(0,(-dzdx*-Math.SQRT1_2*Math.cos(al)+-dzdy*-Math.SQRT1_2*Math.cos(al)+Lz)/nl);
  const c_=rampC(Hf[k]),m=.38+.82*sh;o[k*4]=Math.min(255,c_[0]*m);o[k*4+1]=Math.min(255,c_[1]*m);o[k*4+2]=Math.min(255,c_[2]*m);o[k*4+3]=255}
 x.putImageData(im,0,0);return c}
function contours(Hf,W,H,step){const P2={minor:new Path2D(),major:new Path2D()},lab=[];const mn=Math.min(...Hf.filter((_,i)=>i%97===0)),mx=Math.max(...Hf.filter((_,i)=>i%97===0));
 for(let lv=Math.ceil(mn/step)*step;lv<mx;lv+=step){const tgt=lv%(step*5)===0?P2.major:P2.minor;let cnt=0;
  for(let j=0;j<H-1;j++)for(let i=0;i<W-1;i++){const a=Hf[j*W+i],b=Hf[j*W+i+1],c=Hf[(j+1)*W+i+1],d=Hf[(j+1)*W+i];const idx=(a>lv?8:0)|(b>lv?4:0)|(c>lv?2:0)|(d>lv?1:0);if(idx===0||idx===15)continue;
   const t=(p,q)=>(lv-p)/(q-p),top=[i+t(a,b),j],rgt=[i+1,j+t(b,c)],bot=[i+t(d,c),j+1],lft=[i,j+t(a,d)];const seg=(p,q)=>{tgt.moveTo(p[0],p[1]);tgt.lineTo(q[0],q[1])};
   switch(idx){case 1:case 14:seg(lft,bot);break;case 2:case 13:seg(bot,rgt);break;case 3:case 12:seg(lft,rgt);break;case 4:case 11:seg(top,rgt);break;case 5:seg(lft,top);seg(bot,rgt);break;case 6:case 9:seg(top,bot);break;case 7:case 8:seg(lft,top);break;case 10:seg(top,rgt);seg(lft,bot);break}
   if(tgt===P2.major&&++cnt%900===450)lab.push([i,j,lv])}}
 P2.lab=lab;return P2}
const PCOL={place:'#e9e2d6',hut:'#ffb74d',camp:'#9ccc65',pass:'#ff8a65',water:'#64b5f6',lake:'#64b5f6',view:'#ce93d8',check:'#ef5350',air:'#b0bec5',peak:'#eceef1',food:'#ffcc80'};
async function trailMap(d,autoStart=false){const T=await loadTrail(d);if(!T){toast('The trail map for this trek is still being built');return}
 let ov=$('tmap');if(!ov){ov=document.createElement('div');ov.id='tmap';ov.className='tmap';document.body.appendChild(ov)}
 ov.innerHTML=`<canvas id="tmc"></canvas><div class="tmh"><button class="x" id="tmx" aria-label="Close">${ic('x')}</button><div><b>${esc(d.n)}</b><span id="tms">${kmFmt(T.km)} km · ↑${fmt(T.gain||0)} m${T.dem?'':' · no terrain for this long route'}</span></div><button class="x" id="tml" aria-label="Map layers">${ic('layers')}</button></div>
 <div class="tmb"><div class="tmc"><button id="tmme" aria-label="Centre on me">${ic('pin')}</button><button id="tmfit" aria-label="Fit route">${ic('reset')}</button></div>
 <div class="tmp" id="tmp"></div></div><div class="tmlay" id="tmlay" hidden></div>`;
 ov.classList.add('on');document.body.style.overflow='hidden';
 const cv=$('tmc'),ctx=cv.getContext('2d'),pj=mkProj(T);let dpr=Math.min(2,devicePixelRatio||1),VW=0,VH=0;
 const lay=lsGet('tmlay',{contour:1,paths:1,pois:1,labels:1,hill:1});
 // geometry in map-pixel space
 const P2=arr=>{const p=new Path2D();arr.forEach(l=>{l.forEach((q,i)=>i?p.lineTo(pj.x(q[1]),pj.y(q[0])):p.moveTo(pj.x(q[1]),pj.y(q[0])))});return p};
 const G={route:P2([T.route]),p:P2(T.paths?.p||[]),t:P2(T.paths?.t||[]),r:P2(T.paths?.r||[]),river:P2(T.river||[]),water:P2(T.water||[]),glacier:P2(T.glacier||[])};
 let base=null,CT=null;
 if(T.dem){const img=new Image();img.src=`data/trails/${T.slug}.webp?v=${DATA.v}`;img.decode().then(()=>{const Hf=heightsFrom(img);T._H=Hf;base=baseLayer(Hf,pj.W,pj.H,pj.mpp);CT=contours(Hf,pj.W,pj.H,pj.mpp<25?50:100);dirty=true}).catch(()=>{})}
 const view={s:1,tx:0,ty:0};let dirty=true;
 const fit=(pad=40)=>{let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;T.route.forEach(q=>{const x=pj.x(q[1]),y=pj.y(q[0]);x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)});const bh=$('tmp').offsetHeight||160;view.s=Math.min((VW-pad*2)/Math.max(1,x1-x0),(VH-bh-pad*2-60)/Math.max(1,y1-y0));view.tx=VW/2-(x0+x1)/2*view.s;view.ty=(VH-bh+50)/2-(y0+y1)/2*view.s;dirty=true};
 const size=()=>{VW=ov.clientWidth;VH=ov.clientHeight;cv.width=VW*dpr;cv.height=VH*dpr;cv.style.width=VW+'px';cv.style.height=VH+'px';dirty=true};size();fit();
 const toS=(lat,lon)=>[pj.x(lon)*view.s+view.tx,pj.y(lat)*view.s+view.ty];
 let gps=null,track=lsGet('trk:'+d.id,[]),rec=false,watch=null,lock=null,lastWarn=0;
 const draw=()=>{dirty=false;ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#14161a';ctx.fillRect(0,0,cv.width,cv.height);
  ctx.setTransform(dpr*view.s,0,0,dpr*view.s,dpr*view.tx,dpr*view.ty);const lw=w=>w/view.s;
  if(base&&lay.hill){ctx.imageSmoothingEnabled=view.s<3;ctx.drawImage(base,0,0)}
  ctx.fillStyle='rgba(236,244,255,.55)';ctx.fill(G.glacier);ctx.strokeStyle='rgba(180,210,240,.5)';ctx.lineWidth=lw(.8);ctx.stroke(G.glacier);
  ctx.fillStyle='#3d78b6';ctx.fill(G.water);ctx.strokeStyle='#4f8fd0';ctx.lineWidth=lw(1.1);ctx.stroke(G.river);
  if(CT&&lay.contour){ctx.strokeStyle='rgba(20,16,10,.28)';ctx.lineWidth=lw(.6);if(view.s>1.4)ctx.stroke(CT.minor);ctx.strokeStyle='rgba(20,16,10,.5)';ctx.lineWidth=lw(1);ctx.stroke(CT.major)}
  if(lay.paths){ctx.setLineDash([lw(4),lw(3)]);ctx.strokeStyle='rgba(255,255,255,.55)';ctx.lineWidth=lw(1);ctx.stroke(G.p);ctx.setLineDash([]);ctx.strokeStyle='rgba(255,236,200,.5)';ctx.lineWidth=lw(1.3);ctx.stroke(G.t);ctx.strokeStyle='rgba(255,250,240,.75)';ctx.lineWidth=lw(2);ctx.stroke(G.r)}
  ctx.lineJoin='round';ctx.lineCap='round';ctx.strokeStyle='rgba(20,10,8,.7)';ctx.lineWidth=lw(6.5);ctx.stroke(G.route);ctx.strokeStyle='#ff8a65';ctx.lineWidth=lw(3.6);ctx.stroke(G.route);
  if(track.length>1){const p=new Path2D();track.forEach((q,i)=>i?p.lineTo(pj.x(q[1]),pj.y(q[0])):p.moveTo(pj.x(q[1]),pj.y(q[0])));ctx.strokeStyle='#4fc3f7';ctx.lineWidth=lw(3);ctx.stroke(p)}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.font='600 11px Inter,sans-serif';ctx.textAlign='center';
  if(CT&&lay.contour&&lay.labels&&view.s>1){ctx.fillStyle='rgba(30,24,16,.75)';ctx.font='10px Inter,sans-serif';CT.lab.forEach(([i,j,lv])=>{const x=i*view.s+view.tx,y=j*view.s+view.ty;if(x>0&&y>0&&x<VW&&y<VH)ctx.fillText(fmt(lv),x,y)})}
  const placed=[];const free=(x,y,w)=>{if(placed.some(p=>Math.abs(p[0]-x)<(w+p[2])/2+4&&Math.abs(p[1]-y)<14))return false;placed.push([x,y,w]);return true};
  if(lay.pois)(T.pois||[]).forEach(po=>{const [x,y]=toS(po.lat,po.lon);if(x<-20||y<-20||x>VW+20||y>VH+20)return;const imp=po.t==='pass'||po.t==='hut'||po.t==='lake'||po.t==='camp'||(po.t==='place'&&po.pl!=='isolated_dwelling'),minS=imp?0:2.2;if(view.s<minS)return;
   ctx.fillStyle=PCOL[po.t]||'#ddd';ctx.strokeStyle='#14161a';ctx.lineWidth=1.5;ctx.beginPath();if(po.t==='pass'){ctx.moveTo(x,y-5);ctx.lineTo(x+5,y+4);ctx.lineTo(x-5,y+4);ctx.closePath()}else if(po.t==='water'){ctx.arc(x,y,3,0,7)}else ctx.arc(x,y,po.t==='place'?3.2:4,0,7);ctx.fill();ctx.stroke();
   if(lay.labels&&po.n&&/[A-Za-z]/.test(po.n)&&(view.s>1.6||po.t==='pass'||po.t==='lake')){const t=po.n+(po.t==='pass'&&po.ele?` ${fmt(po.ele)} m`:'');ctx.font=`${po.t==='place'?500:600} 11px Inter,sans-serif`;const w=ctx.measureText(t).width;if(free(x,y-10,w)){ctx.lineWidth=3;ctx.strokeStyle='rgba(15,16,18,.85)';ctx.strokeText(t,x,y-9);ctx.fillStyle=PCOL[po.t]||'#ddd';ctx.fillText(t,x,y-9)}}});
  const wpSeen=new Set();(T.wps||[]).forEach((wp,i)=>{if(wp.k==='rest')return;const key=wp.lat.toFixed(4)+wp.lon.toFixed(4);const [x,y]=toS(wp.lat,wp.lon);const first=!wpSeen.has(key);wpSeen.add(key);if(!first)return;
   ctx.fillStyle=i===0?'#9ccc65':'#fff3ee';ctx.strokeStyle='#ff8a65';ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(x,y,9,0,7);ctx.fill();ctx.stroke();ctx.fillStyle='#1a0f0c';ctx.font='700 10px Inter,sans-serif';ctx.fillText(i===0?'S':String(wp.day??i),x,y+3.5);
   if(lay.labels){const t=short(wp.n);ctx.font='600 12px Inter,sans-serif';const w=ctx.measureText(t).width;if(free(x,y+20,w)){ctx.lineWidth=3.5;ctx.strokeStyle='rgba(15,16,18,.9)';ctx.strokeText(t,x,y+22);ctx.fillStyle='#fff';ctx.fillText(t,x,y+22)}}});
  if(gps){const [x,y]=toS(gps.lat,gps.lon),r=Math.max(10,gps.acc/pj.mpp*view.s);ctx.fillStyle='rgba(79,195,247,.15)';ctx.beginPath();ctx.arc(x,y,r,0,7);ctx.fill();ctx.fillStyle='#4fc3f7';ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.beginPath();ctx.arc(x,y,7,0,7);ctx.fill();ctx.stroke();
   if(gps.hd!=null&&!isNaN(gps.hd)){ctx.save();ctx.translate(x,y);ctx.rotate(gps.hd*Math.PI/180);ctx.fillStyle='#4fc3f7';ctx.beginPath();ctx.moveTo(0,-17);ctx.lineTo(6,-9);ctx.lineTo(-6,-9);ctx.fill();ctx.restore()}}
  // scale bar
  const m=pj.mpp/view.s*90,nice=[50,100,200,500,1000,2000,5000,10000,20000].find(v=>v>=m*.6)||m,px=nice/(pj.mpp/view.s);ctx.fillStyle='rgba(15,16,18,.7)';ctx.fillRect(12,VH-($('tmp').offsetHeight||0)-34,px+16,22);ctx.strokeStyle='#eceef1';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(20,VH-($('tmp').offsetHeight||0)-18);ctx.lineTo(20+px,VH-($('tmp').offsetHeight||0)-18);ctx.stroke();ctx.fillStyle='#eceef1';ctx.font='10px Inter';ctx.textAlign='left';ctx.fillText(nice>=1000?nice/1000+' km':nice+' m',22,VH-($('tmp').offsetHeight||0)-21)};
 let raf=0;const tick=()=>{raf=requestAnimationFrame(tick);if(dirty)draw()};tick();
 // gestures
 const ptr=new Map();let pinch=null,lastTap=0;
 cv.addEventListener('pointerdown',e=>{cv.setPointerCapture(e.pointerId);ptr.set(e.pointerId,{x:e.clientX,y:e.clientY});if(ptr.size===2){const [a,b]=[...ptr.values()];pinch={d:Math.hypot(a.x-b.x,a.y-b.y),s:view.s,m:{x:(a.x+b.x)/2,y:(a.y+b.y)/2}}}
  const now=performance.now();if(ptr.size===1&&now-lastTap<300)zoomAt(e.clientX,e.clientY,2);lastTap=now});
 cv.addEventListener('pointermove',e=>{const p=ptr.get(e.pointerId);if(!p)return;if(ptr.size===1){view.tx+=e.clientX-p.x;view.ty+=e.clientY-p.y;follow=false;dirty=true}p.x=e.clientX;p.y=e.clientY;
  if(ptr.size===2&&pinch){const [a,b]=[...ptr.values()],dd=Math.hypot(a.x-b.x,a.y-b.y),m={x:(a.x+b.x)/2,y:(a.y+b.y)/2},ns=Math.max(.2,Math.min(40,pinch.s*dd/pinch.d)),k=ns/view.s;view.tx=m.x-(pinch.m.x-view.tx)*k;view.ty=m.y-(pinch.m.y-view.ty)*k;view.s=ns;pinch.m=m;follow=false;dirty=true}});
 const up=e=>{ptr.delete(e.pointerId);if(ptr.size<2)pinch=null};cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
 const zoomAt=(x,y,k)=>{const ns=Math.max(.2,Math.min(40,view.s*k));k=ns/view.s;view.tx=x-(x-view.tx)*k;view.ty=y-(y-view.ty)*k;view.s=ns;dirty=true};
 cv.addEventListener('wheel',e=>{e.preventDefault();zoomAt(e.clientX,e.clientY,Math.exp(-e.deltaY*.0015))},{passive:false});
 const ro=new ResizeObserver(()=>{size();dirty=true});ro.observe(ov);
 // dense route for progress
 const dense=[],dcum=[];for(let i=0;i<T.route.length;i++){dense.push(T.route[i]);dcum.push(T.cum[i])}
 const nearestOnRoute=(la,lo)=>{let best=1e9,bk=0,bi=0;const cl=Math.cos(la*Math.PI/180);for(let i=0;i<dense.length-1;i++){const a=dense[i],b=dense[i+1],ax=(a[1]-lo)*cl,ay=a[0]-la,bx=(b[1]-lo)*cl,by=b[0]-la,dx=bx-ax,dy=by-ay,L=dx*dx+dy*dy,t=L?Math.max(0,Math.min(1,-(ax*dx+ay*dy)/L)):0,x=ax+dx*t,y=ay+dy*t,dd=Math.hypot(x,y)*111.32;if(dd<best){best=dd;bk=dcum[i]+(dcum[i+1]-dcum[i])*t;bi=i}}return{off:best,km:bk,i:bi}};
 let follow=false,progKm=null;
 const panel=()=>{const el=$('tmp');if(!el)return;let h='';
  if(gps){const n=nearestOnRoute(gps.lat,gps.lon);progKm=n.km;const alt=T._H?null:null;const hereH=gps.alt!=null?Math.round(gps.alt):Math.round(profAt(T,n.km)||0);
   const next=(T.wps||[]).find(w=>w.day!=null&&w.km>n.km+.15&&w.k!=='rest')||null;const end=T.km;
   if(n.off>.35){h+=`<div class="offr">${ic('route')}<b>Off route</b><span>${n.off<1?Math.round(n.off*1000)+' m':kmFmt(n.off)+' km'} from the trail</span></div>`;if(Date.now()-lastWarn>60000&&n.off>.5){lastWarn=Date.now();navigator.vibrate&&navigator.vibrate([200,100,200])}}
   if(next){const [up,dn]=climbBetween(T,n.km,next.km),dk=next.km-n.km;const stg=IT[d.n]&&IT[d.n][next.day-1];h+=`<div class="nx"><small>Next stop · Day ${next.day}${stg?' · '+esc(stg[0]):''}</small><b>${esc(short(next.n))}</b><div class="nxs"><span><b>${kmFmt(dk)}</b> km</span><span><b>↑${fmt(up)}</b> ↓${fmt(dn)} m</span><span><b>${hm(naismith(dk,up))}</b></span>${next.sleep?`<span>sleep <b>${fmt(next.sleep)}</b> m</span>`:''}</div></div>`}
   else h+=`<div class="nx"><small>Route</small><b>${n.km>=end-.3?'You have reached the end':'Last stretch'}</b></div>`;
   h+=`<div class="gstat"><span>Here <b>${fmt(hereH)} m</b></span><span>Done <b>${kmFmt(n.km)}</b> / ${kmFmt(end)} km</span><span>±${Math.round(gps.acc)} m</span></div>`+coachHTML(T,d,n.km)}
  else h+=`<div class="nx"><small>Trail map</small><b>${plu(((T.wps||[]).some(w=>w.day>0)?(T.wps||[]).filter(w=>w.day!=null&&w.k!=='rest').length:(T.wps||[]).filter(w=>w.k!=='start').length)||1,'stop')} · ${kmFmt(T.km)} km</b><div class="nxs"><span>↑<b>${fmt(T.gain||0)}</b> m</span><span>High point <b>${fmt(T.hi||d.e)}</b> m</span><span>${plu((T.pois||[]).filter(p=>p.t==='water').length,'water point')}</span></div></div>`+coachRoute(T);
  h+=`<div class="tma">${rec?`<button class="btn" id="tmstop">${ic('flag')}Finish & save</button>`:`<button class="btn pri" id="tmgo">${ic('foot')}${gps?'Record my trek':'Start trek'}</button>`}<button class="btn" id="tmoff">${ic('check')}Offline</button><button class="btn" id="tmgpx">${ic('route')}GPX</button><button class="btn" id="tmsos">${ic('pin')}Safety</button></div><button class="btn ckbtn" id="tmchk">${ic('gauge')}Altitude check-in</button>`;
  if(rec)h+=`<p class="fine2">Recording ${track.length} points · keep the screen on; phones pause web GPS when locked.</p>`;
  el.innerHTML=h;
  const go=$('tmgo');if(go)go.onclick=()=>startGPS(true);const sp=$('tmstop');if(sp)sp.onclick=finish;$('tmoff').onclick=saveTrekOffline;$('tmgpx').onclick=gpx;$('tmsos').onclick=()=>safetySheet(d);$('tmchk').onclick=()=>{const n=gps?nearestOnRoute(gps.lat,gps.lon):null,nx=n&&(T.wps||[]).find(w=>w.day!=null&&w.km>n.km+.15&&w.sleep);checkSheet(d,nx?nx.sleep:(gps&&gps.alt)||null)};dirty=true};
 const startGPS=(record)=>{if(!navigator.geolocation){toast('No GPS on this device');return}if(record){rec=true;wake()}
  if(watch==null)watch=navigator.geolocation.watchPosition(p=>{const c=p.coords;gps={lat:c.latitude,lon:c.longitude,acc:c.accuracy||30,alt:c.altitude,hd:c.heading};
   if(rec&&c.accuracy<60){const last=track.at(-1);if(!last||gc0(last,[c.latitude,c.longitude])>.012){track.push([+c.latitude.toFixed(6),+c.longitude.toFixed(6),c.altitude!=null?Math.round(c.altitude):null,Date.now()]);if(track.length%5===0)lsSet('trk:'+d.id,track)}}
   if(follow){const [x,y]=toS(gps.lat,gps.lon);view.tx+=VW/2-x;view.ty+=(VH-($('tmp').offsetHeight||0))/2-y}panel()},e=>{toast(e.code===1?'Allow location to use trek mode':'Waiting for GPS…')},{enableHighAccuracy:true,maximumAge:5000,timeout:30000});
  follow=true;panel()};
 const wake=async()=>{try{lock=await navigator.wakeLock.request('screen')}catch(e){}};document.addEventListener('visibilitychange',()=>{if(rec&&document.visibilityState==='visible')wake()});
 const finish=async()=>{rec=false;try{lock&&lock.release()}catch(e){}lsSet('trk:'+d.id,track);let km=0,up=0;for(let i=1;i<track.length;i++){km+=gc0(track[i-1],track[i]);const a=track[i-1][2],b=track[i][2];if(a!=null&&b!=null&&b>a)up+=b-a}
  try{await jPut({k:Date.now()+'-'+d.id,id:d.id,date:new Date().toISOString().slice(0,10),notes:`Recorded on the trail: ${kmFmt(km)} km, ↑${fmt(up)} m.`,track,km,up,photo:null})}catch(e){}
  marks[d.id]='b';save();dock();toast('Saved to your journal');track=[];lsSet('trk:'+d.id,[]);panel()};
 const gpx=()=>{const pts=track.length>1?track:T.route;const body=`<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Summits" xmlns="http://www.topografix.com/GPX/1/1"><metadata><name>${esc(d.n)}</name></metadata>${(T.wps||[]).filter(w=>w.k!=='rest').map(w=>`<wpt lat="${w.lat}" lon="${w.lon}"><name>${esc(w.day!=null?`Day ${w.day}: ${w.n}`:w.n)}</name>${w.ele?`<ele>${w.ele}</ele>`:''}</wpt>`).join('')}<trk><name>${esc(d.n)}${track.length>1?' (my track)':''}</name><trkseg>${pts.map(p=>`<trkpt lat="${p[0]}" lon="${p[1]}">${p[2]!=null&&track.length>1?`<ele>${p[2]}</ele>`:''}</trkpt>`).join('')}</trkseg></trk></gpx>`;
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type:'application/gpx+xml'}));a.download=slugOf(d.n)+'.gpx';a.click();toast('GPX downloaded')};
 const saveTrekOffline=async()=>{if(!('caches' in window)){toast('Offline storage is not available here');return}try{const c=await caches.open('summit-trails');const urls=[`data/trails/${T.slug}.json?v=${DATA.v}`,`texts.json?v=${DATA.v}`];if(T.dem)urls.push(`data/trails/${T.slug}.webp?v=${DATA.v}`);await c.addAll(urls);const ci=await caches.open('summit-img');for(const p of [d,...P.filter(p=>p.pk&&gc0([p.lat,p.lon],[d.lat,d.lon])<40)]){if(p.pk)for(const u of [PH(p),PHS(p)]){try{if(!(await ci.match(u)))await ci.add(u)}catch(e){}}}lsSet('off2:'+d.id,Date.now());toast('Map, route and photos saved for offline');hub()}catch(e){toast('Could not save offline')}};
 // layers
 $('tml').onclick=()=>{const L=$('tmlay');L.hidden=!L.hidden;L.innerHTML=[['hill','Terrain shading'],['contour','Contours'],['paths','Other paths'],['pois','Huts, water, passes'],['labels','Labels']].map(([k,l])=>`<label class="tick"><input type="checkbox" data-l="${k}" ${lay[k]?'checked':''}><span>${l}</span></label>`).join('');L.querySelectorAll('input').forEach(i=>i.onchange=()=>{lay[i.dataset.l]=i.checked?1:0;lsSet('tmlay',lay);dirty=true})};
 $('tmme').onclick=()=>{if(!gps){startGPS(false);return}follow=true;const [x,y]=toS(gps.lat,gps.lon);view.tx+=VW/2-x;view.ty+=(VH-($('tmp').offsetHeight||0))/2-y;if(view.s<3)zoomAt(VW/2,(VH-($('tmp').offsetHeight||0))/2,3/view.s);dirty=true};
 $('tmfit').onclick=()=>fit();
 $('tmx').onclick=()=>{if(rec&&!confirm('Stop recording? Your track so far is kept.'))return;cancelAnimationFrame(raf);ro.disconnect();if(watch!=null)navigator.geolocation.clearWatch(watch);try{lock&&lock.release()}catch(e){}lsSet('trk:'+d.id,track);ov.classList.remove('on');document.body.style.overflow=''};
 panel();setTimeout(()=>{fit()},30);if(autoStart)startGPS(true)}

/* ---------- my next trek (home hub) ---------- */
const NEXT=()=>lsGet('next',null);
function setNext(d,start){lsSet('next',{id:d.id,start});hub();toast('Set as your next trek')}
async function hub(){let sec=$('hub');if(!sec){sec=document.createElement('section');sec.id='hub';sec.setAttribute('aria-label','Your next trek');const w=document.querySelector('.wrap');w.insertBefore(sec,w.firstChild)}
 const N=NEXT(),d=N&&byId[N.id];if(!d){sec.hidden=true;return}sec.hidden=false;
 const start=new Date(N.start+'T06:00'),days=Math.ceil((start-new Date())/864e5),it=IT[d.n],tdays=(it||[]).length||d.days;
 const pk=lsGet('pack:'+d.id,{}),G=packingOf(d),tot=G.reduce((a,g)=>a+g[1].length,0),pd=Object.values(pk).filter(Boolean).length,tr=lsGet('train:'+d.id,{}),tw=lsGet('trainw:'+d.id,0),td=Object.values(tr).filter(Boolean).length;
 const ring=(v,c)=>`<svg viewBox="0 0 36 36" class="ring"><circle cx="18" cy="18" r="15" fill="none" stroke="#2c2f35" stroke-width="4"/><circle cx="18" cy="18" r="15" fill="none" stroke="${c}" stroke-width="4" stroke-linecap="round" pathLength="100" stroke-dasharray="${Math.max(0,Math.min(100,v))} 100" transform="rotate(-90 18 18)"/></svg>`;
 const off=lsGet('off2:'+d.id,0);
 sec.innerHTML=`<div class="hubc"><div class="hubt"><div><small>Your next ${isTrek(d)?'trek':'climb'}</small><h2>${esc(d.n)}</h2><span>${start.toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})} · ${dys(tdays)} · ${fmt(d.e)} m</span></div><div class="cd"><b>${days>0?days:days>-tdays?'On':'Done'}</b><span>${days>0?'days to go':days>-tdays?'the trail now':''}</span></div></div>
 <div class="hubg"><button data-h="fit">${ring(tw?td/tw*100:0,'#f2b25e')}<b>${tw?Math.round(td/tw*100)+'%':'Start'}</b><span>Training</span></button><button data-h="pack">${ring(pd/tot*100,'#6fd3a6')}<b>${Math.round(pd/tot*100)}%</b><span>Packed</span></button><button data-h="map">${ring(off?100:0,'#4fc3f7')}<b>${off?'Saved':'Save'}</b><span>Offline map</span></button><button data-h="saf">${ring(100,'#ef5350')}<b>SOS</b><span>Safety</span></button></div>
 <div class="hubw" id="hubw"></div><div class="hubb"><button class="btn" data-h="open">${ic('book')}Details</button><button class="btn" data-h="plan">${ic('cal')}Plan</button><button class="btn pri" data-h="trail">${ic('route')}Trail map</button><button class="x hx" data-h="clear" aria-label="Remove next trek">${ic('x')}</button></div></div>`;
 sec.onclick=e=>{const b=e.target.closest('[data-h]');if(!b)return;const a=b.dataset.h;if(a==='fit')fitSheet(d);else if(a==='pack')packSheet(d);else if(a==='saf')safetySheet(d);else if(a==='open')openD(d.id);else if(a==='plan')planSheet(d);else if(a==='trail'||a==='map')trailMap(d);else if(a==='clear'){lsSet('next',null);hub()}};
 const w=$('hubw');if(days<=15&&days>-tdays){try{const W=await fetchWx(d),k=W.pts.length-1,ds=W.days[k],i0=Math.max(0,days);w.innerHTML=`<div class="lbl">${ic('sun')}${esc(W.pts[k].n)} · ${fmt(W.pts[k].e)} m</div><div class="wxs sm">${ds.map((x,i)=>{const c=WXC[x.code]||['','cloud'];return `<div class="wxd lv${x.lv} ${i>=i0?'in':''}"><span class="dn">${dname(x.t,i)}</span>${WXI[c[1]]}<b>${Math.round(x.tmax)}°</b><span class="wd">${Math.round(x.wind)}</span><i></i></div>`}).join('')}</div>`}catch(e){w.innerHTML=''}}
 else if(days>15)w.innerHTML=`<p class="muted">Live forecast for the trail appears here ${days-15} days from now.</p>`}

/* ---------- training check-offs inside the fitness sheet ---------- */
const _fit=fitSheet;fitSheet=function(d){_fit(d);const dlg=$('fs2'),tr=lsGet('train:'+d.id,{});
 const attach=()=>{const items=dlg.querySelectorAll('#fto .itin li');if(items.length)lsSet('trainw:'+d.id,items.length);items.forEach((li,i)=>{if(li.querySelector('input.wk'))return;const cb=document.createElement('input');cb.type='checkbox';cb.className='wk';cb.checked=!!tr[i];cb.setAttribute('aria-label','Week done');cb.onchange=()=>{tr[i]=cb.checked;lsSet('train:'+d.id,tr);hub()};li.prepend(cb)})};
 attach();const obs=new MutationObserver(attach);obs.observe(dlg.querySelector('#fto'),{childList:true,subtree:true});dlg.addEventListener('close',()=>{obs.disconnect();hub()},{once:true})};
/* ---------- plan sheet: "make this my next trek" ---------- */
const _plan=planSheet;planSheet=function(d){_plan(d);const f=$('pls').querySelector('.sf');if(f&&!$('plnext')){f.insertAdjacentHTML('afterbegin',`<button class="btn" id="plnext">${ic('flag')}My next trek</button>`);$('plnext').onclick=()=>{setNext(d,$('pld').value);$('pls').close()}}};

/* ---------- detail page wiring ---------- */
const _fd2=featDetail;featDetail=function(d){_fd2(d);const el=$('dfeat');if(!el)return;
 // weather section, high in the page
 const wx=document.createElement('div');wx.className='fsec';wx.innerHTML=`<h4>${ic('sun')}Weather up there</h4><div id="wxbox"></div>`;
 const first=el.querySelector('.fsec');if(first&&isTrek(d))first.after(wx);else el.prepend(wx);
 const box=wx.querySelector('#wxbox');const io=new IntersectionObserver(es=>{if(es[0].isIntersecting){io.disconnect();wxRender(d,box)}},{root:$('dd'),rootMargin:'200px'});io.observe(box);
 if(isTrek(d)){const tools=el.querySelector('.tools');if(tools){tools.insertAdjacentHTML('afterbegin',`<button class="tl" data-b="map">${ic('route')}<span>Trail map</span></button><button class="tl" data-b="go">${ic('foot')}<span>Start trek</span></button><button class="tl" data-b="saf">${ic('pin')}<span>Safety</span></button>`);tools.classList.add('t4')}
  loadTrail(d).then(T=>{if(cur!==d.id||!T)return;const prof=[...el.querySelectorAll('.fsec')].find(s=>s.querySelector('svg.prof'));if(prof&&T.prof){const ac=prof.querySelector('.acheck');prof.innerHTML=`<h4>${ic('route')}Elevation · ${routedOK(T)?'real route':'approximate line'}</h4>${realProfileSVG(T,d)}`;if(ac)prof.appendChild(ac)}
   const dbd=[...el.querySelectorAll('details.fsec')].find(s=>s.querySelector('.itin'));if(dbd&&T.days){const it=dbd.querySelector('.itin');const tmp=document.createElement('div');tmp.innerHTML=stopsHTML(T,d);it.replaceWith(...tmp.childNodes);const fn=dbd.querySelector('.fine2:not(:last-child)');fn&&fn.remove()}
   const nW=(T.pois||[]).filter(p=>p.t==='water').length,nH=(T.pois||[]).filter(p=>p.t==='hut'||p.t==='camp').length,nP=(T.pois||[]).filter(p=>p.t==='pass').length;
   const tl=el.querySelector('.tools');if(tl&&!el.querySelector('.tsum'))tl.insertAdjacentHTML('beforebegin',`<button class="tsum" data-b="map"><span class="tsm">${ic('route')}</span><span><b>Offline trail map</b><small>${kmFmt(T.km)} km ${routedOK(T)?'on real trails':'(partly approximate)'} · ${nH===1?'1 place':nH+' places'} to stay · ${plu(nW,'water point')}${nP?` · ${nP===1?'1 pass':nP+' passes'}`:''}</small></span>${ic('right')}</button>`)})}
 else{const cs=document.createElement('div');cs.className='fsec';cs.innerHTML=`<h4>${ic('peak')}Climbing</h4><div id="clbox"><div class="wxload"><div class="ln"></div></div></div>`;wx.after(cs);climbHTML(d,cs.querySelector('#clbox'))}
 el._d=d;if(!el._b){el._b=1;el.addEventListener('click',e=>{const b=e.target.closest('[data-b]');if(!b)return;e.stopPropagation();const d=el._d,a=b.dataset.b;if(a==='map'){$('dd').close();trailMap(d)}else if(a==='go'){$('dd').close();trailMap(d,true)}else if(a==='saf')safetySheet(d)},true)}};

/* ---------- list filter: climbable peaks ---------- */
const _tools2=tools;tools=function(){_tools2();$('ltools').querySelector('[data-wk]')?.insertAdjacentHTML('afterend',`<button class="chip" data-cl="1" aria-pressed="${!!st.cl}">${ic('peak')}Climbs</button>`)};
$('ltools').addEventListener('click',e=>{const b=e.target.closest('[data-cl]');if(!b)return;e.stopImmediatePropagation();st.cl=!st.cl;if(st.cl){st.k='peak';st.wk=false}apply()},true);
const _pass2=pass;pass=p=>_pass2(p)&&(!st.cl||(CLIMB[p.n]&&CLIMB[p.n].ok!==false));

/* ---------- Mine: show recorded tracks ---------- */
hub();
window.SA=Object.assign(window.SA||{},{trailMap,loadTrail,fetchWx,safetySheet,setNext,hub,slugOf});

/* ===================== Five extras: trek finder · next steps · share cards · camera mode · trail coach ===================== */
const kINR=v=>v>=1e5?(v/1e5).toFixed(v>=1e6?0:1).replace(/\.0$/,'')+'L':Math.round(v/1000)+'k';
function xHome(){const el=$('xtools');if(!el)return;
 el.innerHTML=`<button class="xt" data-x="find"><span class="xi">${ic('sparkles')}</span><b>Find my trek</b><small>4 questions, your best 5</small></button><button class="xt" data-x="cam"><span class="xi">${ic('camera')}</span><b>Name the peaks</b><small>Point your camera at a ridge</small></button><button class="xt" data-x="lad"><span class="xi">${ic('crown')}</span><b>Your next steps</b><small>${P.some(p=>marks[p.id]==='b'&&isTrek(p))?'Built from your treks':'A path from easy to epic'}</small></button>`;
 el.onclick=e=>{const b=e.target.closest('[data-x]');if(!b)return;buzz();const a=b.dataset.x;if(a==='find')finder();else if(a==='cam')camMode();else ladderSheet()}}

/* ---------- 1 · trek finder ---------- */
const USD=85;
const FQ=[
 {k:'kind',q:'What are you after?',s:'Climbs are peaks with a guided route and a summit day',o:[['trek','A trek','Walk a route, stay in villages, huts or camps'],['climb','A summit','A guided climb with a summit day'],['both','Show me both','Treks and climbs together']]},
 {k:'days',q:'How many days do you have?',s:'Door to door from Bengaluru, travel included',o:[[4,'A long weekend','Up to 4 days'],[8,'About a week','5 to 8 days'],[14,'Up to two weeks','9 to 14 days'],[25,'Three to four weeks','15 to 25 days'],[90,'As long as it takes','Expeditions included']]},
 {k:'month',q:'When will you be there?',s:'Places out of season are left out',o:'months'},
 {k:'fit',q:'How ready are you for the mountains?',s:'This decides how high and how hard',o:[[1,'New to trekking','Easy trails, below about 4,200 m'],[2,'Fit, done a few','Moderate, up to about 5,200 m'],[3,'Strong, been high before','Hard treks, big passes, first 6,000 m peaks'],[4,'Expedition-ready','Anything, glaciers and fixed ropes included']]},
 {k:'budget',q:'What can you spend on the ground?',s:'Per person, before flights — rough figures',o:[[30000,'Under ₹30k','Budget local trips'],[75000,'₹30k – ₹75k','Most Himalayan treks'],[200000,'₹75k – ₹2L','Remote routes, easier climbs'],[600000,'₹2L – ₹6L','Big treks abroad, 6,000 m climbs'],[1e12,'No fixed budget','Show me the best']]}];
const FCAP={1:{d:2,e:4300,c:0},2:{d:3,e:5300,c:1},3:{d:4,e:6200,c:2},4:{d:5,e:9000,c:4}};
const climbOK=p=>p.kind==='peak'&&CLIMB[p.n]&&CLIMB[p.n].ok!==false&&!/^Hike/.test(CLIMB[p.n].g||'')&&!/not allowed|Unclimbed/i.test(CLIMB[p.n].g||'');
/* 1 easy summit · 2 moderate (PD+/AD−, big non-technical) · 3 technical expedition · 4 8,000 m */
const climbLvl=p=>{const g=(CLIMB[p.n]&&CLIMB[p.n].g)||'';if(/^8,000/.test(g))return 4;if((/Technical/.test(g)||/\bAD\b|AD\+|Denali|extreme|Khan|steep snow/i.test(g+' '+p.n))&&!/AD−|PD\/AD/.test(g))return 3;if(/High-altitude hike|F\/PD|good first|PD−|Trekking peak · PD$/.test(g)&&!/PD\+/.test(g))return 1;return 2};
const climbDays=p=>CLIMB[p.n].days+(flightH(p)<2.6?1:2);
function climbCost(p){const c=CLIMB[p.n].cost;if(!c)return null;const k=c[2]==='USD'?USD:1;return[c[0]*k,c[1]*k]}
function fScore(d,A){const why=[];let s=0,dd,cost;
 if(d.kind==='peak'){if(!climbOK(d))return null;const C=CLIMB[d.n],cap=FCAP[A.fit];if(!cap.c||climbLvl(d)>cap.c)return null;dd=climbDays(d);if(dd>A.days+1)return null;
  s+=1-Math.min(1,Math.abs(A.days*.8-dd)/A.days);why.push(`${Math.round(dd)} days door to door`);
  if(A.month>=0){if(!((monthsMask(C.s||'')>>A.month)&1))return null;s+=.6;why.push(`${MON[A.month]} is climbing season`)}else why.push(`Season ${C.s}`);
  why.push(C.g.split('·')[0].trim());cost=climbCost(d);s+=.4}
 else{dd=doorDays(d);if(dd>A.days+.6)return null;s+=1-Math.min(1,Math.abs(A.days*.8-dd)/A.days);
  why.push(`${Math.round(dd)} days door to door${dd<=4.5?' — a long weekend':''}`);
  if(A.month>=0){if(!((d.mo>>A.month)&1))return null;s+=.6;why.push(`${MON[A.month]} is in season`)}else why.push(`Best ${d.m}`);
  const cap=FCAP[A.fit];if(d.dif>cap.d||d.e>cap.e)return null;s+=.7*(1-(cap.d-d.dif)/4);
  why.push(`${['','Easy','Easy','Moderate','Hard','Serious'][d.dif]} (${d.dif}/5) · up to ${fmt(d.e)} m`);const c=costOf(d,d.days);cost=c&&[c[0],c[1]]}
 if(cost){if(cost[0]>A.budget)return null;if((cost[0]+cost[1])/2>A.budget)s-=.35;why.push(`About ₹${kINR(cost[0])}–${kINR(cost[1])} on the ground`)}else why.push('Cost not known yet');
 s+=d.t===1?.85:d.t===2?.45:.15;s+=Math.max(0,1-flightH(d)/8)*.45;why.push(`${flightH(d).toFixed(1)} h flight from Bengaluru`);return{d,s,why}}
function finder(step){const A=lsGet('finder',{});step=step??0;if(!A.kind)A.kind='trek';
 if(step<FQ.length){const Q=FQ[step],opts=Q.o==='months'?[...MON.map((m,i)=>[i,m,'']),[-1,'Flexible','']]:Q.o,cur=A[Q.k];
  const body=`<div class="fq"><div class="fqp">${FQ.map((_,i)=>`<i class="${i<step?'d':i===step?'on':''}"></i>`).join('')}</div><h3>${Q.q}</h3><p class="muted">${Q.s}</p>
   <div class="${Q.o==='months'?'fqm':'fqo'}">${opts.map(([v,l,s])=>`<button data-v="${v}" aria-pressed="${cur===v}"><b>${l}</b>${s?`<small>${s}</small>`:''}</button>`).join('')}</div></div>`;
  const dlg=sheet('fnd','Find my trek',body,step?`<button class="btn" data-back>Back</button>`:'');
  dlg.onclick=e=>{if(e.target===dlg||e.target.closest('[data-close]')){dlg.close();return}if(e.target.closest('[data-back]')){finder(step-1);return}const b=e.target.closest('[data-v]');if(!b)return;buzz();const v=b.dataset.v;A[Q.k]=isNaN(+v)?v:+v;lsSet('finder',A);b.setAttribute('aria-pressed','true');setTimeout(()=>finder(step+1),140)};return}
 const pool=P.filter(p=>A.kind==='climb'?climbOK(p):A.kind==='both'?(isTrek(p)||climbOK(p)):isTrek(p));
 const R=pool.map(d=>fScore(d,A)).filter(Boolean).sort((a,b)=>b.s-a.s),top=R.slice(0,5),mx=top[0]?top[0].s:1;
 const lab=(k,v)=>FQ.find(q=>q.k===k).o.find(o=>o[0]===v)?.[1]||'';
 const sum=`${lab('kind',A.kind)} · ${lab('days',A.days)} · ${A.month>=0?MON[A.month]:'any month'} · ${lab('fit',A.fit)} · ${lab('budget',A.budget)}`;
 const noun=A.kind==='climb'?'climbs':A.kind==='both'?'matches':'treks';
 const card=(r,i)=>{const d=r.d,th=d.pk?`<img src="${PHS(d)}" alt="" loading="lazy">`:d.kind==='peak'?peakArt(d,120,120,{k:'f',cx:.5}):trekArt(d,120,120);return `<button class="fr" data-id="${d.id}"><span class="frt">${th}<em>${i+1}</em></span><span class="frb"><small>${i===0?'Best match':Math.round(r.s/mx*100)+'% match'} · ${d.kind==='peak'?'Climb · ':''}${esc(d.c)}</small><b>${esc(d.n)}</b><span>${r.why.map(esc).join(' · ')}</span></span></button>`};
 const empty=A.kind!=='trek'&&A.fit===1?'Climbs need some high trekking first. Try “A trek”, or a higher readiness.':'Try more days, any month, or a bigger budget.';
 const body=`<p class="muted fsum">${esc(sum)} — <button class="lnk" data-edit>change</button></p>${top.length?top.map(card).join(''):`<div class="empty"><b>Nothing fits all five answers</b>${empty}</div>`}${R.length>5?`<div class="fmore" hidden>${R.slice(5,15).map((r,i)=>card(r,i+5)).join('')}</div><button class="btn" data-more>Show ${Math.min(10,R.length-5)} more</button>`:''}${R.length?`<button class="btn" data-map>${ic('pin')}Show all ${R.length} on the map and list</button>`:''}<p class="fine2">Costs are rough per-person figures for guides, stays, food and permits, before flights. Climb costs are typical guided-expedition prices.</p>`;
 const dlg=sheet('fnd',`Your best ${Math.min(5,top.length)||''} ${noun}`,body,`<button class="btn" data-restart>${ic('reset')}Start over</button><button class="btn pri" data-close>Done</button>`);
 dlg.onclick=e=>{if(e.target===dlg||e.target.closest('[data-close]')){dlg.close();return}if(e.target.closest('[data-edit],[data-restart]')){finder(0);return}
  const m=e.target.closest('[data-more]');if(m){dlg.querySelector('.fmore').hidden=false;m.remove();return}
  if(e.target.closest('[data-map]')){dlg.close();clearAll();st.fx=new Set(R.map(r=>r.d.id));apply();fitTo(F);setTimeout(()=>$('hero').scrollIntoView({behavior:'smooth'}),80);toast(`${R.length} matches on the map and in the list`);return}
  const r=e.target.closest('.fr');if(r){dlg.close();openD(r.dataset.id)}}}
{const _p=pass;pass=p=>_p(p)&&(!st.fx||st.fx.has(p.id))}
{const _h=head;head=function(){_h();if(st.fx){$('lt').textContent='Your matches';$('active').insertAdjacentHTML('afterbegin',`<span class="chip-on">Find my trek results<button data-k="fx" aria-label="Remove">${ic('x')}</button></span>`)}}}
{const _c=clearAll;clearAll=function(){st.fx=null;_c()}}

/* ---------- 3b · daily altitude check-in (Lake Louise style) ---------- */
const CHQ=[['h','Headache',['None','Mild','Moderate','Severe, hard to bear']],['g','Stomach',['Eating well','Poor appetite or a bit sick','Quite sick, or vomited','Severe sickness, vomiting a lot']],['f','Tiredness',['Normal','More tired than the effort explains','Very tired','Can barely move']],['z','Dizziness',['None','Mild','Moderate','Severe, can hardly stand']]];
function checkSheet(d,altGuess){const A={h:null,g:null,f:null,z:null,c:false,b:false,alt:altGuess?Math.round(altGuess):'',spo:''};const log=lsGet('chk:'+d.id,[]);
 const render=()=>{const done=CHQ.every(([k])=>A[k]!=null);
  const body=`<p class="muted">Answer for how you feel right now. Do it each morning and evening above 2,500 m.</p>
  ${CHQ.map(([k,t,o])=>`<div class="ckq"><b>${t}</b><div class="cko">${o.map((l,i)=>`<button data-q="${k}" data-v="${i}" aria-pressed="${A[k]===i}"><i>${i}</i>${l}</button>`).join('')}</div></div>`).join('')}
  <div class="ckq"><b>Warning signs</b><label class="tick"><input type="checkbox" data-f="c" ${A.c?'checked':''}><span>Confused, unusually sleepy, or stumbling — can't walk heel-to-toe in a straight line</span></label><label class="tick"><input type="checkbox" data-f="b" ${A.b?'checked':''}><span>Out of breath even at rest, or a wet, rattling cough</span></label></div>
  <div class="ckn"><label class="fld"><span>Sleeping height tonight (m)</span><input type="number" inputmode="numeric" data-n="alt" value="${A.alt}"></label><label class="fld"><span>Oxygen % (if you have an oximeter)</span><input type="number" inputmode="numeric" data-n="spo" value="${A.spo}" placeholder="optional"></label></div>
  <div id="ckr">${done||A.c||A.b?checkResult(A).html:''}</div>
  ${log.length?`<div class="lbl">${ic('cal')}Your check-ins on this trek</div><div class="cklog">${log.slice(-8).reverse().map(x=>`<div class="ckl ${x.r}"><span>${esc(x.t)}</span><b>${esc(x.lab)}</b><em>score ${x.s}${x.alt?` · ${fmt(x.alt)} m`:''}${x.spo?` · ${x.spo}% O₂`:''}</em></div>`).join('')}</div>`:''}
  <p class="fine2">General guidance based on the Lake Louise score, not medical advice. If in doubt, go down — and never go up with symptoms.</p>`;
  const dlg=sheet('chk','Altitude check-in',body,`<button class="btn" data-close>Close</button><button class="btn pri" id="cksave" ${done||A.c||A.b?'':'disabled'}>${ic('check')}Save check-in</button>`);
  dlg.onclick=e=>{if(e.target===dlg||e.target.closest('[data-close]')){dlg.close();return}const b=e.target.closest('[data-q]');if(b){A[b.dataset.q]=+b.dataset.v;buzz();render();return}
   if(e.target.closest('#cksave')){const R=checkResult(A);log.push({t:new Date().toLocaleString([],{weekday:'short',hour:'2-digit',minute:'2-digit'}),s:R.s,r:R.k,lab:R.lab,alt:+A.alt||null,spo:+A.spo||null});lsSet('chk:'+d.id,log.slice(-40));toast('Check-in saved');render()}};
  dlg.querySelectorAll('[data-f]').forEach(i=>i.onchange=()=>{A[i.dataset.f]=i.checked;render()});
  dlg.querySelectorAll('[data-n]').forEach(i=>i.oninput=()=>{A[i.dataset.n]=i.value;const r=$('ckr');if(r&&(CHQ.every(([k])=>A[k]!=null)||A.c||A.b))r.innerHTML=checkResult(A).html})};
 render()}
function checkResult(A){const s=CHQ.reduce((a,[k])=>a+(A[k]||0),0),spo=+A.spo||0,alt=+A.alt||0;
 // a rough low-oxygen flag: below ~80% at moderate altitude, or ~75% very high, deserves caution
 const lowO=spo&&((alt<4500&&spo<80)||spo<75);let k,lab,txt;
 if(A.c||A.b){k='red';lab='Go down now';txt=A.c?'Confusion or stumbling can mean brain swelling (HACE). Descend at least 500–1,000 m today with a companion, and get medical help. Use oxygen or medicines if your group carries them.':'Breathlessness at rest or a wet cough can mean fluid on the lungs (HAPE). Descend at least 500–1,000 m today with a companion, and get medical help.'}
 else if(s>=6||(A.h>=1&&s>=3&&lowO)){k='red';lab='Descend';txt='These symptoms are moderate to severe acute mountain sickness. Do not go higher. Go down until you feel better, rest, and get help if it does not improve.'}
 else if(A.h>=1&&s>=3){k='amb';lab='Rest — do not go higher';txt='This is mild acute mountain sickness. Stay at this height today, drink, eat, rest. Go on only when symptoms are gone; if they get worse, go down.'}
 else{k='ok';lab='Good to go on';txt='No sign of altitude sickness. Keep to about 500 m higher sleep each day above 3,000 m, and check again tonight.'}
 return{s,k,lab,html:`<div class="ckres ${k}"><small>Score ${s} of 12${spo?` · ${spo}% oxygen`:''}</small><b>${lab}</b><span>${txt}</span></div>`}}

/* ---------- 4 · next-step ladder ---------- */
const climbed=()=>lsGet('climbed',{});
const LREG=[['any','Anywhere'],['india','India'],['nepal','Nepal'],['asia','Rest of Asia'],['world','Beyond Asia']];
const ASIA=new Set(['Himalaya','Karakoram & Central Asia','Rest of Asia','Caucasus & Middle East']);
const inReg=(p,r)=>r==='any'||(r==='india'?/India/.test(p.c):r==='nepal'?/Nepal/.test(p.c):r==='asia'?ASIA.has(p.g)&&!/India|Nepal/.test(p.c):!ASIA.has(p.g));
function ladderPlan(O){O=O||lsGet('ladopt',{reg:'any',m:-1,b:1e12});const CL=climbed();
 const B=P.filter(p=>marks[p.id]==='b'&&isTrek(p)),Cp=P.filter(p=>p.kind==='peak'&&CL[p.id]),done=[...B,...Cp];
 const hi=done.reduce((a,p)=>Math.max(a,p.e),0),dif=B.reduce((a,p)=>Math.max(a,p.dif),0),longest=B.reduce((a,p)=>Math.max(a,p.days),0),roped=Cp.length>0;
 const base=hi||3200,used=new Set(done.map(p=>p.id)),rank=p=>(p.t===1?2:p.t===2?1:0)-flightH(p)/10;
 const okOpt=p=>{if(!inReg(p,O.reg))return false;if(O.m>=0){const mask=p.kind==='peak'?monthsMask(CLIMB[p.n].s||''):p.mo;if(!((mask>>O.m)&1))return false}const c=p.kind==='peak'?climbCost(p):costOf(p,p.days);return !c||c[0]<=O.b};
 const pick=pool=>pool.filter(p=>!used.has(p.id)&&okOpt(p)).sort((a,b)=>rank(b)-rank(a))[0];
 const steps=[];let curHi=base,curDif=dif||1,curDays=longest,curRope=roped,curLvl=Cp.reduce((a,p)=>Math.max(a,climbLvl(p)),0);
 const bands=[[300,1000],[700,1500],[1200,2100],[1800,2800],[2400,3500]];
 for(let i=0;i<5;i++){let s=null;const [lo,up]=bands[i],dayCap=Math.max(16,Math.round(curDays*1.6)+4),okT=p=>isTrek(p)&&p.days<=dayCap;
  // climbs come in once you have been around 5,000 m, and only one size up at a time
  const climbCap=curHi<7000?Math.min(curHi+1300,7200):curHi+1600;
  const lvlOK=p=>climbLvl(p)<=Math.max(1,curLvl+1)&&(climbLvl(p)<4||curHi>=7000);
  if(curHi>=5000&&(i>=1||curRope))s=pick(P.filter(p=>climbOK(p)&&lvlOK(p)&&p.e>=Math.max(5800,curHi+150)&&p.e<=climbCap));
  if(!s)s=pick(P.filter(p=>okT(p)&&p.e>=base+lo&&p.e<=base+up&&p.dif<=Math.min(5,(dif||1)+1+i)));
  if(!s)s=pick(P.filter(p=>okT(p)&&p.e>curHi&&p.e<=curHi+1200&&p.dif<=Math.min(5,curDif+2)));
  if(!s&&curHi>=5000)s=pick(P.filter(p=>climbOK(p)&&lvlOK(p)&&p.e>curHi&&p.e<=climbCap+600));
  if(!s)break;used.add(s.id);
  const adds=[];[4000,5000,6000,7000,8000].forEach(t=>{if(s.e>=t&&curHi<t)adds.push(`first time above ${fmt(t)} m`)});
  if(/glacier/i.test(s.n+' '+s.d))adds.push('a glacier crossing');if(/\bpass\b|\bla\b/i.test(s.n))adds.push('a high pass');
  if(s.kind==='peak'){if(!curRope)adds.push('your first summit with crampons and rope');else if(climbLvl(s)>curLvl)adds.push('a more technical climb');else adds.push('a bigger, longer climb');curRope=true;curLvl=Math.max(curLvl,climbLvl(s))}else if(s.days>curDays)adds.push(`your longest trek yet (${s.days} days)`);
  if(!adds.length)adds.push('a step up in difficulty');
  steps.push({p:s,adds});curHi=Math.max(curHi,s.e);curDif=Math.max(curDif,s.dif||curDif);curDays=Math.max(curDays,s.days||0)}
 return{B,Cp,done,hi,steps,O}}
function ladderHTML(L,all){const top=L.done.slice().sort((a,b)=>b.e-a.e)[0],O=L.O,shown=all?L.steps:L.steps.slice(0,3);
 const opt=`<div class="lopt"><div class="pvseg" data-o="reg">${LREG.map(([k,l])=>`<button data-v="${k}" aria-pressed="${O.reg===k}">${l}</button>`).join('')}</div>
  <div class="pvseg" data-o="m"><button data-v="-1" aria-pressed="${O.m<0}">Any month</button>${MON.map((m,i)=>`<button data-v="${i}" aria-pressed="${O.m===i}">${m}</button>`).join('')}</div>
  <div class="pvseg" data-o="b">${[[1e12,'Any budget'],[75000,'Up to ₹75k'],[200000,'Up to ₹2L'],[600000,'Up to ₹6L']].map(([v,l])=>`<button data-v="${v}" aria-pressed="${O.b===v}">${l}</button>`).join('')}</div></div>`;
 return `${opt}<p class="muted">${top?`Starting from your highest so far, <b>${esc(top.n)}</b> at ${fmt(top.e)} m${L.Cp.length?` (with ${L.Cp.length} summit${L.Cp.length>1?'s':''})`:''}.`:'Mark treks as <b>Been there</b>, and peaks you climbed as <b>Summited</b>, and this path will start from what you have done. For now it starts from an easy first trek.'}</p>
 ${shown.length?`<ol class="lsteps">${top?`<li class="done"><span class="lb">${ic('check')}</span><div><small>Done</small><b>${esc(top.n)}</b><span>${fmt(top.e)} m</span></div></li>`:''}${shown.map((s,i)=>{const p=s.p,c=p.kind==='peak'?climbCost(p):costOf(p,p.days),mo=p.kind==='peak'?(CLIMB[p.n].s||''):p.m;return `<li><span class="lb">${i+1}</span><div class="lsb"><small>Step ${i+1} · ${p.kind==='peak'?`${CLIMB[p.n].days}-day climb`:`${p.days}-day trek`} · ${esc(p.c)}</small><b>${esc(p.n)}</b><span class="lh"><i style="width:${Math.min(100,p.e/90).toFixed(0)}%"></i>${fmt(p.e)} m</span><em>Adds ${s.adds.join(', ')}</em><span class="lmeta">${mo?`Season ${esc(mo)}`:''}${c?` · about ₹${kINR(c[0])}–${kINR(c[1])}`:''}</span><span class="lact"><button class="btn sm pri" data-plan="${p.id}">${ic('cal')}Plan this step</button><button class="btn sm" data-id="${p.id}">Details</button></span></div></li>`}).join('')}</ol>${!all&&L.steps.length>3?`<button class="btn" data-lmore>Show ${L.steps.length-3} more steps</button>`:''}`:L.hi>=8000&&O.reg==='any'&&O.m<0&&O.b>=1e12?`<div class="empty"><b>Nothing higher left on the list</b>You have been above 8,000 m. From here it is the other 8,000ers, harder routes, or new ranges.</div>`:'<div class="empty"><b>Nothing fits these choices</b>Try anywhere, any month or a bigger budget.</div>'}`}
function ladderSheet(all){const L=ladderPlan();const dlg=sheet('lads2','Your next steps',ladderHTML(L,all),`<button class="btn pri" data-close>Done</button>`);
 dlg.onclick=e=>{if(e.target===dlg||e.target.closest('[data-close]')){dlg.close();return}
  const ob=e.target.closest('[data-o] [data-v]');if(ob){const O=lsGet('ladopt',{reg:'any',m:-1,b:1e12}),k=ob.parentElement.dataset.o;O[k]=k==='reg'?ob.dataset.v:+ob.dataset.v;lsSet('ladopt',O);buzz();ladderSheet(all);return}
  if(e.target.closest('[data-lmore]')){ladderSheet(true);return}
  const pl=e.target.closest('[data-plan]');if(pl){const d=byId[pl.dataset.plan];if(isTrek(d))planSheet(d);else{dlg.close();openD(d.id)}return}
  const b=e.target.closest('[data-id]');if(b){dlg.close();openD(b.dataset.id)}}}
function climbToggle(d){const CL=climbed();if(CL[d.id])delete CL[d.id];else CL[d.id]=new Date().toISOString().slice(0,10);lsSet('climbed',CL);toast(CL[d.id]?`Marked ${short(d.n)} as summited`:'Removed from your summits');return !!CL[d.id]}

/* ---------- 5 · share cards ---------- */
const loadImg=(src,cors)=>new Promise((ok,no)=>{const im=new Image();if(cors)im.crossOrigin='anonymous';im.onload=()=>ok(im);im.onerror=no;im.src=src});
async function cardCanvas(d,kind,opt){opt=opt||{};const W=1080,H=kind==='story'?1920:1350,cv=document.createElement('canvas');cv.width=W;cv.height=H;const x=cv.getContext('2d');
 try{await Promise.all([document.fonts.load('400 120px "Instrument Serif"'),document.fonts.load('600 40px Inter'),document.fonts.load('500 30px Inter')])}catch(e){}
 x.fillStyle='#111214';x.fillRect(0,0,W,H);const ph=Math.round(H*(kind==='story'?.6:.56));
 let img=opt.img||null;if(!img)try{if(d.pk)img=await loadImg(PH(d));else{const info=await new Promise(r=>{wiki(d,r);setTimeout(()=>r(null),2500)});if(info&&info.i)img=await loadImg(info.i,true)}}catch(e){img=null}
 if(!img&&!opt.img){try{const svg=d.kind==='peak'?peakArt(d,1080,ph,{k:'sc',cx:.5}):trekArt(d,1080,ph);img=await loadImg('data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg.replace('<svg ','<svg xmlns="http://www.w3.org/2000/svg" ')))}catch(e){}}
 if(img){const s=Math.max(W/img.width,ph/img.height),iw=img.width*s,ih=img.height*s;x.drawImage(img,(W-iw)/2,(ph-ih)/2,iw,ih)}
 const g=x.createLinearGradient(0,ph*.45,0,ph+2);g.addColorStop(0,'rgba(17,18,20,0)');g.addColorStop(1,'#111214');x.fillStyle=g;x.fillRect(0,0,W,ph+2);
 const tg=x.createLinearGradient(0,0,0,220);tg.addColorStop(0,'rgba(0,0,0,.45)');tg.addColorStop(1,'rgba(0,0,0,0)');x.fillStyle=tg;x.fillRect(0,0,W,220);
 x.fillStyle='#fff';x.font='600 30px Inter, sans-serif';x.textBaseline='top';x.fillText('SUMMITS',64,64);x.fillStyle='rgba(255,255,255,.7)';x.font='500 26px Inter, sans-serif';x.fillText('of the world',64+x.measureText('SUMMITS ').width*1.18,67);
 if(marks[d.id]==='b'||opt.date||climbed()[d.id]){const t=(climbed()[d.id]?'I summited it':d.kind==='trek'?'I did this trek':'I was here')+(opt.date?' · '+new Date(opt.date+'T12:00').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'');x.font='600 30px Inter, sans-serif';const w=x.measureText(t).width+56;x.fillStyle='#6fd3a6';x.beginPath();x.roundRect(W-64-w,52,w,58,29);x.fill();x.fillStyle='#0f2a1f';x.fillText(t,W-64-w+28,66)}
 let y=ph-70;x.textBaseline='alphabetic';x.fillStyle='#ff8a65';x.font='600 30px Inter, sans-serif';x.fillText(`${(d.t===1?'ICON · ':'')}${String(d.r||'').toUpperCase()}`.slice(0,58),64,y);
 y+=30;let fs=124;x.font=`400 ${fs}px "Instrument Serif", Georgia, serif`;const nm=short(d.n);while(x.measureText(nm).width>W-128&&fs>64){fs-=6;x.font=`400 ${fs}px "Instrument Serif", Georgia, serif`}
 x.fillStyle='#eceef1';y+=fs;x.fillText(nm,64,y);y+=26;x.fillStyle='#9aa1ab';x.font='500 32px Inter, sans-serif';x.fillText(String(d.c||''),64,y+32);y+=132;
 const stats=d.kind==='trek'?[[fmt(d.e)+' m','high point'],[dys(d.days),d.km+' km'],[d.dif+' / 5','difficulty']]:[[fmt(d.e)+' m',fmt(Math.round(d.e*3.28084))+' ft'],[TIER[d.t],'rank'],[fmt(Math.round(dBl(d)))+' km','from Bengaluru']];
 const cw=(W-128)/stats.length;stats.forEach(([a,b],i)=>{const sx=64+i*cw+(i?28:0);let f=i===0?78:62;x.font=`400 ${f}px "Instrument Serif", Georgia, serif`;while(x.measureText(a).width>cw-40&&f>34){f-=4;x.font=`400 ${f}px "Instrument Serif", Georgia, serif`}x.fillStyle='#eceef1';x.fillText(a,sx,y);x.fillStyle='#6d747e';x.font='500 26px Inter, sans-serif';x.fillText(b,sx,y+44);if(i){x.fillStyle='#2f333a';x.fillRect(sx-28,y-60,2,110)}});
 y+=118;
 // the one-line story, wrapped
 if(d.d){x.font='400 34px Inter, sans-serif';x.fillStyle='#b8bec6';const words=String(d.d).split(' ');let line='',lines=[];words.forEach(w=>{const tt=line?line+' '+w:w;if(x.measureText(tt).width>W-128){lines.push(line);line=w}else line=tt});if(line)lines.push(line);lines.slice(0,3).forEach((l,i)=>x.fillText(l+(i===2&&lines.length>3?'…':''),64,y+i*48));y+=Math.min(3,lines.length)*48+30}
 // elevation profile for treks, peak silhouette line for peaks
 if(d.kind==='trek'&&d.m){x.fillStyle='#6d747e';x.font='500 26px Inter, sans-serif';x.fillText('Best months · '+d.m,64,y);y+=60}
 const bh=Math.min(320,H-y-150);if(bh>110){let prof=null;if(d.kind==='trek'){const T=await loadTrail(d).catch(()=>null);if(T&&T.prof&&T.prof.length>2)prof=T.prof.map(p=>[p[0],p[1]])}
  if(prof){const L=prof.at(-1)[0]||1,hs=prof.map(p=>p[1]),mn=Math.min(...hs),mxh=Math.max(...hs),X=k=>64+k/L*(W-128),Y=v=>y+bh-(v-mn)/Math.max(1,mxh-mn)*bh;
   x.beginPath();prof.forEach((p,i)=>i?x.lineTo(X(p[0]),Y(p[1])):x.moveTo(X(p[0]),Y(p[1])));x.lineTo(X(L),y+bh);x.lineTo(64,y+bh);x.closePath();const pg=x.createLinearGradient(0,y,0,y+bh);pg.addColorStop(0,'rgba(255,138,101,.45)');pg.addColorStop(1,'rgba(255,138,101,0)');x.fillStyle=pg;x.fill();
   x.beginPath();prof.forEach((p,i)=>i?x.lineTo(X(p[0]),Y(p[1])):x.moveTo(X(p[0]),Y(p[1])));x.strokeStyle='#ff8a65';x.lineWidth=5;x.lineJoin='round';x.stroke();x.fillStyle='#6d747e';x.font='500 24px Inter, sans-serif';x.fillText(`${kmFmt(L)} km · ↑${fmt(Math.round(mxh-mn))} m from lowest to highest`,64,y+bh+44)}}
 x.fillStyle='#4a4f58';x.font='500 24px Inter, sans-serif';x.textAlign='right';x.fillText('pyhrishi.github.io/summit-atlas',W-64,H-56);x.textAlign='left';
 return cv}
async function shareSheet(d,kind){kind=kind||lsGet('cardk','post');
 const J=(await jAll()).filter(j=>j.id===d.id).sort((a,b)=>b.date.localeCompare(a.date)),pics=J.filter(j=>j.photo),dt=(J[0]&&J[0].date)||climbed()[d.id]||'';
 let src='place',own=null,useDate=!!dt;
 const dlg=sheet('shr','Share card',`<div class="shk"><div class="pvseg" id="shk"><button data-k="post" aria-pressed="${kind==='post'}">Post 4:5</button><button data-k="story" aria-pressed="${kind==='story'}">Story 9:16</button></div></div>
  <div class="shsrc" id="shsrc"><button data-src="place" aria-pressed="true"><span class="sth">${d.pk?`<img src="${PHS(d)}" alt="">`:ic('peak')}</span>Place photo</button>${pics.map((j,i)=>`<button data-src="j${i}" aria-pressed="false"><span class="sth"><img data-j="${i}" alt=""></span>${esc(j.date)}</button>`).join('')}<label class="shup"><input type="file" accept="image/*" id="shfile" hidden><span class="sth">${ic('camera')}</span>Your photo</label></div>
  ${dt?`<label class="tick shdt"><input type="checkbox" id="shdt" checked><span>Add the date I was there (${new Date(dt+'T12:00').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})})</span></label>`:''}
  <div class="shp" id="shp"><div class="pvload"><i></i>Making your card</div></div>`,`<button class="btn" id="shsave">${ic('check')}Save image</button><button class="btn pri" id="shgo">${ic('share')}Share</button>`);
 pics.forEach((j,i)=>{const im=dlg.querySelector(`img[data-j="${i}"]`);if(im)im.src=URL.createObjectURL(j.photo)});
 let blob=null,tok=0;const make=async()=>{const my=++tok;$('shp').innerHTML='<div class="pvload"><i></i>Making your card</div>';
  let img=null;if(src!=='place'){try{const b=src==='own'?own:pics[+src.slice(1)].photo;img=await createImageBitmap(b)}catch(e){img=null}}
  const cv=await cardCanvas(d,kind,{img,date:useDate?dt:''});if(my!==tok)return;blob=await new Promise(r=>{try{cv.toBlob(r,'image/jpeg',.9)}catch(e){r(null)}});if(!blob){$('shp').innerHTML='<p class="muted">Could not make the image here.</p>';return}$('shp').innerHTML=`<img src="${URL.createObjectURL(blob)}" alt="Share card for ${esc(d.n)}">`};make();
 const fname=slugOf(d.n)+'-summits.jpg';
 $('shfile').onchange=()=>{const f=$('shfile').files[0];if(!f)return;own=f;src='own';$('shsrc').querySelectorAll('[data-src]').forEach(b=>b.setAttribute('aria-pressed','false'));const lab=dlg.querySelector('.shup .sth');lab.innerHTML=`<img src="${URL.createObjectURL(f)}" alt="">`;dlg.querySelector('.shup').classList.add('on');make()};
 if($('shdt'))$('shdt').onchange=()=>{useDate=$('shdt').checked;make()};
 dlg.onclick=async e=>{if(e.target===dlg||e.target.closest('[data-close]')){dlg.close();return}const k=e.target.closest('[data-k]');if(k&&k.dataset.k!==kind){kind=k.dataset.k;lsSet('cardk',kind);$('shk').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b===k));make();return}
  const sb=e.target.closest('[data-src]');if(sb){src=sb.dataset.src;$('shsrc').querySelectorAll('[data-src]').forEach(b=>b.setAttribute('aria-pressed',b===sb));dlg.querySelector('.shup').classList.remove('on');make();return}
  if(e.target.closest('#shgo')&&blob){const f=new File([blob],fname,{type:'image/jpeg'});if(navigator.canShare&&navigator.canShare({files:[f]})){try{await navigator.share({files:[f],title:d.n});return}catch(err){if(err&&err.name==='AbortError')return}}const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=fname;a.click();toast('Image saved')}
  if(e.target.closest('#shsave')&&blob){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=fname;a.click();toast('Image saved')}}}

/* ---------- 2 · camera mode: names on the live camera ---------- */
const CAM={};
async function camMode(){
 // ask for the compass first, inside the tap, as iPhone requires
 let oriOK=true;try{if(typeof DeviceOrientationEvent!=='undefined'&&typeof DeviceOrientationEvent.requestPermission==='function'){oriOK=(await DeviceOrientationEvent.requestPermission())==='granted'}}catch(e){oriOK=false}
 let dlg=$('cam');if(!dlg){dlg=document.createElement('dialog');dlg.id='cam';dlg.className='pvw camw';document.body.appendChild(dlg)}
 dlg.innerHTML=`<video id="camv" playsinline muted autoplay></video><canvas id="camc"></canvas>
 <div class="pvtop camtop"><button class="pvx" data-c="close" aria-label="Close">${ic('x')}</button><div class="pvt"><b>Peaks around you</b><span id="cams">Finding you…</span></div><button class="pvc" data-c="mode" aria-label="All peaks or Icons only" id="camm">${ic('sliders')}</button></div>
 <div class="camhd" id="camhd"></div><div class="camwarn" id="camwarn" hidden></div><div class="camcard" id="camcard" hidden></div>
 <div class="cambot"><span id="camhint">Hold your phone up and point it at the mountains. Tap a name, then “Line up” if it sits off the real peak.</span><div class="camb2"><button class="btn sm" data-c="sky" id="camsky" aria-pressed="true">${ic('peak')}Skyline</button><button class="btn sm" data-c="align" hidden id="camal">${ic('reset')}Reset alignment</button></div></div>`;
 if(!dlg.open)dlg.showModal();document.body.style.overflow='hidden';
 Object.assign(CAM,{ready:false,hd:null,pitch:0,roll:0,off:lsGet('camoff',0),poff:lsGet('campoff',0),k:lsGet('camk',1),mode:'all',sel:null,align:null,raf:0,stream:null,hits:[],sky:true,acc:null,watch:null,here:null,busy:false});
 $('camal').hidden=!(CAM.off||CAM.poff||CAM.k!==1);
 const close=()=>{cancelAnimationFrame(CAM.raf);removeEventListener('deviceorientationabsolute',camOri,true);removeEventListener('deviceorientation',camOri,true);if(CAM.watch!=null)navigator.geolocation.clearWatch(CAM.watch);if(CAM.stream)CAM.stream.getTracks().forEach(t=>t.stop());if(dlg.open)dlg.close();if(!$('dd').open&&!($('pv')&&$('pv').open))document.body.style.overflow=''};
 dlg.oncancel=e=>{e.preventDefault();close()};
 dlg.onclick=e=>{const b=e.target.closest('[data-c]');if(!b)return;const a=b.dataset.c;
  if(a==='close')close();else if(a==='mode'){CAM.mode=CAM.mode==='all'?'icons':'all';toast(CAM.mode==='all'?'Showing all peaks':'Showing Icons only')}
  else if(a==='sky'){CAM.sky=!CAM.sky;b.setAttribute('aria-pressed',CAM.sky)}
  else if(a==='align'){CAM.off=0;CAM.poff=0;CAM.k=1;['camoff','campoff'].forEach(k=>lsSet(k,0));lsSet('camk',1);$('camal').hidden=true;toast('Alignment reset')}
  else if(a==='lineup'){CAM.align=CAM.sel;$('camcard').hidden=true;$('camhint').textContent=`Now tap the real ${short(CAM.align.p.n)} in the picture.`}
  else if(a==='open'){const id=CAM.sel.p.id;close();openD(id)}else if(a==='unsel'){CAM.sel=null;$('camcard').hidden=true}};
 // camera
 const v=$('camv');try{CAM.stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:1920},height:{ideal:1080}},audio:false});v.srcObject=CAM.stream;await v.play().catch(()=>{})}catch(e){console.warn('camera unavailable:',e&&e.name);CAM.nocam=true;v.remove()}
 if(oriOK){addEventListener('deviceorientationabsolute',camOri,true);addEventListener('deviceorientation',camOri,true)}
 // where are you — and keep following you
 if(!navigator.geolocation){$('cams').textContent='Location is not available';return}
 const first=await new Promise(r=>navigator.geolocation.getCurrentPosition(p=>r(p.coords),()=>r(null),{enableHighAccuracy:true,timeout:15000,maximumAge:60000}));
 if(!first){$('cams').textContent='Location is off';$('camhint').textContent='Allow location so Summits knows which peaks are around you.';return}
 if(!TOPO){$('cams').textContent='Terrain is still loading…';await new Promise(r=>{const t=setInterval(()=>{if(TOPO){clearInterval(t);r()}},300)})}
 await camPlace(first);
 if(CAM.nocam||!oriOK){const here=CAM.here;close();panoSheet({...here});return}
 CAM.watch=navigator.geolocation.watchPosition(p=>{const c=p.coords,h=CAM.here;if(!h||CAM.busy)return;const moved=gc0([h.lat,h.lon],[c.latitude,c.longitude]);if(moved>.7||(c.altitude!=null&&Math.abs(c.altitude-h.e)>150))camPlace(c)},()=>{},{enableHighAccuracy:true,maximumAge:20000,timeout:60000});
 // gestures: tap to pick a peak, pinch to fit the lens; with “Line up”, the next tap places the chosen peak
 const cv=$('camc'),ptr=new Map();let last=null,pin=null;
 cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);ptr.set(e.pointerId,{x:e.clientX,y:e.clientY});last={x:e.clientX,y:e.clientY,t:performance.now(),m:false};if(ptr.size===2){const [a,b]=[...ptr.values()];pin={d:Math.hypot(a.x-b.x,a.y-b.y),k:CAM.k}}};
 cv.onpointermove=e=>{if(!ptr.has(e.pointerId))return;ptr.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(pin&&ptr.size===2){const [a,b]=[...ptr.values()];CAM.k=Math.max(.5,Math.min(2.5,pin.k*Math.hypot(a.x-b.x,a.y-b.y)/pin.d));$('camal').hidden=false;if(last)last.m=true;return}
  if(last&&Math.hypot(e.clientX-last.x,e.clientY-last.y)>8)last.m=true};
 const up=e=>{ptr.delete(e.pointerId);if(ptr.size<2)pin=null;if(ptr.size)return;lsSet('camk',CAM.k);
  if(last&&!last.m&&performance.now()-last.t<400){const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
   if(CAM.align){const q=CAM.align,[lx,ly]=camToLevel(x,y,r.width,r.height),[mx,my]=camLevelOf(q);CAM.off+=(mx-lx)/CAM.ppd;CAM.poff+=(ly-my)/CAM.ppd;lsSet('camoff',CAM.off);lsSet('campoff',CAM.poff);CAM.align=null;$('camal').hidden=false;$('camhint').textContent='Lined up. The other peaks follow.';buzz();camSel(q);return}
   let best=null,bd=44;CAM.hits.forEach(h=>{const dd=Math.hypot(h.x-x,h.y-y);if(dd<bd){bd=dd;best=h}});camSel(best?best.q:null)}last=null};
 cv.onpointerup=up;cv.onpointercancel=up;
 const loop=()=>{CAM.raf=requestAnimationFrame(loop);camDraw()};loop()}
async function camPlace(c){CAM.busy=true;const e=c.altitude!=null?c.altitude:topoH(c.longitude,c.latitude);
 const here={id:'me',n:'Your location',lat:c.latitude,lon:c.longitude,e:Math.max(0,e)+2,kind:'me'};
 $('cams').textContent=CAM.here?'Updating for where you are now…':'Working out the skyline…';await new Promise(r=>setTimeout(r,30));
 pvCompute(here,CAM);CAM.here=here;CAM.sil=new Float32Array(CAM.NA);for(let a=0;a<CAM.NA;a++){let m=-90;for(let b=1;b<CAM.lay.length;b++)m=Math.max(m,CAM.lay[b][a]);CAM.sil[a]=m}
 const n=CAM.pk.filter(q=>q.dist<=200000).length;$('cams').textContent=n?`${n} peaks in sight · ${fmt(Math.round(here.e))} m${c.altitude==null?' (est.)':''}`:'No listed peaks in sight from here';CAM.busy=false}
const D2R_=Math.PI/180;
function camOri(e){if(e.beta==null)return;const so=(screen.orientation&&screen.orientation.angle)||window.orientation||0;
 const b=e.beta*D2R_,g=(e.gamma||0)*D2R_,a=(e.alpha||0)*D2R_,cB=Math.cos(b),sB=Math.sin(b),cG=Math.cos(g),sG=Math.sin(g),cA=Math.cos(a),sA=Math.sin(a);
 // where the back camera points (device -Z), and which way is up on the screen (gravity in device axes)
 const dx=-(cA*sG+cG*sA*sB),dy=-(sA*sG-cA*cG*sB),dz=-cB*cG;
 const pitch=Math.asin(Math.max(-1,Math.min(1,dz)))/D2R_,roll=Math.atan2(-cB*sG,sB)/D2R_-so;
 let h=null;if(typeof e.webkitCompassHeading==='number'&&e.webkitCompassHeading>=0){h=e.webkitCompassHeading+so;CAM.acc=e.webkitCompassAccuracy}else if(e.absolute||e.type==='deviceorientationabsolute'){h=Math.atan2(dx,dy)/D2R_;CAM.acc=null}
 if(h!=null){h=((h%360)+360)%360;CAM.hd=CAM.hd==null?h:(CAM.hd+pvWrap(h-CAM.hd)*.22+360)%360}
 CAM.pitch=CAM.pitch*.78+pitch*.22;CAM.roll=CAM.roll+pvWrap(roll-CAM.roll)*.25}
function camSel(q){CAM.sel=q;const c=$('camcard');if(!q){c.hidden=true;return}const p=q.p,az=Math.round(q.az)%360;
 c.innerHTML=`<div class="pvci"><small>${p.t===1?'Icon · ':''}${esc(p.c)}</small><b>${esc(short(p.n))}</b><span>${fmt(p.e)} m · ${Math.round(q.dist/1000)} km away · ${pvCard(az)} ${az}°</span></div><button class="pvcx" data-c="unsel" aria-label="Clear">${ic('x')}</button><div class="pvca"><button class="btn sm pri" data-c="open">Details</button><button class="btn sm" data-c="lineup">${ic('reset')}Line up on this peak</button></div>`;c.hidden=false}
// screen ↔ "level" frame (horizon flat, centre of screen at 0,0)
function camToLevel(x,y,W,H){const r=-CAM.roll*D2R_,u=x-W/2,v=y-H/2;return[u*Math.cos(r)-v*Math.sin(r),u*Math.sin(r)+v*Math.cos(r)]}
function camLevelOf(q){const hd=(CAM.hd+CAM.off+360)%360;return[pvWrap(q.az-hd)*CAM.ppd,-(q.ang-(CAM.pitch+CAM.poff))*CAM.ppd]}
function camDraw(){const cv=$('camc'),v=$('camv');if(!cv)return;const W=cv.clientWidth,H=cv.clientHeight,dpr=Math.min(2,devicePixelRatio||1);if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){cv.width=W*dpr;cv.height=H*dpr}
 const c=cv.getContext('2d');c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,W,H);CAM.hits=[];
 // pixels per degree of the picture as shown (object-fit: cover), assuming a ~65° long-side lens; pinch adjusts
 const vw=(v&&v.videoWidth)||1080,vh=(v&&v.videoHeight)||1920,sc=Math.max(W/vw,H/vh);CAM.ppd=sc*Math.max(vw,vh)/65*CAM.k;
 const warn=$('camwarn');if(CAM.acc!=null&&(CAM.acc<0||CAM.acc>25)){warn.hidden=false;warn.textContent='Compass is unsure — wave your phone in a figure-8 to calibrate'}else warn.hidden=true;
 if(CAM.hd==null||!CAM.pk){$('camhd').textContent=CAM.pk?'Waiting for the compass…':'';return}
 const hd=(CAM.hd+CAM.off+360)%360,pt=CAM.pitch+CAM.poff,ppd=CAM.ppd,R=CAM.roll*D2R_,cr=Math.cos(R),sr=Math.sin(R);
 $('camhd').textContent=`${pvCard(Math.round(hd))} ${Math.round(hd)%360}° · ${pt>0?'↑':'↓'}${Math.abs(pt).toFixed(0)}°`;
 const toS=(lx,ly)=>[W/2+lx*cr-ly*sr,H/2+lx*sr+ly*cr];
 c.save();c.translate(W/2,H/2);c.rotate(R);
 const half=Math.hypot(W,H)/2/ppd+2;
 // the modelled skyline, drawn over the picture
 if(CAM.sky&&CAM.sil){c.beginPath();let on=false;for(let d=-half;d<=half;d+=.25){const az=((hd+d)%360+360)%360,f=az*2,i=Math.floor(f)%CAM.NA,j=(i+1)%CAM.NA,u=f-Math.floor(f),a=CAM.sil[i]*(1-u)+CAM.sil[j]*u;if(a<-60){on=false;continue}const x=d*ppd,y=-(a-pt)*ppd;on?c.lineTo(x,y):(c.moveTo(x,y),on=true)}
  c.strokeStyle='rgba(0,0,0,.45)';c.lineWidth=4;c.lineJoin='round';c.stroke();c.strokeStyle='rgba(255,255,255,.85)';c.lineWidth=1.6;c.stroke()}
 // true horizon
 c.strokeStyle='rgba(255,255,255,.22)';c.setLineDash([6,8]);c.beginPath();c.moveTo(-half*ppd,pt*ppd);c.lineTo(half*ppd,pt*ppd);c.stroke();c.setLineDash([]);
 const vis=CAM.pk.filter(q=>q.dist<=200000&&(CAM.mode==='all'||q.p.t===1)).map(q=>({q,x:pvWrap(q.az-hd)*ppd,y:-(q.ang-pt)*ppd})).filter(o=>Math.abs(o.x)<half*ppd&&Math.abs(o.y)<half*ppd).sort((a,b)=>(b.q===CAM.sel||b.q===CAM.align)-(a.q===CAM.sel||a.q===CAM.align)||a.q.p.t-b.q.p.t||b.q.p.e-a.q.p.e);
 const placed=[];let shown=0;
 vis.forEach(o=>{const p=o.q.p,isS=o.q===CAM.sel||o.q===CAM.align;c.font='600 14px Inter,sans-serif';const nm=short(p.n),w1=c.measureText(nm).width;c.font='500 11px Inter,sans-serif';const sub=`${fmt(p.e)} m · ${Math.round(o.q.dist/1000)} km`,w=Math.max(w1,c.measureText(sub).width)+16,h=36;
  let ly=o.y-26-h;const lx=Math.max(-W/2+w/2+6,Math.min(W/2-w/2-6,o.x));let ok=false;for(let k=0;k<6;k++){if(!placed.some(r=>Math.abs(r[0]-lx)<(r[2]+w)/2+4&&Math.abs(r[1]-ly)<h+4)){ok=true;break}ly-=h+6}if(!ok&&!isS)return;placed.push([lx,ly,w]);shown++;
  c.strokeStyle=isS?'#ff8a65':'rgba(255,255,255,.8)';c.lineWidth=1.5;c.beginPath();c.moveTo(o.x,o.y-7);c.lineTo(lx,ly+h);c.stroke();
  c.fillStyle=p.t===1?'#ff8a65':'#fff';c.strokeStyle='#000';c.lineWidth=1.5;c.beginPath();c.moveTo(o.x,o.y-7);c.lineTo(o.x+7,o.y+5);c.lineTo(o.x-7,o.y+5);c.closePath();c.fill();c.stroke();
  if(o.q===CAM.align){c.strokeStyle='#ff8a65';c.lineWidth=2;c.setLineDash([4,4]);c.beginPath();c.arc(o.x,o.y,18,0,7);c.stroke();c.setLineDash([])}
  c.fillStyle=isS?'rgba(58,32,26,.92)':'rgba(10,11,16,.74)';c.beginPath();c.roundRect(lx-w/2,ly,w,h,10);c.fill();if(isS){c.strokeStyle='#ff8a65';c.lineWidth=1;c.stroke()}
  c.textAlign='center';c.fillStyle=p.t===1?'#ffb59c':'#fff';c.font='600 14px Inter,sans-serif';c.fillText(nm,lx,ly+16);c.fillStyle='#b8bec6';c.font='500 11px Inter,sans-serif';c.fillText(sub,lx,ly+30);
  const s1=toS(o.x,o.y),s2=toS(lx,ly+h/2);CAM.hits.push({q:o.q,x:s1[0],y:s1[1]},{q:o.q,x:s2[0],y:s2[1]})});
 c.restore();
 if(!shown){c.fillStyle='rgba(10,11,16,.7)';c.beginPath();c.roundRect(W/2-140,H/2-22,280,44,22);c.fill();c.fillStyle='#eceef1';c.font='500 13px Inter,sans-serif';c.textAlign='center';c.fillText('Turn slowly — no listed peaks this way',W/2,H/2+5)}}

/* ---------- 3 · trail coach: acclimatisation and climb left, inside Start trek ---------- */
function coachHTML(T,d,km){const W_=(T.wps||[]).filter(w=>w.day!=null&&w.k!=='rest');const next=W_.find(w=>w.km>km+.15);if(!next)return '';
 const prevS=[...W_].reverse().find(w=>w.km<=km+.15&&w.sleep)||null,prevSleep=prevS?prevS.sleep:(profAt(T,0)||0),ns=next.sleep||profAt(T,next.km)||0,jump=ns-prevSleep,left=climbBetween(T,km,T.km)[0];
 let h=`<div class="coach"><span>${ic('route')}<em>Left on the route <b>↑${fmt(Math.round(left))} m</b></em></span>`;
 if(ns>3000&&jump>500)h+=`<span class="warn">${ic('gauge')}<em>Tonight you sleep <b>${fmt(Math.round(jump))} m</b> higher than last night. Above 3,000 m the guide is about 500 m a day — go slowly, drink well, and add a rest day if you feel unwell.</em></span>`;
 else if(ns>2500)h+=`<span>${ic('gauge')}<em>Sleeping at ${fmt(Math.round(ns))} m tonight${jump>0?` (+${fmt(Math.round(jump))} m)`:''} — within the usual daily guide.</em></span>`;
 return h+'</div>'}

function coachRoute(T){const W_=(T.wps||[]).filter(w=>w.day!=null&&w.k!=='rest'&&w.sleep);let prev=profAt(T,0)||0,bad=[];W_.forEach(w=>{if(w.sleep>3000&&w.sleep-prev>500)bad.push(w);prev=w.sleep});
 return bad.length?`<div class="coach"><span class="warn">${ic('gauge')}<em>${bad.length===1?'One night':bad.length+' nights'} on this route ${bad.length===1?'climbs':'climb'} more than 500 m above the night before (${bad.map(w=>esc(short(w.n))).join(', ')}). Plan a rest day before ${bad.length===1?'it':'them'}.</em></span></div>`:''}
/* hooks: home tiles, Share in details, next steps in My mountains */
xHome();
{const _fd3=featDetail;featDetail=function(d){_fd3(d);const el=$('dfeat');if(!el)return;const tl=el.querySelector('.tools');if(tl&&!tl.querySelector('[data-s]'))tl.insertAdjacentHTML('beforeend',`${isTrek(d)&&d.e>=2500?`<button class="tl" data-s="chk">${ic('gauge')}<span>Altitude check-in</span></button>`:''}${d.kind==='peak'&&climbOK(d)?`<button class="tl" data-s="climb" aria-pressed="${!!climbed()[d.id]}">${ic('crown')}<span>${climbed()[d.id]?'Summited ✓':'I summited it'}</span></button>`:''}<button class="tl" data-s="share">${ic('share')}<span>Share card</span></button>`);
 if(!el._s){el._s=1;el.addEventListener('click',e=>{const b=e.target.closest('[data-s]');if(!b)return;e.stopPropagation();const d=el._d||byId[cur];if(b.dataset.s==='chk'){checkSheet(d,null);return}if(b.dataset.s==='climb'){const on=climbToggle(d);b.setAttribute('aria-pressed',on);b.querySelector('span').textContent=on?'Summited ✓':'I summited it';buzz();return}shareSheet(d)},true)}}}
{const _m=mine;mine=async function(){await _m();const dlg=$('ts2');if(!dlg)return;const L=ladderPlan();if(!L.steps.length)return;const sb=dlg.querySelector('.sb');if(!sb||sb.querySelector('.lsteps'))return;
 sb.insertAdjacentHTML('afterbegin',`<div class="lbl">${ic('crown')}Your next steps</div><div class="lmine">${ladderHTML(L)}</div>`);sb.querySelector('.lmine').addEventListener('click',e=>{const b=e.target.closest('[data-plan],[data-id],[data-lmore],[data-o] [data-v]');if(!b)return;e.stopPropagation();dlg.close();if(b.dataset.plan){const d=byId[b.dataset.plan];isTrek(d)?planSheet(d):openD(d.id)}else if(b.dataset.id)openD(b.dataset.id);else ladderSheet()},true)};$('bt').onclick=mine}

/* ---------- scroll, sideways and zoom guards ---------- */
{// page scroll must come back whenever no full-screen view is open
 const OVER='.tmap.on,.story.on,.disc.on,dialog.pvw[open]';
 const sync=()=>{if(!document.querySelector(OVER)&&document.body.style.overflow==='hidden')document.body.style.overflow=''};
 document.addEventListener('close',()=>setTimeout(sync,40),true);document.addEventListener('click',()=>setTimeout(sync,250),true);
 addEventListener('pageshow',sync);document.addEventListener('visibilitychange',sync);setInterval(sync,1500);
 // stop the page itself from pinch- or double-tap-zooming (maps and panoramas handle their own pinch)
 const noZoom=e=>e.preventDefault();['gesturestart','gesturechange','gestureend'].forEach(n=>document.addEventListener(n,noZoom,{passive:false}));
 document.addEventListener('touchmove',e=>{if(e.scale!==undefined&&e.scale!==1)e.preventDefault()},{passive:false});
 // if the page was ever left zoomed or shifted sideways, put it back
 const fixX=()=>{if(window.scrollX)window.scrollTo(0,window.scrollY)};addEventListener('scroll',fixX,{passive:true});addEventListener('resize',fixX)}

/* ---------- open one peak or trek from a link: #go=Name@lat,lon (used by The Great Atlas) ---------- */
{const go=()=>{const m=/^#go=(.+)$/.exec(location.hash);if(!m)return;history.replaceState(null,'',location.pathname+location.search);
  let v='';try{v=decodeURIComponent(m[1])}catch(e){return}const at=v.lastIndexOf('@'),n=(at>0?v.slice(0,at):v).trim().toLowerCase(),[la,lo]=at>0?v.slice(at+1).split(',').map(Number):[NaN,NaN];
  const L=Object.values(byId).filter(d=>d.n.toLowerCase()===n);if(!L.length)return;const far=d=>isFinite(la)&&isFinite(lo)&&d.lat!=null?Math.hypot(d.lat-la,d.lon-lo):0;
  openD(L.sort((a,b)=>far(a)-far(b))[0].id)};
 setTimeout(go,900);addEventListener('hashchange',go)}
