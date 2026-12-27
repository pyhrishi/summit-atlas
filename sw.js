/* Summits service worker
   - app shell (page, data, 3D library, terrain) : stale-while-revalidate -> instant repeat loads
   - photos (ph/*.webp)                          : cache-first, kept forever (file names never change)
   - treks saved for offline (summit-trails)     : kept across app updates, used when the network is slow or gone
*/
const SHELL='summit-shell-v20',IMG='summit-img',TRAIL='summit-trails';
const PRE=['./','cloud-sync.js','three.min.js','topo.png','manifest.json?v=2','icon-192.png?v=2'];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(SHELL).then(c=>c.addAll(PRE.map(u=>new Request(u,{cache:'reload'})))).catch(()=>{}))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('summit-')&&k!==SHELL&&k!==IMG&&k!==TRAIL).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(u.origin===location.origin&&u.pathname.includes('/ph/')){e.respondWith(caches.open(IMG).then(c=>c.match(r).then(h=>h||fetch(r).then(res=>{if(res.ok)c.put(r,res.clone());return res}))));return}
 const same=u.origin===location.origin,font=/fonts\.(googleapis|gstatic)\.com/.test(u.host);
 if(!same&&!font)return;
 if(same&&u.pathname.includes('/packs/'))return;
 if(r.mode==='navigate'){e.respondWith(caches.open(SHELL).then(c=>{const net=fetch(r.url,{cache:'no-cache',credentials:'same-origin'}).then(res=>{if(res.ok)c.put('./',res.clone());return res});e.waitUntil(net.catch(()=>{}));
  return Promise.race([net,new Promise(ok=>setTimeout(ok,1500))]).then(res=>res||c.match('./').then(h=>h||net)).catch(()=>c.match('./'))}));return}
 if(same&&(u.pathname.includes('/data/trails/')||u.pathname.endsWith('/texts.json'))){e.respondWith(caches.open(TRAIL).then(async t=>{const exact=await t.match(r);if(exact)return exact;const old=await t.match(r,{ignoreSearch:true}),c=await caches.open(SHELL),had=await c.match(r);if(had)return had;
  const net=fetch(r).then(res=>{if(res.ok)e.waitUntil(c.put(r,res.clone()));return res});if(!old)return net;return Promise.race([net,new Promise(ok=>setTimeout(ok,4000))]).then(res=>res&&res.ok?res:old).catch(()=>old)}));return}
 const key=r;
 e.respondWith(caches.open(SHELL).then(c=>c.match(key,{ignoreSearch:r.mode==='navigate'}).then(h=>{const net=fetch(r).then(res=>{if(res.ok)c.put(key,res.clone());return res}).catch(()=>h);if(h){e.waitUntil(net);return h}return net})))});
