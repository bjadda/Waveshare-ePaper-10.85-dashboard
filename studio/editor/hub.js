// Device APIs only run on the authenticated editor. A downloaded HTML file has no credentials.
async function hubRequest(route, payload, png=false){
 const response=await fetch('/api/hub'+route,{cache:'no-store',...(payload?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}:{})});
 if(response.status===401){location.replace('/');throw Error('Please sign in again.')}
 if(response.ok&&png)return response.blob();
 const data=await response.json().catch(()=>({}));
 if(!response.ok)throw Error(data.error||'Could not reach the Pi. Try again shortly.');
 return data
}
function deviceProject(){
 const {readings,...layout}=state;
 const project=clone(layout);
 // Materialize the effective presets so new themes and old projects rotate identically.
 for(const k of Object.keys(project.layouts))project.appearances[k]=clone(sheet(k));
 return project
}
const hubNames={homeassistant:'Home Assistant',github:'GitHub',bambu:'Bambu Lab',roborock:'Roborock',weather:'Weather',calendar:'Calendar',system:'This Pi',derived:'Calculated',clock:'Clock',vacuum:'Roborock',p1:'Printer 1',p2:'Printer 2',ev:'Electric car',lab:'Home lab',sky:'Sky & time',git:'GitHub',agenda:'Calendar'};
const hubName=k=>({p1:hub?.labels.p3c,p2:hub?.labels.a1,ev:hub?.labels.ev})[k]||hubNames[k]||READ_GROUPS[k]?.[0]||pretty(k||'Other');
const ago=ts=>!ts?'Waiting':Date.now()/1000-ts<60?'Just now':Math.max(1,Math.floor((Date.now()/1000-ts)/60))+' min ago';
const hFields=()=>hub?.readings.fields||{};
const clockKeys=new Set('time date weekday month dayCount year week untilMidnight dayPct'.split(' '));
const hState=f=>({live:'Live',stale:'Stale',unavailable:'Unavailable',reconnect:'Sign in again',disconnected:'Disconnected'})[f?.state]||'Not linked';
const hubSource=k=>clockKeys.has(k)?'Clock on Pi':hFields()[k]?hubName(hFields()[k].provider)+' · '+hState(hFields()[k]):'Not linked';
const hDisplay=(f,k='')=>{
 if(!f||f.value==null||f.state!=='live')return '—';
 const v=f.value,u=f.unit||'';
 if(typeof v==='boolean'){
   const pair=k==='door'?['Closed','Open']:k==='cable'?['Unplugged','Plugged in']:k.startsWith('motion')?['Clear','Motion']:k.endsWith('online')?['Offline','Online']:k.endsWith('error')?['None','Fault']:['No','Yes'];
   return pair[Number(v)]
 }
 if(k==='sunrise'||k==='sunset')return fromMin(v);
 if(u==='min'&&Number.isFinite(v))return shortDuration(Math.round(v));
 return (typeof v==='number'?Math.round(v*100)/100:v)+(u&&(!/^(°|%)/.test(u))?' ':'')+u
};
function hubValues(a){
 const fields=hFields();
 for(const key of new Set([...Object.keys(a),...Object.keys(hub.catalog),...Object.keys(fields),...Object.keys(hub.bindings),...Object.values(state.layouts).flatMap(list=>list.flatMap(t=>(t.readout?.items||[]).map(i=>i.key)))])){
  if(clockKeys.has(key))continue;
  const f=fields[key],d=hub.catalog[key],old=a[key];
  const label=d?.label||f?.label||old?.label||'Unlinked reading';
  const symbol={robotStatus:'vacuum',robotBattery:'battery',robotTime:'clock',robotArea:'home',robotError:'warning',robotFilter:'air',robotProgress:'vacuum',robotBrush:'vacuum',piTemp:'temperature',piRAM:'memory',piCPU:'cpu',repo:'code',branch:'branch',commit:'code'}[key];
  a[key]={key,label,short:old?.short||label,icon:symbol||old?.icon||'link',val:hDisplay(f,key),v:typeof f?.value==='number'&&f.state==='live'?f.value:0}
 }
}
function hubGroups(){
 if(!onPi)return;
 const live=[],fields=hFields();
 HA_SEEN.clear();
 for(const [k,f] of Object.entries(fields)){
  if(f.provider==='homeassistant')HA_SEEN.add(k);
  if(f.state==='live')live.push(k)
 }
 for(const [k,f] of Object.entries({...hub.catalog,...fields})){
  const g=k.startsWith('custom_')?'custom':f.group;
  if(!READ_GROUPS[g])READ_GROUPS[g]=[g==='custom'?'My sensors':hubName(g),''];
  if(!groupKeys(g).includes(k))READ_GROUPS[g][1]=(READ_GROUPS[g][1]+' '+k).trim()
 }
 for(const g of ['p1','p2','ev'])READ_GROUPS[g][0]=hubName(g);
 READ_GROUPS.live=['Live on this Pi',[...live,...clockKeys].join(' ')];
 READ_GROUPS.ha=['Home Assistant',[...HA_SEEN].join(' ')];
 $('seenList').textContent=live.length+' live readings';
 $('seenList').onclick=()=>{$('mGroup').value='live';$('mSearch').value='';mAvailable()};
 if(md.open){mdBank=readValues(state.readings,new Date());mDraw()}
 $('demoBtn').innerHTML='<span class="hbLamp"></span>Connections'+(live.length?' · '+live.length:'');
 $('demoBtn').title='Integration Hub · '+ago(hub.readings.ts)
}
let hQueue=Promise.resolve(),hFrames=new Map(),hSerial=0,hRailSerial=0;
async function hubPreview(k,token=0,project=deviceProject(),at=null){
 const id=JSON.stringify([k,project.layouts[k],project.appearances[k],project.displayAll,project.photos?.map(p=>[p.id,p.positive,p.album]),hub.readings.ts,hub.version,Math.floor(Date.now()/60000),at]);
 if(token){await new Promise(r=>setTimeout(r,100));if(token!==renderToken)return}
 if(hFrames.has(id))return hFrames.get(id);
 // Serialize expensive previews on a Zero W and drop superseded edits before sending.
 const work=hQueue.then(async()=>{
  if(token&&token!==renderToken)return;
  if(hFrames.has(id))return hFrames.get(id);
  const blob=await hubRequest('/preview',{project,board:k,at},true);
  const url=URL.createObjectURL(blob),img=new Image(),out=document.createElement('canvas');
  try{
   img.src=url;await img.decode();out.width=1360;out.height=480;
   out.getContext('2d').drawImage(img,0,0)
  }finally{URL.revokeObjectURL(url)}
  if(hFrames.size>30)hFrames.delete(hFrames.keys().next().value);
  hFrames.set(id,out);return out
 });
 hQueue=work.catch(()=>{});return work
}
function hubPaintError(msg){
 const c=$('paper').getContext('2d');c.fillStyle='#fff';c.fillRect(0,0,1360,480);c.fillStyle='#000';c.font='600 40px Barlow';c.fillText('Preview unavailable',54,195);c.font='32px Barlow';c.fillText(msg,54,260,1240);
 $('saved').textContent=msg
}
async function hubRail(){
 const v=++hRailSerial;
 for(const img of $$('#rail [data-profile] img'))if(!img.dataset.received)img.style.visibility='hidden';
 await new Promise(r=>setTimeout(r,420));
 for(const k of [...keys]){
  if(v!==hRailSerial||document.hidden)return;
  if(k===current)continue;
  try{const out=await hubPreview(k);if(v===hRailSerial)setProfilePreview(k,out)}catch{return}
 }
}
const hb=document.createElement('dialog');hb.id='hubBox';hb.className='pDialog';hb.setAttribute('aria-labelledby','hbTitle');
const hubButton=(cmd,label,cls='',attrs='')=>'<button type="button" class="'+cls+'" data-hb="'+cmd+'" '+attrs+'>'+label+'</button>';
const hubInput=(id,label,type='text',value='',hint='')=>'<label>'+safe(label)+'<input id="'+id+'" type="'+type+'" value="'+safe(value)+'" placeholder="'+safe(hint)+'" autocomplete="off" spellcheck="false"></label>';
const hAuth=extra=>({revision:hub.revision,version:hub.version,...extra});
const hubLink=(url,label)=>'<a target="_blank" rel="noopener noreferrer" href="'+safe(url)+'">'+safe(label)+' ↗</a>';
const hubHint=msg=>'<p class="hbHint">'+msg+'</p>';
const hbStatus=(msg,err=false)=>{const el=$('hbStatus');el.textContent=msg;el.classList.toggle('err',err);el.hidden=!msg};
function hbPage(title,intro,html,back='home'){
 hSerial++;
 $('hbTitle').textContent=title;$('hbIntro').textContent=intro;
 $('hbBack').hidden=!back;$('hbBack').dataset.hb=back||'home';
 $('hbBody').innerHTML=html;$('hbBody').scrollTop=0;hbStatus('');
 if(!hb.open)hb.showModal()
}
function hubOpen(){
 if(!onPi)return hbPage('Connect your display','Open the Integration Hub on your Pi to use live data.',
   '<div class="hbSteps"><b>1 · Open Paperboard on the Pi</b><p>Install the latest firmware, then sign in from the same network. The display code or password stays on your Pi.</p>'+hubLink('https://epaper.local/editor#connections','Open epaper.local')+' &nbsp; '+hubLink('http://127.0.0.1:10885/editor#connections','Use the Windows setup connection')+
   '<b>2 · Connect your services</b><p>Find Home Assistant devices, confirm printer and vacuum readings, or choose a GitHub repository. This offline file only has example values.</p><b>3 · Take these profiles with you</b><p>Save your layouts and timing below. In the Pi’s Connections panel choose Import profiles. Your accounts stay separate.</p>'+hubButton('download','Download profiles','primary')+'</div>',null);
 const fields=hFields(),live=Object.entries(fields).filter(([,v])=>v.state==='live');
 const count=(...groups)=>live.filter(([,v])=>groups.includes(v.group)).length;
 const n=(p,...groups)=>groups.length?count(...groups):live.filter(([,v])=>v.provider===p).length;
 const card=(key,title,icon,desc,configured,total,route=key)=>{
  const provider=hub.readings.providers[key],status=provider?.state;
  let state='off',note='Connect';
  if(configured&&['reconnect','stale','unavailable'].includes(status)){state='warn';note=hState(provider)}
  else if(total){state='live';note=total+' live'}
  else if(configured){
   if(key==='roborock'){state='warn';note='Unavailable'}
   else{state='pending';note='Check setup'}
  }
  return '<button data-hb="'+route+'" class="hbCard" data-state="'+state+'"><i>'+ico(icon)+'</i><span><strong>'+safe(title)+'</strong><small>'+safe(desc)+'</small></span><em>'+safe(note)+'</em></button>'
 };
 const first=hub.setup||!hub.project;
 const standby='<small id="hbPanelStatus">'+safe(panelStatus())+'</small>';
 hbPage(first?'Connect your display':'Integration Hub',first?'Connect once, check your readings, then choose what to show.':'Shared by every profile and dashboard on this Pi.',
 '<div class="hbSummary"><div><b>'+live.length+' live readings</b><small>'+safe(ago(hub.readings.ts))+' · '+(hub.enabled?'Visual profiles active':'Current display preserved')+'</small>'+standby+'</div>'+hubButton('library','Data library '+ico('right'),'bordered')+'</div>'+
 '<div class="hbCards">'+card('homeassistant','Home Assistant','house',hub.ha.active?'Find devices and review mappings':'Pair once for all your home devices',hub.ha.active,n('homeassistant'),'ha')+
 card('github','GitHub','code',hub.github.repo||'Repository, issues and builds',hub.github.enabled,n('github'))+
 card('bambu','Bambu Lab','printer',hub.direct?'Local printer connection':'Up to two printers via Home Assistant',hub.direct,hub.direct?n('bambu'):n('bambu','p1','p2'))+
  card('roborock','Roborock','vacuum','Cleaning, battery and maintenance',Object.entries(hub.bindings).some(([key,id])=>id&&hub.catalog[key]?.group==='vacuum'),n('roborock','vacuum'))+
 card('ev','Electric car','car','Battery, range and charging',false,count('ev'))+
 card('weather','Weather','sun','Local forecast and daylight',Boolean(hub.location.lat||hub.location.lon),n('weather'))+
 editionCards()+
 '</div><div class="hbLinks">'+hubButton('recommend','Suggested dashboards','bordered')+hubButton('import','Import profiles','bordered')+hubButton('share','Share template','bordered')+hubButton('download','Private backup','bordered')+'<input type="file" id="hbFile" accept=".json,.html" hidden></div>'+
 '<div class="hbBottom"><a href="/?device" target="_blank" rel="noopener">Device &amp; classic settings ↗</a>'+(hub.enabled?hubButton('classic','Use classic display'):'')+hubButton('close',first?'Continue to dashboards':'Back to editor','primary')+'</div>',null)
}
function hubHA(){
 const ha=hub.ha;
 hbPage('Home Assistant',ha.active?'Connection saved on this Pi. Choose which readings to use.':'Use your existing account. Paperboard will return here after approval.',
 '<div class="hbSteps">'+(ha.active?'<div class="hbRow"><b>'+safe(ha.paired?'Using this Pi’s existing sign-in':ha.oauth?'Authorized with Home Assistant':'Dedicated token saved')+'</b>'+hubButton('discover','Find sensors','primary')+'</div>':'')+
 (ha.available&&!ha.paired?hubButton('pair','Use this Pi’s existing sign-in','primary'):'')+
 hubInput('hbUrl','Home Assistant address','text',ha.url||'http://homeassistant.local:8123')+
 hubButton('loginHA',ha.active?'Sign in with another account':'Sign in with Home Assistant','primary')+
 hubHint('Approve access on your Home Assistant page. Use a dedicated, non-admin account. The connection inherits its permissions.')+
 '<details><summary>Use a long-lived access token</summary>'+hubInput('hbToken','Dedicated Home Assistant token','password')+hubButton('tokenHA','Verify and connect','bordered')+'</details>'+
 (ha.active?hubButton('forgetHA','Disconnect Home Assistant','danger'):'')+'</div>')
}
function hubDevice(key){
 const [title,help,slug]={
  bambu:['Bambu Lab','Select both printers from Home Assistant, or pair a single supported printer over your local network.','bambu_lab'],
  roborock:['Roborock','Use Home Assistant to verify your Roborock email and connect your vacuum. Then select battery, cleaning status, area and maintenance readings.','roborock'],
  ev:['Electric car','Connect your vehicle in Home Assistant and choose the battery, range, cable and charging sensors.','']
 }[key];
 const url=slug==='bambu_lab'?'https://github.com/greghesp/ha-bambulab':slug?'https://my.home-assistant.io/redirect/config_flow_start/?domain=roborock':'https://www.home-assistant.io/integrations/#car';
 hbPage(title,help,'<div class="hbSteps"><div class="hbRow"><b>Via Home Assistant</b>'+hubButton(hub.ha.active?'scan-'+key:'ha',hub.ha.active?'Find '+(key==='bambu'?'printers':key==='ev'?'car sensors':'vacuum'):'Connect Home Assistant','primary')+'</div>'+
 hubLink(url,key==='roborock'?'Add Roborock to Home Assistant':key==='bambu'?'Set up the community Bambu Lab integration':'Vehicle integration guide')+
 (key==='bambu'?'<details '+(hub.direct?'open':'')+'><summary>Direct LAN connection · Printer 1</summary>'+hubHint('Use the printer’s Network and Device screens. The Pi must reach your printer over the same network. This reads reports only.')+hubInput('hbIP','Local printer IP')+hubInput('hbSerial','Serial number')+hubInput('hbAccess','LAN access code','password')+hubButton('lan','Test and connect','primary')+(hub.direct?hubButton('forgetLAN','Disconnect LAN printer','danger'):'')+'</details>':'')+
 '</div>')
}
function hubGit(){
 const g=hub.github;
 hbPage('GitHub','Paste a repository URL to start. Public repositories work without signing in.',
 '<div class="hbSteps">'+hubInput('hbRepo','Repository','text',g.repo,'owner/repository')+
 (g.app?'<div class="hbRow">'+hubButton('gitApp',g.oauth?'Reconnect GitHub':'Sign in with GitHub','bordered')+(g.oauth?hubButton('gitRepos','Choose repository','bordered'):'')+'</div><div id="hbCode"></div>':'')+
 (g.signed?'<label class="hbCheck"><input type="checkbox" id="keepGit" checked> Use the saved GitHub sign-in</label>':'')+
 '<details><summary>Private repository · read-only token</summary><p>Choose only the repository you want. Grant read access to Issues, Pull requests, Contents and Actions.</p>'+hubLink('https://github.com/settings/personal-access-tokens/new?name=Paperboard&contents=read&actions=read&issues=read&pull_requests=read','Create a fine-grained token')+hubInput('hbPat','GitHub token','password')+'</details>'+
 hubButton('verifyGit','Check repository and connect','primary')+hubHint('Pull requests, issues, the latest commit and available workflow results refresh every 15 minutes.')+
 ((g.signed||g.repo)?hubButton('forgetGit','Disconnect GitHub','danger'):'')+'</div>')
}
async function gitLogin(){
 const currentPage=hSerial,result=await hubRequest('/github/start',hAuth({}));
 if(currentPage!==hSerial)return;
 $('hbCode').innerHTML='<b>Enter '+safe(result.user_code)+' on GitHub</b><p>Only approve your own request. Install the GitHub App on the repositories you choose.</p>'+hubLink('https://github.com/login/device','Continue to GitHub');
 let interval=result.interval;
 while(hb.open&&hSerial===currentPage){
  await new Promise(r=>setTimeout(r,interval*1000));
  if(!hb.open||hSerial!==currentPage)return;
  const data=await hubRequest('/github/poll',{flow:result.flow});
  if(!data.pending){hub=await hubRequest('');hubGit();await gitRepos();return}
  interval=data.interval||interval
 }
}
async function gitRepos(){
 const result=await hubRequest('/github/repos',hAuth({}));
 const repo=$('hbRepo');if(!repo)return;
 $('hbCode').innerHTML='<label>Authorized repositories<select id="hbRepos"><option value="">Choose…</option></select></label>';
 for(const name of result.repositories)$('hbRepos').add(new Option(name,name));
 $('hbRepos').onchange=()=>repo.value=$('hbRepos').value;
 if(!result.repositories.length)hbStatus('Install the GitHub App on your repository and try again.',true)
 else if(result.more)hbStatus('More repositories are available. Enter owner/repository directly.')
}
function hubWeather(){
 hbPage('Weather','Choose the nearest town. Open-Meteo requires no account.',
  '<div class="hbSteps">'+(hub.ha.active?hubButton('haGeo','Use Home Assistant location','bordered'):'')+hubButton('geo','Use my approximate location','bordered')+
  '<div class="hbPair">'+hubInput('hbLat','Latitude','number',hub.location.lat)+hubInput('hbLon','Longitude','number',hub.location.lon)+'</div>'+
  hubHint('Only the coordinates saved here are sent to Open-Meteo. The location button rounds to two decimal places.')+hubButton('forecast','Check forecast and save','primary')+'</div>');
 for(const id of ['hbLat','hbLon'])$(id).step='any'
}

let hbSensors=[],hbMap={},hbLabels={},hbGroup='',hbLimit=40;
function hLibrary(){
 const rows=Object.entries({...hub.catalog,...hFields()}).sort(([,a],[,b])=>Number(b.state==='live')-Number(a.state==='live'));
 hbPage('Data library','Choose a reading for the selected tile. The same reading is available to every profile.',
  '<div class="hbRow"><input id="hbFilter" type="search" placeholder="Filter devices, readings and units" aria-label="Filter readings">'+hubButton(hub.ha.active?'discover':'ha','Find sensors','bordered')+'</div>'+
  '<div class="hbScroll" id="hbResults"></div>');
 const filter=$('hbFilter');
 function show(){
  const q=filter.value.trim().toLowerCase();
  $('hbResults').innerHTML=rows.filter(([k,f])=>(k+' '+f.label+' '+hubName(f.group)+' '+(f.device||'')+' '+f.unit+' '+hubName(f.provider||'')).toLowerCase().includes(q)).map(([k,f])=>
    '<button data-hb="pick" data-key="'+safe(k)+'" class="hbReading" '+(f.state==='live'?'':'disabled')+'><span>'+safe(f.label)+'<small>'+safe(hubName(f.group))+' · '+safe(f.state?hubSource(k):'Not linked')+'</small></span><span>'+safe(hDisplay(f,k))+'<small>'+safe(f.ts?ago(f.ts):f.unit)+'</small></span>'+ico('plus')+'</button>').join('')||hubHint('No readings match this filter.')
 }
 filter.oninput=show;show()
}
function hSuggestions(){
 const fields=hFields(),available=Object.keys(fields).filter(k=>fields[k].state==='live');
 const choices=[
  ['at-home','grid living charge p1pct p2pct outside'],['print-bench','p1pct p1status p2pct p2status'],['code-desk','repo commit issues prs'],['pipeline','commits reviews build'],['grove','living outside bedroom co2 workshop'],['indoor-climate','co2 living bedroom indoorRH'],['energy-window','grid daily rate'],['departure','charge range cable'],['home-lab','cpu1 dns router internet'],['hour-by-hour','outside wind rain weather'],['daylight','sunrise sunset'],['house-check','door motionUp lightsOn robotFilter'],['after-dark','time']
 ].filter(([k])=>originalKeys.includes(k)).map(([k,ids])=>[k,ids.split(' ').filter(key=>available.includes(key)||clockKeys.has(key))]).filter(([,a])=>a.length).sort((a,b)=>b[1].length-a[1].length);
 const vacuum=available.filter(k=>fields[k].group==='vacuum');
 const missing=available.length?'Based on readings from your Pi. Each choice adds an editable copy to '+activeProfile().label+'.':'Connect a service to unlock more suggestions. The clock can run by itself.';
 hbPage('Suggested dashboards',missing,'<div class="hbSuggest">'+(vacuum.length?'<button data-hb="makeRobot"><b>Cleaning station</b><small>'+vacuum.length+' vacuum readings · live</small>'+ico('plus')+'</button>':'')+
  choices.map(([k,found])=>'<button data-hb="add" data-key="'+safe(k)+'"><span><b>'+safe(exampleName(k))+'</b><small>'+safe(found.map(id=>fields[id]?.label||'Time').slice(0,4).join(' · '))+'</small></span>'+ico('plus')+'</button>').join('')+'</div>'+hubButton('examples','Browse all examples','bordered'))
}
function makeVacuum(){
 const keys=Object.keys(hFields()).filter(k=>hFields()[k].group==='vacuum'&&hFields()[k].state==='live').sort((a,b)=>Number(b==='robotStatus')-Number(a==='robotStatus')).slice(0,8);
 if(!keys.length)return;
 hb.close();addSavedBoard('at-home',false,'Cleaning station');
 const list=[{kind:'sky-clock',x:0,y:0,w:7,h:8},{kind:'sensor',x:7,y:0,w:17,h:8,title:'Roborock',readout:readPack(keys)}];
 commit(list,1);refreshRail()
}
async function hDiscover(group=''){
 const ver=hSerial;hbStatus('Finding Home Assistant devices…');
 const result=await hubRequest('/discover',hAuth({}));
 if(ver!==hSerial||!hb.open)return;
 hbSensors=result.sensors;hbGroup=group;hbMap={...hub.bindings};hbLabels={...hub.labels};
 mapPage()
}
function mapPage(){
 const groups={bambu:'Bambu Lab',roborock:'Roborock',ev:'Electric car',rooms:'Rooms',energy:'Power',agenda:'Calendar'};
 hbPage('Choose readings',hbSensors.length+' sensors found. Confirm the suggested matches or assign a sensor to another field.',
 '<div class="hbRow"><input type="search" id="hbFilter" placeholder="Find a device or sensor" aria-label="Find a device or sensor"><select id="hbGroup" aria-label="Device type"><option value="">All sensors</option><option value="linked">Selected</option>'+Object.entries(groups).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')+'</select></div>'+
 '<details><summary>Device names</summary><div class="hbPair">'+Object.entries({p3c:'Printer 1',a1:'Printer 2',ev:'Electric car'}).map(([k,v])=>hubInput('hb-'+k,v,'text',hbLabels[k])).join('')+'</div></details>'+
 '<div class="hbRow">'+hubButton('suggest','Select confident matches','bordered')+'<small id="hbSelected"></small></div><div id="hbResults" class="hbScroll"></div>'+
 '<div class="hbBottom">'+hubButton('saveMap','Save readings','primary')+'</div>');
 for(const k of ['p3c','a1','ev'])$('hb-'+k).oninput=e=>hbLabels[k]=e.target.value;
 $('hbGroup').value=hbGroup;
 $('hbGroup').onchange=e=>{hbGroup=e.target.value;hbLimit=40;mapRows()};
 $('hbFilter').oninput=()=>{hbLimit=40;mapRows()};hbLimit=40;mapRows()
}
function mapping(s){
 const found=Object.keys(hbMap).find(k=>hbMap[k]===s.id);
 if(found)return found;
 return Object.entries(hFields()).find(([k,v])=>!Object.hasOwn(hbMap,k)&&v.provider==='homeassistant'&&v.id===s.id)?.[0]||''
}
function sensorMatches(s){
 const q=$('hbFilter').value.trim().toLowerCase();
 const g=hbGroup,groupMatch=!g||(g==='linked'?!!mapping(s):g==='bambu'?['p1','p2','printer'].includes(s.group):g==='roborock'?s.group==='vacuum':s.group===g);
 return groupMatch&&[s.id,s.device,s.label,s.unit,s.hint].join(' ').toLowerCase().includes(q)
}
function targetLabel(key){
 const f=hub.catalog[key];return f?hubName(f.group)+' · '+f.label+(f.unit?' ('+f.unit+')':''):'My sensors · Keep original name'
}
function mapRows(){
 const visible=hbSensors.filter(sensorMatches),rows=$('hbResults'),top=rows.scrollTop;
 const selected=hbSensors.filter(mapping).length;
 $('hbSelected').textContent=selected+' selected · '+visible.length+' results';
 rows.innerHTML=visible.slice(0,hbLimit).map(s=>{
  const chosen=mapping(s),id=hbSensors.indexOf(s),target=chosen||s.hint||'custom';
  return '<div class="hbMapRow"><label><input type="checkbox" data-link="'+id+'" '+(chosen?'checked':'')+'><span>'+safe(s.label)+'<small>'+safe(s.device)+' · '+safe(s.id)+'</small></span></label><b>'+safe(s.state==='live'?hDisplay(s):hState(s))+'</b><select aria-label="Field for '+safe(s.label)+'" data-target="'+id+'"><option value="'+safe(target)+'">'+safe(targetLabel(target))+'</option></select></div>'
 }).join('')+(visible.length>hbLimit?hubButton('moreSensors','Show more sensors','bordered'):'')||
  hubHint('No matching sensors. Choose All sensors to assign a reading manually, or check your Home Assistant integration.');
 rows.scrollTop=top;
 for(const select of rows.querySelectorAll('select')){
  function expand(){
   if(select.options.length>1)return;
   if(select.value!=='custom')select.add(new Option('My sensors · Keep original name','custom'));
   for(const k of Object.keys(hub.catalog))if(select.value!==k)select.add(new Option(targetLabel(k),k))
  }
  select.onfocus=select.onpointerdown=expand;
  select.onchange=()=>{setMap(hbSensors[select.dataset.target],select.value);mapRows()}
 }
 for(const input of rows.querySelectorAll('[data-link]'))input.onchange=()=>{
  const s=hbSensors[input.dataset.link];setMap(s,input.checked?input.closest('.hbMapRow').querySelector('select').value:'');mapRows()
 }
}
function setMap(s,target){
 const old=mapping(s);
 if(old===target)return;
 if(old?.startsWith('custom_'))delete hbMap[old];else if(old)hbMap[old]='';
 if(!target)return;
 const key=target==='custom'?'custom_'+crypto.getRandomValues(new Uint32Array(2)).join('_'):target;
 hbMap[key]=s.id
}
function selectHints(){
 const list=hbSensors.filter(sensorMatches).filter(s=>s.hint&&s.state==='live');
 const occupied=new Set(hbSensors.map(mapping));
 for(const s of list){
  if(!mapping(s)&&!occupied.has(s.hint)&&list.filter(r=>r.hint===s.hint).length===1){
   setMap(s,s.hint);occupied.add(s.hint)
  }
 }
 mapRows();hbStatus('Unique matches selected. Check the names, values and units before saving.')
}
const trialRunning=()=>hub.enabled&&hub.trialAt>0&&hub.started>Date.now()/1000;
const trialNotice=()=> 'Quick test · Saved timing resumes at '+new Date(hub.started*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',second:'2-digit'});
function panelMessage(){
 const frame=hub.readings.frame;
 if(frame?.fault)return 'Display error · Check your Pi';
 if(!frame?.sleeping)return '';
 const current=screenState(),end=hub.project?.displayAll?.sleepEnd;
 return current==='Screen sleeping'&&validHM(end)?current+' · Wakes at '+end+' on Pi time':current
}
function panelStatus(){
 const f=hub.readings.frame;
 return panelMessage()||(f?.standbyAt?'Last '+(f.refreshKind==='full'?'full':'partial')+' refresh · Standby at '+new Date(f.standbyAt*1000).toLocaleTimeString():'')
}
const testBlocked=()=>panelAsleep()||sleepDue(state.displayAll,piTime());
function updateSleepConfirmation(){
 const message=$('hbSleepNote');if(!message)return;
 const sleep=state.displayAll,asleep=screenState()==='Screen sleeping',due=sleepDue(sleep,piTime());
 message.hidden=!sleep.sleepEnabled&&!asleep;
 message.textContent=due?'During sleep the screen is white. Rotation resumes at '+sleep.sleepEnd+' on Pi time with a full refresh.':
  asleep?'Apply to wake the display with a full refresh and resume normal rotation.':
  'Overnight sleep · '+sleep.sleepStart+'–'+sleep.sleepEnd+' on Pi time, across all profiles.';
 const test=hb.querySelector('[data-hb="trial"]');
 if(test&&!hb.querySelector('[data-hb="send"]')?.disabled){
  test.disabled=testBlocked();
  $('hbTrialHint').textContent=test.disabled?'Quick test is unavailable during sleep. Wake the display first or wait for the scheduled refresh.':
   'Quick test saves your profiles and shows each dashboard for 10 seconds. After 2 minutes the Pi automatically resumes your saved timing. Apply again to stop early.'
 }
}
function confirmSend(){
 const p=activeProfile(),testing=trialRunning();
 hbPage('Apply to display',p.label+' · '+profileSummary(p),
  '<div class="hbSteps"><img alt="Preview on Pi" class="hbPaper" src="'+$('paper').toDataURL()+'">'+
  '<div class="hbOrder">'+p.order.map((k,i)=>'<div><b>'+String(i+1).padStart(2,'0')+' &nbsp; '+safe(pname(k))+'</b><span>'+(p.order.length===1?'Fixed':lengthOf(p,k)+' min')+'</span></div>').join('')+'</div>'+
  hubHint('Saves all profiles to the Pi. Unavailable readings stay blank. The classic layouts remain available.')+
  '<p class="hbHint" id="hbSleepNote" hidden></p>'+
  (testing?hubHint(trialNotice()+'. Apply now to stop the test and use your saved timing.'):'')+
  hubButton('send',testing?'Apply and stop quick test':'Apply '+safe(p.label)+' to Pi','primary')+
  (p.order.length>1&&hub.setup?hubHint('Apply once to finish setup. You can then run a 2-minute quick test.'):
   p.order.length>1&&!testing?hubButton('trial','Apply with 2-minute quick test','bordered')+
   '<p class="hbHint" id="hbTrialHint"></p>':'')+
  '</div>',null)
 updateSleepConfirmation()
}
async function mutate(route,body){
 hbStatus('Checking and saving on the Pi…');
 const updated=await hubRequest('/'+route,hAuth(body));
 const d=JSON.parse(sessionStorage.getItem(piDraft)||'null');
 if(d&&d.version===hub.version){d.version=updated.version;sessionStorage.setItem(piDraft,JSON.stringify(d))}
 hub=updated;hFrames.clear();hubGroups();
 if(route==='apply'){
  sessionStorage.removeItem(piDraft);
  $('saved').textContent=panelMessage()||(trialRunning()?trialNotice():'Saved on Pi · Waiting for next display refresh');
  hb.close();toast(trialRunning()?'Quick test · 10 seconds per dashboard for 2 minutes':'Saved to Pi · '+activeProfile().label);return
 }
 hubOpen();hbStatus(updated.retired===false?'Disconnected locally. Revoke the previous Paperboard session in Home Assistant.':'Saved. The Pi may take up to 90 seconds to collect new readings.');
 paint();refreshRail();
 for(const ms of [1300,4000,8500])setTimeout(()=>{if(!hub.readings.ts)liveCheck()},ms)
}
function hbDownload(share=false){
 syncSet();
 const project=deviceProject();
 if(!share&&!confirm('Private backup of all profiles, including '+(project.photos||[]).length+' pictures, their names, custom labels and schedules. Keep this file private. Connection credentials are excluded. Continue?'))return;
 if(share&&!confirm('Share this profile’s layouts, built-in artwork and styles? Personal photos, labels, device links, schedules and custom readings will be omitted. Review the template before posting.'))return;
 const payload=share?{version:1,kind:'template',project:shareProject(project)}:{version:1,project};
 const blob=new Blob([JSON.stringify(payload)],{type:'application/json'});
 const url=URL.createObjectURL(blob),a=document.createElement('a');
 a.href=url;a.download=share?'Paperboard-template.json':'Paperboard-profiles.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)
}
async function hbImport(file){
 try{
  if(!file||file.size>11000000)throw Error('Choose a Paperboard profile file up to 11 MB.');
  let src=await file.text();
  if(/\.html?$/i.test(file.name)){
   const match=src.match(/<script id="projectSeed" type="application\/json">([^<]+)<\/script>/);
   if(!match)throw Error('Save an editable project from Paperboard first.');
   src=JSON.stringify({project:JSON.parse(match[1]).state})
  }
  const {project,kind}=JSON.parse(src);
  if(!project?.sets?.length)throw Error('Choose a saved Paperboard profile export.');
  let clean=await hubRequest('/import',hAuth({project}));
  if(kind==='template'){
   syncSet();
   const merged=addSharedProfile(deviceProject(),shareProject(clean.project));
   clean=await hubRequest('/import',hAuth({project:merged}));
   if(!confirm('Add the template as a new profile in this draft? Existing profiles, pictures and global settings will be kept.'))return;
  }else
  if(!confirm('Replace this browser draft with '+clean.project.sets.length+' imported profiles? Your display stays the same until you apply.'))return;
  sessionStorage.setItem(piDraft,JSON.stringify({version:hub.version,project:clean.project,imported:true}));
  window.history.replaceState(null,'','/editor');
  location.reload()
 }catch(e){hbStatus(e.message,true)}
}
async function hbAction(id,b){
 const value=k=>$(k).value.trim(),provider=(key,values={})=>mutate('connect',{provider:key,...values});
 switch(id){
 case 'close':return hb.close();
 case 'home':return hubOpen();
 case 'library':return hLibrary();
 case 'recommend':return hSuggestions();
 case 'add':hb.close();return addSavedBoard(b.dataset.key);
 case 'makeRobot':return makeVacuum();
 case 'examples':hb.close();return browseExamples(false);
 case 'pick':hb.close();mOpen();$('mSearch').value=b.dataset.key;mAvailable();if(!mKeys().includes(b.dataset.key))document.querySelector('#mLibrary button[data-field="'+b.dataset.key+'"]')?.click();return;
 case 'ha':return hubHA();
 case 'github':return hubGit();
 case 'news':return showNews();
 case 'photos':hb.close();return $('upload').click();
 case 'chooseFeed':return pickFeed(Number(b.dataset.feed));
 case 'saveNews':return saveFeeds();
 case 'disconnectNews':return saveFeeds(true);
 case 'roborock':case 'ev':case 'bambu':return hubDevice(id);
 case 'weather':return hubWeather();
 case 'haGeo':{
  const result=await hubRequest('/location',hAuth({}));$('hbLat').value=result.lat;$('hbLon').value=result.lon;return
 }
 case 'geo':{
  const p=await new Promise((ok,fail)=>navigator.geolocation.getCurrentPosition(ok,fail,{timeout:10000}));
  $('hbLat').value=p.coords.latitude.toFixed(2);$('hbLon').value=p.coords.longitude.toFixed(2);return
 }
 case 'forecast':return provider('weather',{lat:$('hbLat').valueAsNumber,lon:$('hbLon').valueAsNumber});
 case 'pair':await provider('homeassistant',{paired:true});return hDiscover();
 case 'loginHA':{
  const {url}=await hubRequest('/ha/start',hAuth({base_url:value('hbUrl')}));location.assign(url);return
 }
 case 'tokenHA':await provider('homeassistant',{url:value('hbUrl'),token:value('hbToken')});return hDiscover();
 case 'gitApp':return gitLogin();
 case 'gitRepos':return gitRepos();
 case 'verifyGit':return provider('github',{repo:value('hbRepo'),token:value('hbPat'),keep:!value('hbPat')&&!!$('keepGit')?.checked});
 case 'lan':return provider('bambu',{ip:value('hbIP'),serial:value('hbSerial'),access_code:value('hbAccess')});
 case 'forgetGit':case 'forgetHA':case 'forgetLAN':{
   const key=({forgetGit:'github',forgetHA:'homeassistant',forgetLAN:'bambu'})[id];
   const paired=key==='homeassistant'&&hub.ha.paired;
   if(confirm('Disconnect '+hubName(key)+' from all dashboards? '+(paired?'This unlinks the existing sign-in without deleting it.':'This removes the saved connection on this Pi.'))){
    await provider(key,{disconnect:true});
    if(key==='github')hbStatus('Removed from this Pi. Revoke the app or token on GitHub to end its access.');
    if(paired)hbStatus('Unlinked. The original Home Assistant sign-in stays available on this Pi.')
   }
   return
 }
 case 'discover':return hDiscover();
 case 'suggest':return selectHints();
 case 'moreSensors':hbLimit+=40;return mapRows();
 case 'saveMap':return mutate('bindings',{bindings:hbMap,labels:hbLabels});
 case 'send':case 'trial':{
  if(id==='trial'&&testBlocked())throw Error('Quick test is unavailable during sleep.');
  const other=hb.querySelector(id==='trial'?'[data-hb="send"]':'[data-hb="trial"]');
  if(other)other.disabled=true;
  try{
   syncSet();
   return await mutate('apply',{project:deviceProject(),trial:id==='trial'})
  }finally{if(other)other.disabled=false}
 }
 case 'classic':if(confirm('Return the panel to the classic layout? Your visual profiles will stay saved.'))return mutate('classic',{});return;
 case 'share':return hbDownload(true);
 case 'download':return hbDownload();
 case 'import':$('hbFile').onchange=e=>hbImport(e.target.files[0]);return $('hbFile').click()
 }
 if(id.startsWith('scan-'))return hDiscover(id.slice(5))
}
async function liveCheck(){
 if(document.hidden||!onPi)return;
 try{
  const currentVersion=hub.version,old=hub.readings.ts,clock=piTime(),data=await hubRequest('/readings');
  if(currentVersion!==hub.version)return;
  hub.readings=data;
  if(hb.open)drawNews();
  if(dd.open){
   if(clock!==piTime()&&ddTab==='paper'&&ddPreviewTime===null)ddScreen();
   else sleepControls()
  }
  if(hb.open){
   updateSleepConfirmation();
   if($('hbPanelStatus'))$('hbPanelStatus').textContent=panelStatus()
  }
  if(hub.enabled&&JSON.parse(sessionStorage.getItem(piDraft)||'null')?.version!==hub.version){
   if(panelMessage())$('saved').textContent=panelMessage();
   else if(trialRunning())$('saved').textContent=trialNotice();
   else if(data.frame?.visual&&data.frame.rendered>=hub.started)$('saved').textContent='On display · '+(D.profiles[data.frame.profile]?pname(data.frame.profile):'Visual profile')+' · '+ago(data.frame.rendered);
   else $('saved').textContent='Saved on Pi · Waiting for next display refresh'
  }
  if(old!==data.ts||data.ts&&Date.now()/1000-data.ts>180){
    hubGroups();paint();refreshRail();if(hb.open&&$('hbBody').querySelector('.hbSummary'))hubOpen()
  }
 }catch{$('saved').textContent='Pi connection lost · Retrying…'}
}
function mountHub(){
 paths.house=paths.home;
 paths.right='M5 12H19M12 5L19 12L12 19';
 paths.vacuum='M22 12A10 10 0 1 1 2 12A10 10 0 1 1 22 12ZM4 8Q12 5 20 8M15 12A3 3 0 1 1 9 12A3 3 0 1 1 15 12ZM10 19H14';
 hb.innerHTML='<div class="hbHead"><div>'+hubButton('home','‹','bordered','id="hbBack" aria-label="Back to connections"')+'<div><small>PAPERBOARD &nbsp; / &nbsp; CONNECTIONS</small><h2 id="hbTitle"></h2></div>'+hubButton('close',ico('close'),'bordered','aria-label="Close connections"')+'</div><p id="hbIntro"></p></div><div id="hbStatus" role="status" hidden></div><div id="hbBody"></div>';
 document.body.append(hb);
 hb.onclose=()=>{hSerial++;$('hbBody').replaceChildren();hbSensors=[]};
 hb.onclick=async e=>{
  const b=e.target.closest('button[data-hb]');if(!b||b.disabled)return;
  b.disabled=true;hbStatus('');
  try{await hbAction(b.dataset.hb,b)}catch(err){hbStatus(err.message||'Please try again.',true)}finally{b.disabled=false;if(hb.open)updateSleepConfirmation()}
 };
 const btn=document.createElement('button');btn.id='hubApply';btn.className=onPi?'primary':'bordered';
 btn.innerHTML=onPi?'Apply to Pi':'Connect Pi';btn.onclick=onPi?confirmSend:hubOpen;
 $('appActions').append(btn);
 if(!onPi)return;
 document.querySelector('#fieldHint span').textContent='Readings come from your Pi. Use Connections to link another sensor. A dash means no current value.';
 $('demoBtn').onclick=hubOpen;$('demoBtn').setAttribute('aria-label','Connections · Integration Hub');
 const draft=JSON.parse(sessionStorage.getItem(piDraft)||'null'),hasDraft=draft&&draft.version===hub.version;
 $('saved').textContent=hasDraft?(draft.imported?'Imported draft':'Draft')+' · Apply to update the display':panelMessage()||(trialRunning()?trialNotice():hub.enabled?'Saved on Pi':'Draft · Apply to show this profile');
 $('projectBox').querySelector('small').textContent='Includes layouts, timing and display settings. Credentials and live readings stay on the Pi.';
 for(const x of $$('[data-dtab=sample]'))x.hidden=true;
 hubGroups();
 setInterval(liveCheck,15000);document.addEventListener('visibilitychange',liveCheck);
 if(location.hash==='#connections'||!hasDraft&&(hub.setup||!hub.project))hubOpen()
}
