'use strict';
const $=id=>document.getElementById(id), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let meta,c,dirty=false,tab='display',profile,clear=new Set(),timer,objectUrl,previewing=false,renderId=0,sensors=[],applying=false;
const tabs={display:'Display',profiles:'Profiles',layout:'Layout',connections:'Connections',device:'Device'};
const titles={display:'Your display',profiles:'Profile rotation',layout:'Layout editor',connections:'Connected services',device:'Device & access'};
const status=(msg,error=false)=>{clearTimeout(timer);$('notice').hidden=false;$('notice').textContent=msg;$('notice').className=error?'error':'';timer=setTimeout(()=>$('notice').hidden=true,error?7500:4600)};
const api=async(path,body,blob=false)=>{
  const res=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'});
  if(!res.ok){
    if(res.status===401&&path!=='login'){location.reload();throw Error('Please sign in again.')}
    const data=await res.json().catch(()=>({})); throw Error(data.error||'The display is still starting. Try again shortly.');
  }
  return blob?res.blob():res.json();
};
function track(value=true){
  dirty=value;$('apply').disabled=$('reset').disabled=!value||applying;
  $('apply').textContent=applying?'Applying…':c.display.setup?'Finish setup':'Apply changes';
  $('foot').textContent=value?'Unsaved changes':'Settings saved on this Pi';
}
function payload(){c.slots=structuredClone(c.profiles[c.active_profile].slots);return {config:c,clear:[...clear],revision:meta.revision,profile}}
function load(data){
  meta=data;c=structuredClone(data.config);clear.clear();
  profile=c.active_profile;BoardStudio.load();
  if(c.display.setup){tab='connections'}
  $('host').textContent=meta.device.name+'.local';
  $('pending').hidden=$('login').hidden=true;$('studio').hidden=$('tabs').hidden=false;
  track(c.display.setup);render();showImage(false);
}
function assign(path,value){
  const parts=path.split('.'),k=parts.pop();let target=parts.reduce((v,key)=>v[key],c);
  target[k]=value;track()
}
function find(path){return path.split('.').reduce((v,k)=>v?.[k],c)}
const field=(path,label,type='text',extra='')=>`<label>${esc(label)}<input type="${type}" data-path="${path}" value="${esc(find(path))}" autocomplete="off" ${extra}></label>`;
const check=(path,label)=>`<label class="check"><input type="checkbox" data-path="${path}" ${find(path)?'checked':''}>${esc(label)}</label>`;
const list=(path,label,placeholder)=>`<label>${label}<textarea data-path="${path}" data-lines placeholder="${esc(placeholder)}" spellcheck="false">${esc((find(path)||[]).join('\n'))}</textarea></label>`;
const choose=(path,options)=>`<div class="choices">${options.map(([value,title,example])=>`<button data-set="${path}" data-val="${value}" class="${find(path)===value?'chosen':''}" aria-pressed="${find(path)===value}">${example}${title}</button>`).join('')}</div>`;
function nowLabel(){
  const f=meta.frame||{},actual=c.profiles[f.profile]?.label||'Display';
  $('screenName').textContent=previewing?c.profiles[profile].label:actual;
  $('dot').className='dot '+(f.rendered>Date.now()/1000-165?'ok':'');
  $('time').textContent=previewing?'Draft · cached readings':f.rendered?'Updated '+new Date(f.rendered*1000).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}):'Waiting for first refresh';
}
async function showImage(draft){
  previewing=draft;const rid=++renderId;
  $('live').setAttribute('aria-pressed',!draft);$('draft').setAttribute('aria-pressed',draft);
  nowLabel();
  $('frameInfo').hidden=false;$('frameInfo').textContent=draft?'Rendering on the Pi…':'Reading display…';
  try{
    const file=await api(draft?'preview':'frame',draft?payload():undefined,true);
    if(rid!==renderId)return;
    if(objectUrl)URL.revokeObjectURL(objectUrl);
    objectUrl=URL.createObjectURL(file);$('frame').src=objectUrl;$('frame').hidden=false;$('frameInfo').hidden=true;
  }catch(e){if(rid===renderId)$('frameInfo').textContent=draft?e.message:'The first image can take up to 90 seconds.'}
}
function cards(){
  return BoardStudio.cards();
}
function display(){
  const fonts={original:'Profile default',barlow:'Barlow',aldrich:'Aldrich',classic:'Classic sans'};
  return `<h2>Appearance</h2><p>Changes apply to every profile.</p><hr><h3>Display mode</h3>${choose('display.mode',[['paper','Light paper','<span class="sample">Aa</span>'],['ink','Dark ink','<span class="sample dark">Aa</span>']])}
    <label>Typeface<select data-path="display.font">${Object.entries(fonts).map(([k,v])=>`<option value="${k}" ${k===c.display.font?'selected':''}>${v}</option>`).join('')}</select></label>
    <label>Orientation<select data-path="display.orientation"><option value="0">Upright</option><option value="180" ${c.display.orientation===180?'selected':''}>Rotate 180°</option></select></label>
    <p class="help">Mount with either long edge on top. The web preview follows the panel.</p><hr>
    <div class="row"><div><h3>${c.display.rotation?'Switch every '+c.display.interval+' min':'Single profile'}</h3>
    <small>${c.display.rotation?c.display.order.length+' profiles in rotation':esc(c.profiles[c.active_profile].label)}</small></div><button data-tab="profiles">Edit timing</button></div>
    <div class="hint">Use Preview to check your changes without refreshing the e-paper. Saved display settings appear on the next minute.</div>`;
}
function rotation(){
  const d=c.display;
  const rest=Object.keys(c.profiles).filter(k=>!d.order.includes(k));
  return `<h2>Playback</h2>${choose('display.rotation',[[false,'Keep one',''],[true,'Rotate','']])}
    ${d.rotation?`${field('display.interval','Minutes per profile','number','min="1" max="1440" step="1"')}
    <p><span id="cycleTime">Order repeats every ${d.interval*d.order.length} minutes.</span> Changing the schedule starts it from the first selection.</p><hr>
    <h3>Play order · ${d.order.length} selected</h3>
    <div class="links pick-order"><button class="mini" data-cycle="new">Ten designs</button><button class="mini" data-cycle="all">All profiles</button><button class="mini" data-cycle="none">Clear</button></div>
    ${d.order.concat(rest).map((key,i)=>`<div class="row item">
    <label class="check grow"><input data-order="${esc(key)}" type="checkbox" ${d.order.includes(key)?'checked':''}>${esc(c.profiles[key].label)}</label>
    ${d.order.includes(key)?`<button aria-label="Move ${esc(c.profiles[key].label)} earlier" data-move="${i}" data-dir="-1" ${i===0?'disabled':''}>↑</button><button aria-label="Move ${esc(c.profiles[key].label)} later" data-move="${i}" data-dir="1" ${i===d.order.length-1?'disabled':''}>↓</button>`:''}
    </div>`).join('')}`:`<p class="hint">Pinned to ${esc(c.profiles[c.active_profile].label)}. To pin another view, select it and choose Keep on screen.</p>`}
    <hr><h2>${esc(c.profiles[profile].label)} layout</h2>
    ${c.profiles[profile].tiles?`<p>Arrange widgets and change their sources, titles and icons.</p><button class="wide" data-tab="layout">Edit layout</button>`:profile==='house'?`<p>Use Connections to choose the Home Assistant sensors and printer names for House.</p><button class="wide" data-tab="connections">Edit House sources</button>`:
    `<p>Each region shows the first available widget. Manage fallback order, individual widget rotation and custom profiles in the advanced editor.</p>
    ${meta.meta.slots.map(s=>`<label>${esc(s.label)}<select data-slot="${s.id}">${meta.meta.slotWidgets.filter(w=>w.supports.includes(s.type)).map(w=>`<option value="${w.id}" ${c.profiles[profile].slots[s.id].widgets[0]===w.id?'selected':''}>${esc(w.label)}</option>`).join('')}</select></label>`).join('')}
    <p class="hint">Enable the matching services under Connections. Unavailable services fall back to the next widget in the slot.</p>`}`;
}
const labels={grid_w:'Power imported',export_w:'Power exported',today_kwh:'Energy imported today',price:'Electricity price',living_c:'Living room',bed_c:'Bedroom',charge:'Battery level',range_km:'Driving range',cable:'Cable connected',charge_kw:'Charging power',ev_state:'Charging state'};
const printerFields={status:'Job status',online:'Online',error:'Error',progress:'Progress',hours:'Time remaining',layer:'Current layer',layers:'Total layers',bed:'Bed temperature'};
function bindings(keys){
  return keys.map(([key,label])=>BoardStudio.entityField(label,field('house.sensors.'+key,label,'text','placeholder="sensor.example" list="sensors" autocapitalize="none" spellcheck="false"'))).join('')
}
function house(){
  const pair=c.house.paired;
  return `<h2>House sensors</h2><p>Connect one Home Assistant instance for both printers, your car and the room sensors. Assign only the readings you want to show.</p>
  ${meta.paired?`<div class="hint">${check('house.paired','Use this Pi’s existing Home Assistant sign-in')}</div>`:''}
  ${pair?'':field('integrations.homeassistant.base_url','Home Assistant URL','url','placeholder="https://home.example"')+secret('homeassistant','token','Long-lived access token')}
  <div class="links"><button data-action="find">${sensors.length?'Refresh sensors':'Find sensors'}</button><span id="found" class="help">${sensors.length?sensors.length+' available':''}</span></div>
  <datalist id="sensors"></datalist>
  <div id="maps"><details><summary>Power and temperatures</summary>${bindings([...Object.entries(labels).slice(0,6),['living_humidity','Living room humidity'],['bed_humidity','Bedroom humidity']])}</details>
  <details><summary>Vehicle</summary>${field('house.labels.ev','Display name','text','maxlength="18"')}${bindings(Object.entries(labels).slice(6))}</details>
  ${['p3c','a1'].map((key,i)=>`<details><summary>Printer ${i+1} · ${esc(c.house.labels[key])}</summary>${field('house.labels.'+key,'Display name','text','maxlength="18"')}${bindings(Object.entries(printerFields).map(([k,v])=>[key+'_'+k,v]))}</details>`).join('')}
  </div><p class="help">Open a group and start typing to filter discovered sensors. Blank readings appear as dashes.</p>${BoardStudio.sources()}`;
}
function secret(key,sub,title){
  return `${field('integrations.'+key+'.'+sub,title,'password',`placeholder="${meta.stored.includes(key)?'Saved · leave blank to keep':'Enter on this device'}"`)}
  ${removeSecret(key)}`;
}
function removeSecret(key){return meta.stored.includes(key)?`<label class="check"><input type="checkbox" data-clear="${key}" ${clear.has(key)?'checked':''}>Remove saved credential</label>`:''}
function service(key,title,content){
  return `<details><summary>${title}<span class="${c.widgets[key]?'on':''}">${c.widgets[key]?'Enabled':'Off'}</span></summary>${check('widgets.'+key,'Enable widget')}${content}</details>`;
}
function connections(){
  const note='<p>Requires initial sign-in from a terminal on the Pi. This switch controls collection after account setup.</p>';
  return `<h2>Weather location</h2><p>Use a town centre or round your current location to one decimal place. The forecast uses Open-Meteo.</p>
    <div class="pair">${field('location.lat','Latitude','number','min="-90" max="90" step="any"')}${field('location.lon','Longitude','number','min="-180" max="180" step="any"')}</div>
    <button data-action="locate" class="wide">Use nearby location</button><hr>
    <h2>Widget services</h2><p>Enable services here and assign widgets in Profiles or Layout.</p>
    ${service('homeassistant','Home Assistant',`<p>The standard widget uses the connection set under House sensors. Use one entity per line.</p><label>Entity ID | label | unit<textarea id="haEntities" placeholder="sensor.example | Room | °C">${esc(c.integrations.homeassistant.entities.map(e=>[e.entity_id,e.label,e.unit].join(' | ')).join('\n'))}</textarea></label>`)}
    ${service('github','GitHub',list('integrations.github.repositories','Repositories, one per line','owner/repository')+secret('github','token','Token for private repositories'))}
    ${service('calendar','Calendar',list('integrations.calendar.urls','Private ICS URLs, one per line',meta.stored.includes('calendar')?'Saved · leave blank to keep':'https://…')+removeSecret('calendar')+field('integrations.calendar.max_events','Events','number','min="1" max="10"'))}
    ${service('bambu','Bambu Lab · direct',field('integrations.bambu.ip','Printer address')+field('integrations.bambu.serial','Serial number')+secret('bambu','access_code','LAN access code')+'<p>Requires paho-mqtt. The two-printer House view uses Home Assistant independently.</p>')}
    ${service('spotify','Spotify via Last.fm',field('integrations.lastfm.username','Last.fm username')+secret('lastfm','api_key','API key'))}
    ${service('roborock','Roborock',field('integrations.roborock.email','Account email','email')+note)}
    ${service('openai','OpenAI / Codex',field('integrations.openai.label','Display label')+note)}
    ${service('claude','Claude Code',note)}${service('antigravity','Antigravity',note)}${service('strava','Strava',note)}
    <p class="hint">Some providers need an extra package or a first sign-in on the Pi. <a target="_blank" rel="noopener" href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/blob/main/docs/WIDGETS.md">Setup guide ↗</a></p>`;
}

function device(){
  const d=meta.device;
  return `<h2>Sign-in</h2>
  <p>${meta.password?'Password protection is on.':'First-time sign-in uses an eight-digit code on the panel. Set a password to turn off code requests.'}
  Changing the password signs out other browsers.</p>
  <form id="passwordForm">
  ${meta.password&&!meta.local?'<label>Current password<input type="password" autocomplete="current-password" required id="old"></label>':''}
  <label>New password<input type="password" minlength="12" maxlength="128" autocomplete="new-password" id="newPassword" required></label>
  <small>At least 12 characters</small>
  <label>Confirm password<input type="password" autocomplete="new-password" id="confirm" required></label>
  <button class="wide" type="submit">${meta.password?'Update password':'Set password'}</button></form>
  ${meta.local?'<p class="hint">This computer is connected through SSH. Close the tunnel when finished.</p>':'<button data-action="logout" class="quiet wide">Sign out of this browser</button>'}
  <hr><h2>Local HTTPS</h2>
  <p>On the same network, open <strong>https://${esc(d.name)}.local</strong>. If the name doesn’t resolve, use the device address.</p>
  <p>${esc(d.ips.join('  ·  '))}</p>
  <p class="hint">The Pi created its own certificate. Compare the SHA-256 fingerprint below with the one in the installer or your SSH session before trusting it.</p>
  <div class="code">${esc(d.fingerprint.match(/.{1,2}/g)?.join(' ')||'Local test mode')}</div>`;
}
function render(){
  if(!c)return;
  $('tabs').innerHTML=Object.entries(tabs).map(([k,v])=>`<button data-tab="${k}" aria-current="${k===tab}">${v}</button>`).join('');
  $('title').textContent=c.display.setup&&tab==='connections'?'Set up your display':titles[tab];
  $('eyebrow').textContent='Waveshare 10.85″  /  '+tabs[tab];
  $('boardStudio').hidden=tab!=='layout';
  document.querySelector('#studio .layout').hidden=tab==='layout';
  if(tab==='layout'){
    $('editor').replaceChildren();$('under').replaceChildren();
    BoardStudio.render();return
  }
  BoardStudio.leave();
  $('editor').innerHTML=({display,profiles:rotation,connections,device})[tab]();
  $('under').innerHTML=tab==='connections'?house():tab==='device'?`<h2>Display service</h2><p>${meta.frame.rendered?'The panel acknowledged its last image at '+new Date(meta.frame.rendered*1000).toLocaleTimeString()+'.':'Waiting for the first image.'}</p>
    <div class="hint">If the display stops refreshing, restart just the display service. Allow up to 90 seconds.</div>
    <div class="links"><button data-action="restart">Restart display</button><a href="/advanced" target="_blank" rel="noopener">Advanced editor ↗</a></div>`:cards();
  if(tab==='connections')renderSensors();
  nowLabel();
}
function renderSensors(){
  if(!$('sensors'))return;
  const option=([k,n])=>`<option value="${esc(k)}">${esc(n)}</option>`;
  $('sensors').innerHTML=sensors.filter(([k])=>!k.startsWith('calendar.')).map(option).join('');
  $('calendars').innerHTML=sensors.filter(([k])=>k.startsWith('calendar.')).map(option).join('');
}
function updateInput(el){
  const ds=el.dataset;
  if(ds.source){
    const values=Array.from(el.closest('details').querySelectorAll('[data-source]'),n=>n.value.trim());
    c.sources[ds.source]=ds.source==='codex'?values:values.filter(Boolean);
    el.closest('details').querySelector('summary span').textContent=values.filter(Boolean).length+' assigned';track();
  }else if(ds.path){
    const v=el.type==='checkbox'?el.checked:el.type==='number'||ds.path==='display.orientation'?(el.value===''?null:Number(el.value)):el.value;
    assign(ds.path,ds.lines!==undefined?v.split('\n').map(x=>x.trim()).filter(Boolean):v);
  }else if(ds.clear){
    if(el.checked)clear.add(ds.clear);else clear.delete(ds.clear);track()
  }else if(ds.slot){
    let s=c.profiles[profile].slots[ds.slot];
    s.widgets=[el.value,...s.widgets.filter(k=>k!==el.value)];track()
  }else if(ds.order){
    let d=c.display;
    d.order=d.order.filter(x=>x!==ds.order);if(el.checked)d.order.push(ds.order);
    if(d.order.length)c.active_profile=d.order[0];track();render();
  }else if(el.id==='haEntities'){
    c.integrations.homeassistant.entities=el.value.split('\n').filter(l=>l.trim()).map(l=>{
      const [entity_id,label,unit]=l.split('|').map(s=>s.trim());return {entity_id,label,unit}});track()
  }
}
document.addEventListener('input',e=>{
  const el=e.target;if(!c||!el.matches('input,textarea,select'))return;
  updateInput(el);
  if(el.dataset.path==='display.interval'){
    $('cycleTime').textContent=el.value&&el.validity.valid?'Order repeats every '+c.display.interval*c.display.order.length+' minutes.':'Choose 1 to 1440 whole minutes.';
  }
  if(el.dataset.path==='house.paired'){sensors=[];render()}
  if(el.dataset.path==='integrations.homeassistant.base_url'||el.dataset.path==='integrations.homeassistant.token'){sensors=[];renderSensors();if($('found'))$('found').textContent=''}
  if(el.closest('details')&&el.dataset.path?.startsWith('widgets.')){
    const tag=el.closest('details').querySelector('summary span');
    if(tag){tag.classList.toggle('on',el.checked);tag.textContent=el.checked?'Enabled':'Off'}
  }
});
document.addEventListener('change',e=>{
  if(['display.font','display.orientation'].includes(e.target.dataset.path))showImage(true);
});
async function act(action,button){
  if(action==='pin'){c.active_profile=profile;c.display.rotation=false;track();render();showImage(true)}
  if(action==='preview')showImage(true);
  if(action==='logout'){await api('logout',{});dirty=false;location.reload()}
  if(action==='locate'){
    if(!navigator.geolocation)throw Error('Location unavailable. Enter coordinates manually.');
    navigator.geolocation.getCurrentPosition(({coords})=>{
      c.location={lat:Math.round(coords.latitude*10)/10,lon:Math.round(coords.longitude*10)/10};
      render();track();status('Rounded to one decimal place. Apply to save.');
    },()=>status('Location unavailable. Enter town coordinates instead.',true),{timeout:10000})
  }
  if(action==='find'){
    button.disabled=true;$('found').textContent='Checking…';
    try{
      sensors=(await api('sensors',payload())).sensors;renderSensors();
      if($('found'))$('found').textContent=sensors.length+' available';
      status('Home Assistant connected. Start typing in a sensor field.');
    }catch(e){if($('found'))$('found').textContent='';throw e}finally{button.disabled=false}
  }
  if(action==='restart'&&confirm('Restart the display service? The panel will clear during startup.')){
    await api('restart',{});status('Display restart requested.')
  }
}
document.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b||!c||b.disabled)return;
  const d=b.dataset;
  try{
    if(d.tab){
      const editing=tab==='layout';
      tab=d.tab;
      if(tab==='display'&&!c.display.rotation)profile=c.active_profile;
      render();window.scrollTo(0,0);
      if(tab==='display')showImage(dirty&&profile===c.active_profile);
      else if(editing&&tab!=='layout')showImage(tab==='profiles')
    }
    if(d.cycle){
      const order=Object.keys(c.profiles).filter(k=>d.cycle==='all'||(d.cycle==='new'&&Object.hasOwn(meta.templates,k)));
      c.display.order=order;if(order.length)c.active_profile=order[0];track();render()
    }
    if(d.edit){profile=d.edit;tab='layout';render();window.scrollTo(0,0)}
    if(d.pick)BoardStudio.pick(b);
    if(d.action)await act(d.action,b);
    if(d.profile){
      profile=d.profile;
      if(tab==='display'&&!c.display.rotation){c.active_profile=profile;track()}
      render();showImage(true);
      if($('screen').getBoundingClientRect().top<0)document.querySelector('.preview .strip').scrollIntoView({block:'start'})
    }
    if(d.set){
      const val=d.set==='display.rotation'?d.val==='true':d.val;
      assign(d.set,val);
      if(d.set==='display.rotation'&&val){
        const r=c.display;r.order=[c.active_profile,...r.order.filter(x=>x!==c.active_profile)];
        if(r.order.length<2)r.order.push(Object.keys(c.profiles).find(k=>k!==c.active_profile))
      }
      render();if(d.set==='display.mode')showImage(true)
    }
    if(d.move!==undefined){
      const a=c.display.order,i=+d.move,j=i+ +d.dir;
      [a[i],a[j]]=[a[j],a[i]];c.active_profile=a[0];track();render()
    }
  }catch(err){status(err.message,true)}
});
$('live').onclick=()=>showImage(false);$('draft').onclick=()=>showImage(true);
$('reset').onclick=()=>{if(c.display.setup){location.reload();return}load(meta)};
$('apply').onclick=async()=>{
  if(c.display.rotation&&c.display.order.length<2){status('Select at least two profiles.',true);return}
  if(c.display.setup&&c.location.lat===0&&c.location.lon===0&&!confirm('Keep the starter location 0°, 0°? You can change this in Connections.'))return;
  if(c.display.rotation)c.active_profile=c.display.order[0];
  const setup=c.display.setup;c.display.setup=false;applying=true;track();
  try{
    const updated=await api('apply',payload());applying=false;if(setup)tab='display';load(updated);
    status(updated.restarting?'Saved. Display is restarting with the new services.':'Saved. Watch the next minute refresh.');
  }catch(err){c.display.setup=setup;applying=false;track();status(err.message,true)}
};
$('pair').onclick=async()=>{
  try{await api('code',{});$('loginInfo').textContent='Check the e-paper screen after its next minute refresh. The code lasts five minutes.';$('pass').focus()}
  catch(e){$('loginInfo').textContent=e.message}
};
$('signIn').onsubmit=async e=>{
  e.preventDefault();const b=e.target.querySelector('button');b.disabled=true;
  try{await api('login',{password:$('pass').value});$('pass').value='';await boot()}
  catch(err){$('loginInfo').textContent=err.message}finally{b.disabled=false}
};
document.addEventListener('submit',async e=>{
  if(e.target.id!=='passwordForm')return;
  e.preventDefault();const p=$('newPassword').value;
  if(p!==$('confirm').value){status('Passwords do not match.',true);return}
  const b=e.target.querySelector('button');b.disabled=true;
  try{await api('password',{password:p,old:$('old')?.value});meta.password=true;render();status('Password saved. Other browsers were signed out.')}
  catch(err){status(err.message,true)}finally{b.disabled=false}
});
async function boot(){
  const session=await api('session');
  if(session.signedIn){
    if(location.pathname==='/'&&!location.search){location.replace('/editor');return}
    load(await api('config'));return
  }
  $('pending').hidden=true;$('login').hidden=false;$('pair').hidden=session.password;
  $('loginGuide').textContent=session.password?'Use the password for this display. Sign-in lasts up to 30 days.':'Request a one-time code on your display. Setup lasts 15 minutes. Set a password under Device to stay signed in.';
  $('entry').textContent=session.password?'Password':'Eight-digit code';
  if(!session.password){$('pass').inputMode='numeric';$('pass').autocomplete='one-time-code'}
}
setInterval(async()=>{
  if(!meta||document.hidden)return;
  try{let f=await api('status'),hasNew=f.rendered!==meta.frame?.rendered;meta.frame=f;nowLabel();if(hasNew&&!previewing)showImage(false)}
  catch{$('dot').className='dot';$('time').textContent='Reconnecting…'}
},15000);
window.addEventListener('beforeunload',e=>{if(dirty&&!c.display.setup){e.preventDefault();e.returnValue=''}});
boot().catch(e=>$('pending').textContent=e.message);
