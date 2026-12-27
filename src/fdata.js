/* ===== Trek reference data (typical itineraries; altitudes approximate, rounded) ===== */
// each day: [stage, sleeping altitude m, highest point that day m (optional)]
const IT={
'Everest Base Camp':[['Fly to Lukla, walk to Phakding',2610,2860],['Namche Bazaar',3440],['Rest day: Everest View hike',3440,3880],['Tengboche',3860],['Dingboche',4410],['Rest day: Nangkartshang hike',4410,5083],['Lobuche',4940],['Gorak Shep and Everest Base Camp',5164,5364],['Kala Patthar sunrise, down to Pheriche',4240,5644],['Namche Bazaar',3440],['Lukla',2860]],
'Gokyo Lakes':[['Fly to Lukla, walk to Phakding',2610,2860],['Namche Bazaar',3440],['Rest day in Namche',3440,3880],['Dole',4038],['Machhermo',4470],['Gokyo',4790],['Gokyo Ri sunrise',4790,5357],['Dole',4038],['Namche Bazaar',3440],['Lukla',2860]],
'Annapurna Circuit':[['Drive to Chame',2670],['Upper Pisang',3300],['Manang',3540],['Rest day: Ice Lake hike',3540,4600],['Yak Kharka',4050],['Thorong Phedi',4450],['Thorong La, down to Muktinath',3800,5416],['Jomsom',2720]],
'Annapurna Base Camp':[['Drive to Nayapul, walk to Ghandruk',1940],['Chhomrong',2170],['Bamboo',2310],['Deurali',3230],['Annapurna Base Camp via MBC',4130],['Down to Bamboo',2310],['Jhinu hot springs',1780],['Walk out, drive to Pokhara',820]],
'Poon Hill':[['Nayapul to Tikhedhunga',1540],['Ghorepani',2860],['Poon Hill sunrise, on to Tadapani',2630,3210],['Ghandruk',1940]],
'Mardi Himal':[['Kande to Forest Camp',2550],['Low Camp',2990],['High Camp',3580],['Mardi Base Camp viewpoint, back to Low Camp',2990,4500],['Siding, drive to Pokhara',1750]],
'Manaslu Circuit':[['Drive to Soti Khola',700],['Machha Khola',870],['Jagat',1340],['Deng',1860],['Namrung',2630],['Samagaun',3530],['Rest day: Manaslu Base Camp hike',3530,4800],['Samdo',3875],['Dharamsala',4460],['Larkya La, down to Bimthang',3590,5106],['Tilije',2300],['Dharapani, drive out',1860]],
'Langtang Valley':[['Drive to Syabrubesi',1460],['Lama Hotel',2470],['Langtang village',3430],['Kyanjin Gompa',3870],['Rest day: Tserko Ri',3870,4984],['Lama Hotel',2470],['Syabrubesi',1460]],
'Gosaikunda Lakes':[['Drive to Dhunche',1960],['Sing Gompa',3330],['Gosaikunda',4380],['Laurebina La, down to Ghopte',3430,4610],['Kutumsang',2470]],
'Tilicho Lake':[['Manang',3540],['Shree Kharka',4060],['Tilicho Base Camp',4150],['Tilicho Lake and back to Shree Kharka',4060,4919]],
'Upper Mustang':[['Jomsom to Kagbeni',2810],['Chele',3050],['Syangboche',3800],['Ghami',3520],['Tsarang',3560],['Lo Manthang',3840],['Rest day in Lo Manthang',3840],['Dhakmar',3820],['Ghiling',3570],['Chhusang',2980],['Jomsom',2720]],
'Markha Valley':[['Drive from Leh, walk Chilling to Skiu',3400],['Markha',3700],['Hankar',3950],['Nimaling',4720],['Kongmaru La, down to Chokdo',3650,5260]],
'Hampta Pass':[['Drive from Manali, walk to Chika',3100],['Balu ka Ghera',3600],['Hampta Pass, down to Shea Goru',3800,4270],['Chatru',3300]],
'Kedarkantha':[['Drive to Sankri',1950],['Juda ka Talab',2780],['Kedarkantha base',3430],['Summit, down to Hargaon',3100,3800],['Sankri',1950]],
'Roopkund':[['Drive to Lohajung',2340],['Didna',2450],['Ali Bugyal to Bedni Bugyal',3354],['Patar Nachauni',3700],['Bhagwabasa',4300],['Roopkund and Junargali, back to Bedni',3354,5029],['Wan, drive out',2450]],
'Valley of Flowers':[['Govindghat to Ghangaria',3050],['Valley of Flowers day hike',3050,3658],['Hemkund Sahib day hike',3050,4633],['Govindghat',1830]],
'Kashmir Great Lakes':[['Sonamarg to Nichnai',3500],['Nichnai Pass to Vishansar Lake',3650,4100],['Gadsar Pass to Gadsar Lake',3600,4200],['Satsar Lakes',3600],['Zaj Pass to Gangabal Lake',3570,4150],['Naranag',2270]],
'Tarsar Marsar':[['Aru to Lidderwat',2800],['Shekwas',3350],['Tarsar Lake',3800],['Tarsar Pass to Sundersar',3950,4000],['Homwas',3500],['Lidderwat',2800],['Aru',2414]],
'Goecha La':[['Yuksom to Sachen',2190],['Tshoka',2960],['Dzongri',4020],['Rest day: Dzongri Top',4020,4170],['Thansing',3930],['Lamuney',4180],['Goecha La viewpoint, back to Kokchurang',3700,4600],['Tshoka',2960],['Yuksom',1780]],
'Sandakphu–Phalut':[['Manebhanjan to Tumling',2970],['Kalipokhri',3100],['Sandakphu',3636],['Phalut',3600],['Gorkhey',2390],['Rimbik',2290]],
'K2 Base Camp & Concordia':[['Drive to Askole',3000],['Jhola',3200],['Paiju',3450],['Rest day in Paiju',3450],['Urdukas',4000],['Goro II',4300],['Concordia',4600],['K2 Base Camp and back',4600,5100],['Ali Camp',5000],['Gondogoro La, down to Khuspang',4700,5585],['Saicho',3400],['Hushe',3050]],
'Har Ki Dun':[['Drive to Sankri',1950],['Taluka to Puani Garaat',2500],['Kalkattiyadhar',2900],['Har Ki Dun',3566],['Kalkattiyadhar',2900],['Puani Garaat',2500],['Sankri',1950]],
'Rupin Pass':[['Drive to Dhaula',1550],['Sewa',1900],['Jiskun',2400],['Jhaka',2650],['Saruwas Thach',3400],['Dhanderas Thach',3600],['Upper waterfall camp',4100],['Rupin Pass, down to Ronti Gad',4000,4650],['Sangla',2700]],
'Pin Bhaba Pass':[['Drive to Kafnu',2400],['Mulling',3250],['Karah',3600],['Phutsirang',4400],['Bhaba Pass, down to Mangrungse',4100,4890],['Mud, Pin Valley',3800]],
'Bhrigu Lake':[['Gulaba to Rola Kholi',3600],['Bhrigu Lake and back',3600,4235],['Down to Vashisht',2000]],
'Triund':[['McLeod Ganj to Triund',2850],['Down to McLeod Ganj',2082]],
'Chopta–Tungnath–Chandrashila':[['Drive to Chopta',2680],['Tungnath and Chandrashila, back to Chopta',2680,4000]],
'Kailash Kora':[['Darchen to Dirapuk',4900],['Drolma La, down to Zutulpuk',4790,5630],['Back to Darchen',4575]],
'Druk Path':[['Paro to Jele Dzong',3480],['Jangchulakha',3770],['Jimilang Tsho',3870],['Simkota',4110],['Phajoding',3640],['Thimphu',2320]],
'Jomolhari Trek':[['Drukgyel to Shana',2850],['Thangthanka',3610],['Jangothang',4080],['Rest day at Jangothang',4080,4600],['Nyile La to Lingshi',4010,4870],['Shodu',4080],['Barshong',3600],['Dolam Kencho',3320],['Thimphu',2320]],
'Fairy Meadows & Nanga Parbat BC':[['Raikot Bridge to Fairy Meadows',3300],['Beyal Camp',3500],['Nanga Parbat Base Camp and back to Fairy Meadows',3300,3967],['Down to Raikot Bridge',1200]],
};
/* permits: rules of thumb as of 2026 — always confirm with the official office */
const RESTRICTED_NP=/Upper Mustang|Manaslu|Tsum|Nar Phu|Upper Dolpo|Lower Dolpo|Kanchenjunga|Limi|Api|Humla|Ruby Valley/;
const SCHENGEN=/France|Italy|Switzerland|Austria|Germany|Spain|Portugal|Andorra|Norway|Sweden|Finland|Iceland|Slovenia|Slovakia|Czechia|Poland|Hungary|Romania|Bulgaria|Greece|Croatia|Luxembourg|Belgium|Liechtenstein/,EUROPE=new RegExp(SCHENGEN.source+'|United Kingdom|Ireland|Faroe|Albania|Montenegro|Kosovo|Macedonia|Bosnia|Serbia|Cyprus');
function permitsOf(d){const c=d.c||'',n=d.n,r=d.r||'',L=[];
 if(/Nepal/.test(c)){
  if(RESTRICTED_NP.test(n))L.push(['Restricted Area Permit','Issued only through a registered Nepali agency; at least two trekkers with a licensed guide.']);
  if(/Everest|Khumbu|Rolwaling/.test(r))L.push(['Sagarmatha permits','Sagarmatha National Park entry plus the Khumbu Pasang Lhamu municipality permit.']);
  else if(/Annapurna|Dhaulagiri/.test(r))L.push(['ACAP permit','Annapurna Conservation Area entry, checked along the trail.']);
  else if(/Langtang|Manaslu/.test(r))L.push(['Park / conservation permit','Langtang National Park or Manaslu Conservation Area entry, depending on the route.']);
  else if(/Kangchenjunga/.test(r))L.push(['KCAP permit','Kanchenjunga Conservation Area entry.']);
  else L.push(['Park permit','National park or conservation area entry where the route enters one.']);
  L.push(['Guide and TIMS','Foreign trekkers in Nepal\'s national parks need a licensed guide; Indian citizens should check the current rule for them.'])}
 else if(/India/.test(c)){
  if(/Ladakh|Karakoram/.test(r))L.push(['Ladakh permits','Inner Line Permit for areas such as Nubra, Pangong and Tso Moriri, plus the Ladakh environment fee.']);
  if(/Sikkim/.test(r))L.push(['Sikkim permits','Khangchendzonga National Park entry; a registered guide and a permit from Yuksom or Gangtok.']);
  if(/Arunachal/.test(r))L.push(['Inner Line Permit','Needed for Arunachal Pradesh.']);
  if(/Garhwal|Kumaon/.test(r))L.push(['Forest / park permit','Uttarakhand forest or national park entry; Gangotri National Park routes have a daily quota.']);
  if(/Himachal|Kashmir/.test(r))L.push(['Local permits','Forest or wildlife-sanctuary entry on some routes; registration with local police on a few.']);
  if(!L.length)L.push(['Local permits','Forest or park entry where the route needs it.'])}
 else if(/Bhutan/.test(c))L.push(['Bhutan rules','A licensed Bhutanese operator, trekking permit and guide are required; a daily Sustainable Development Fee applies (lower for Indian citizens).']);
 else if(/Pakistan/.test(c))L.push([/K2|Concordia|Snow Lake|Gondogoro|Baltoro/.test(n)?'Restricted zone permit':'Open zone',/K2|Concordia|Snow Lake|Gondogoro|Baltoro/.test(n)?'Trekking permit through a registered Pakistani operator; a liaison officer may be required.':'No special permit for most open-zone treks; carry ID and register locally.']);
 else if(/China/.test(c))L.push(['Tibet permits','Tibet Travel Permit and, outside Lhasa, an Aliens\' Travel Permit; travel only on a guided tour. Kailash needs extra permits.']);
 else if(EUROPE.test(c)){
  L.push(['No trekking permit','Most European trails are free to walk. A few popular ones sell day slots or cap numbers, and mountain huts fill up early for July and August.']);
  if(/United Kingdom/.test(c))L.push(['UK visa','Indian citizens need a visitor visa.']);
  else if(/Ireland/.test(c))L.push(['Irish visa','Indian citizens need a visitor visa.']);
  else if(SCHENGEN.test(c))L.push(['Schengen visa','Indian citizens need one; the same visa covers all the Schengen countries.']);
  else if(/Faroe/.test(c))L.push(['Schengen visa','Ask for one marked as valid for the Faroe Islands too.']);
  else L.push(['Entry rules',/Cyprus/.test(c)?'Check the visa rule for your passport before you book.':'Check the visa rule for your passport. Several Balkan countries accept a valid Schengen visa.'])}
 else L.push(['Check locally','Park or route fees may apply.']);
 return L}
/* rough on-the-ground cost per person per day in ₹ (guide or agency, stays, food, permits; no flights) */
const COST={Nepal:[3500,7000],India:[1800,4000],Bhutan:[8000,15000],Pakistan:[4000,9000],China:[9000,18000],
 'Sri Lanka':[2500,6000],Myanmar:[4000,9000],Thailand:[3500,8000],Vietnam:[3000,7000],Laos:[3000,7000],Cambodia:[3000,7000],Malaysia:[4000,9000],Indonesia:[4000,9500],Philippines:[3500,8000],'Timor-Leste':[4000,9000],
 Japan:[7000,15000],'South Korea':[6000,13000],Taiwan:[6000,13000],Mongolia:[5000,11000],Russia:[5000,12000],Kazakhstan:[4000,9000],Kyrgyzstan:[3500,8000],Tajikistan:[3500,8500],Uzbekistan:[3500,8000],Turkmenistan:[5000,11000],Afghanistan:[5000,12000],
 Georgia:[3500,8000],Armenia:[3500,8000],Azerbaijan:[4000,9000],Iran:[3500,8000],Turkey:[4000,9000],Lebanon:[5000,11000],Jordan:[6000,13000],Israel:[8000,17000],Oman:[7000,15000],'Saudi Arabia':[8000,17000],'United Arab Emirates':[8000,17000],Yemen:[6000,13000],Iraq:[5000,11000],
 Tanzania:[18000,35000],Kenya:[12000,25000],Uganda:[15000,30000],Rwanda:[15000,30000],Ethiopia:[5000,11000],Morocco:[3500,8000],Egypt:[4000,9000],'South Africa':[5000,11000],Lesotho:[4000,9000],Namibia:[7000,15000],Madagascar:[5000,11000],Cameroon:[6000,13000],
 'United States':[9000,20000],Canada:[9000,20000],Mexico:[4500,10000],Guatemala:[4000,9000],'Costa Rica':[6000,13000],Peru:[5000,12000],Bolivia:[4500,10000],Ecuador:[5000,11000],Colombia:[4500,10000],Venezuela:[5000,11000],Argentina:[8000,18000],Chile:[8000,18000],Brazil:[6000,13000],
 Switzerland:[14000,28000],France:[9000,20000],Italy:[9000,20000],Austria:[9000,19000],Germany:[9000,19000],Spain:[7000,16000],Portugal:[6000,13000],Andorra:[8000,17000],Norway:[11000,24000],Sweden:[10000,22000],Iceland:[12000,26000],'United Kingdom':[9000,20000],Ireland:[9000,19000],
 Slovenia:[6000,13000],Slovakia:[4500,10000],Czechia:[5000,11000],Poland:[4500,10000],Romania:[4000,9000],Bulgaria:[4000,9000],Greece:[6000,13000],Albania:[3500,8000],Montenegro:[4000,9000],Serbia:[4000,9000],Macedonia:[3500,8000],Bosnia:[3500,8000],Kosovo:[3500,8000],Hungary:[4500,10000],Ukraine:[3500,8000],Croatia:[6000,13000],Finland:[10000,22000],'Faroe Islands':[12000,26000],Cyprus:[6000,13000],Liechtenstein:[13000,27000],Luxembourg:[9000,19000],Belgium:[8000,18000],
 'New Zealand':[9000,20000],Australia:[9000,20000],'Papua New Guinea':[10000,22000],Fiji:[7000,15000]};
function costOf(d,days){const k=Object.keys(COST).find(k=>(d.c||'').includes(k));if(!k)return null;const [a,b]=COST[k];return[a*days,b*days,k]}
/* nature calendar: month numbers 1-12 */
const NATURE=[
 {t:'Rhododendron forests in bloom',m:[3,4],d:'Red, pink and white rhododendrons light up the mid-hill forests.',k:['Poon Hill','Sandakphu–Phalut','Goecha La','Langtang Valley','Khopra Ridge']},
 {t:'Valley of Flowers at its peak',m:[7,8],d:'Monsoon meadows carpeted with alpine flowers.',k:['Valley of Flowers','Hemkund Sahib']},
 {t:'Brahma Kamal season',m:[8,9],d:'The sacred high-altitude lotus flowers on rocky slopes above 4,000 m.',k:['Hemkund Sahib','Roopkund','Kedartal']},
 {t:'Wildflowers of the Kashmir lakes',m:[7,8],d:'Meadows between the alpine lakes turn purple and yellow.',k:['Kashmir Great Lakes','Tarsar Marsar']},
 {t:'Green bugyals after the rains',m:[8,9,10],d:'High meadows of Garhwal at their greenest.',k:['Ali–Bedni Bugyal','Dayara Bugyal','Panwali Kantha','Roopkund']},
 {t:'Dzukou lily',m:[6,7],d:'The pink-white lily found only in this valley flowers in early summer.',k:['Dzukou Valley']},
 {t:'Snow leopard season',m:[1,2,3],d:'Cats come lower in winter; Hemis National Park near Markha is the classic place to look.',k:['Markha Valley','Chadar (Frozen River)']},
 {t:'Frozen Zanskar river',m:[1,2],d:'The river freezes hard enough to walk on, the only winter route through the gorge.',k:['Chadar (Frozen River)']},
 {t:'Red pandas on the Singalila ridge',m:[3,4,5],d:'Spring is the best chance to see them in Singalila National Park.',k:['Sandakphu–Phalut']},
 {t:'Black-necked cranes arrive',m:[11,12,1,2],d:'Endangered cranes winter in the glacial valley of Phobjikha.',k:['Gangtey Nature Trail']},
 {t:'Apricot blossom in Hunza',m:[3,4],d:'Orchards along the valley flower white and pink below the peaks.',k:['Patundas Meadows','Batura Glacier','Rakaposhi Base Camp']},
 {t:'Autumn colours in Hunza and Kashmir',m:[10,11],d:'Poplars and chinars turn gold; skies are at their clearest.',k:['Batura Glacier','Naltar Lakes','Tarsar Marsar']},
 {t:'Snow treks of Garhwal',m:[12,1,2,3],d:'Deep snow on easy summits, with Himalayan monal in the forests.',k:['Kedarkantha','Chopta–Tungnath–Chandrashila','Dayara Bugyal','Nag Tibba']},
 {t:'Clearest Himalayan views',m:[10,11],d:'Post-monsoon air: the classic season for the big Nepal treks.',k:['Everest Base Camp','Annapurna Circuit','Manaslu Circuit','Gokyo Lakes']},
];
