'use strict';

// Keep every edit in the Studio draft. The display only sees an applied draft.
const BoardStudio=(()=>{
  const COLS=24, ROWS=8, MIN_W=3, MIN_H=2;
  const paths={
    undo:'M9 5 3 11l6 6 M4 11h10a6 6 0 0 1 6 6v2',
    redo:'M15 5l6 6-6 6 M20 11H10a6 6 0 0 0-6 6v2',
    copy:'M9 9h12v12H9z M5 15H3V3h12v2',
    add:'M12 5v14 M5 12h14',edit:'M4 16 16 4l4 4L8 20H4z M14 6l4 4',
    close:'M5 5l14 14 M5 19 19 5',resize:'M7 21 21 7 M15 21l6-6',
    reset:'M5 4v6h6 M5 10a8 8 0 1 1 1 7',none:'M4 20 20 4',
    remove:'M3 6h18 M9 6V3h6v3 M6 6l1 15h10l1-15 M10 10v7 M14 10v7',
    pin:'M6 3h12 M8 3v6l-4 5h16l-4-5V3 M12 14v7',
    play:'M6 3v18l14-9z',grid:'M3 4h18v16H3z M10 4v16 M10 12h11',
    check:'M4 13l5 5L20 6',search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0z M15 15l6 6'
  };
  const sourceDefs={
    prices:['Electricity prices','Price entity with hourly data',1],
    air:['Indoor air','CO₂, humidity or air quality',6],
    lab:['Home lab','CPU, memory or other readings',6],
    services:['Services','Availability or latency',6],
    events:['Events','Home Assistant calendar',4],
    codex:['Codex limits','Usage',2]
  };
  let selected=0, lastProfile, history, future, pending, filter='', group='', previewURL, rendering=0;
  const board=()=>c.profiles[profile], tiles=()=>board().tiles;
  const keys=()=>Object.keys(c.profiles).filter(k=>Array.isArray(c.profiles[k].tiles));
  const preset=k=>Object.hasOwn(meta.templates,k);
  const def=t=>meta.widgets[t.kind]||{label:t.kind};
  const name=t=>t.title||def(t).label;
  const iconId=t=>!t.icon||t.icon==='auto'?def(t).icon:t.icon;
  const attrs=t=>({x:t.x,y:t.y,w:t.w,h:t.h});
  const svg=(d,size=19)=>d?`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${esc(d)}"/></svg>`:'';
  const glyph=(key,size)=>svg(paths[key],size);
  const art=(key,size)=>key==='none'?'':svg(meta.icons[key]||paths.grid,size);
  const options=(list,selection)=>list.map(([value,label])=>`<option value="${esc(value)}" ${selection===value?'selected':''}>${esc(label)}</option>`).join('');
  const tool=(act,icon,tip,caption='',disabled=false)=>`<button type="button" class="tool" data-board="${act}" aria-label="${esc(tip)}" title="${esc(tip)}" ${disabled?'disabled':''}>${glyph(icon,17)}${caption}</button>`;
  const measure=t=>`left:${100*t.x/COLS}%;top:${100*t.y/ROWS}%;width:${100*t.w/COLS}%;height:${100*t.h/ROWS}%`;

  function load(){
    history=new Map();future=new Map();selected=0;pending=null;filter='';group='';
    if(tab==='layout'&&c.profiles[lastProfile]?.tiles)profile=lastProfile;
  }
  function leave(){
    rendering++;pending=null;
    if(drag)finish({pointerId:drag.id,type:'pointercancel'});
    if(previewURL){URL.revokeObjectURL(previewURL);previewURL=null}
    $('boardStudio').replaceChildren();
  }
  function sources(){
    return `<hr><h2>Layout sources</h2><p>Map optional Home Assistant readings for the new layouts. Use the search buttons to browse available entities.</p>
    <datalist id="calendars"></datalist>
    ${Object.entries(sourceDefs).map(([k,[label,example,count]])=>{
      const ids=c.sources[k]||[];
      return `<details id="source-${k}"><summary>${label}<span>${ids.filter(Boolean).length} assigned</span></summary>
        <p>${example}. ${k==='events'?'Use calendar entities in preferred order.':'Leave unused fields blank.'}</p>
        ${Array.from({length:count},(_,i)=>{
          const title=k==='codex'?['Five-hour limit','Weekly limit'][i]:label+(count>1?' '+(i+1):'');
          return entityField(title,`<label>${title}<input type="text" data-source="${k}" value="${esc(ids[i]||'')}" list="${k==='events'?'calendars':'sensors'}" autocapitalize="none" spellcheck="false" placeholder="${k==='events'?'calendar':'sensor'}.example"></label>`)
        }).join('')}</details>`
    }).join('')}`;
  }
  function entityField(title,input){
    return `<div class="entity-field">${input}<button class="picker" data-pick="${esc(title)}" aria-label="Choose ${esc(title)}" title="Find a sensor">${glyph('search')}</button></div>`
  }
  async function pick(button){
    const input=button.closest('.entity-field').querySelector('input');
    const dialog=$('entityChooser'),query=$('entityQuery'),results=$('entityResults'),label=$('chooserStatus');
    const calendar=input.dataset.source==='events';
    $('entityHeading').textContent=button.dataset.pick;
    $('closeChooser').onclick=()=>dialog.close();
    results.replaceChildren();query.value='';label.textContent='Checking Home Assistant…';
    const search=()=>{
      const term=query.value.toLowerCase().trim();
      const found=sensors.filter(([id,title])=>id.startsWith('calendar.')===calendar&&[id,title].join(' ').toLowerCase().includes(term));
      label.textContent=found.length+' matches'+(found.length>80?' · showing the first 80':'');
      results.innerHTML=found.slice(0,80).map(([id,title])=>`<button data-value="${esc(id)}" aria-pressed="${input.value===id}">${esc(title)}<small>${esc(id)}</small></button>`).join('');
      results.scrollTop=0
    };
    results.onclick=e=>{
      const item=e.target.closest('[data-value]');
      if(item){input.value=item.dataset.value;input.dispatchEvent(new Event('input',{bubbles:true}));dialog.close()}
    };
    query.oninput=search;
    dialog.showModal();
    try{
      if(!sensors.length)sensors=(await api('sensors',payload())).sensors;
      renderSensors();if($('found'))$('found').textContent=sensors.length+' available';
      if(dialog.open&&query.oninput===search)search();
    }catch(e){label.textContent=e.message}
  }
  function cards(){
    const modular=keys(), fixed=Object.keys(c.profiles).filter(k=>!modular.includes(k));
    const custom=modular.filter(k=>!preset(k));
    const card=k=>{
      const p=c.profiles[k];
      const description=p.description||'Custom layout';
      const hint=p.tiles?description:({home:'Mixed widgets',house:'Energy, rooms, EV & printers',work:'Repositories & network',focus:'Time & essentials'})[k]||description;
      return `<div class="profile-card ${k===profile?'is-current':''}">
        <button class="profile-select" data-profile="${esc(k)}" aria-pressed="${profile===k}">
        ${p.tiles?`<span class="mini-layout" aria-hidden="true">${p.tiles.map(t=>`<i style="${measure(t)}"></i>`).join('')}</span>`:''}
        <span><strong>${esc(p.label)}</strong><small>${esc(hint)}</small></span></button>
        ${p.tiles?`<button class="profile-edit" title="Edit layout" aria-label="Edit ${esc(p.label)} layout" data-edit="${esc(k)}">${glyph('edit')}</button>`:''}</div>`
    };
    const section=(list,title='')=>list.length?`${title?`<h3 class="profile-group">${title}</h3>`:''}<div class="profile-group-cards">${list.map(card).join('')}</div>`:'';
    return `<div class="row profile-actions"><h2>${tab==='profiles'?'Edit a profile':'Choose a profile'}</h2>
      <div>${board().tiles?'<button class="mini" data-tab="layout">Edit layout</button>':''}
      <button data-action="preview" class="mini">Preview</button>
      ${tab==='profiles'||c.display.rotation?'<button class="mini" data-action="pin">Keep on screen</button>':''}</div></div>
      <p>${tab==='profiles'?'Choose a profile to preview it. Use the pencil to arrange widgets.':c.display.rotation?'Rotation is active. Preview a profile or pin it with Keep on screen.':'Choose a profile, then apply to keep it on screen.'}</p>
      ${section(custom,'Your layouts')}${section(modular.filter(preset),'Editable designs')}${section(fixed,'Original profiles')}`;
  }

  function render(){
    if(!board()?.tiles)profile=keys().includes(lastProfile)?lastProfile:keys()[0];
    if(!profile){$('boardStudio').innerHTML='<p>No editable layouts available.</p>';return}
    if(lastProfile!==profile){selected=0;pending=null}
    lastProfile=profile;
    const list=keys(), custom=!preset(profile), atLimit=Object.keys(c.profiles).length>=24;
    $('boardStudio').innerHTML=`
    <div class="board-bar">
      <select id="boardProfile" aria-label="Editable profile">${options(list.map(k=>[k,c.profiles[k].label]),profile)}</select>
      <div class="tool-row">
      ${tool('new','add','Create a layout','New',atLimit)}
      ${tool('copy','copy','Duplicate this layout','Duplicate',atLimit)}
      ${custom?tool('rename','edit','Rename layout')+tool('delete','remove','Delete layout'):''}
      </div>
      <div class="tool-row placement" id="boardPlayback"></div>
    </div>
    <div class="board-body">
      <div class="board-main">
        <div class="board-toolbar">
          <div class="seg"><button data-board="arrange" aria-pressed="true">Arrange</button><button data-board="preview" aria-pressed="false">Preview</button></div>
          <div class="tool-row">
            ${tool('undo','undo','Undo layout change')}
            ${tool('redo','redo','Redo layout change')}
            ${tool('restore','reset',custom?'Restore saved layout':'Restore original layout','Reset',custom&&!meta.config.profiles[profile])}
          </div>
        </div>
        <div class="board-frame">
          <div id="paperGrid" aria-label="24 column by 8 row layout"></div>
          <div id="paperProof" hidden></div>
        </div>
        <div class="board-caption"><span id="boardHint" role="status"></span><span>24 × 8</span></div>
      </div>
      <div class="box" id="inspector"></div>
      <div class="box" id="widgetLibrary">
        <div class="lib-caption"><h2>Widgets</h2><small>${Object.keys(meta.widgets).length} available</small></div>
        <div class="widget-search">
          <label class="filter-field">${glyph('search',17)}<input id="widgetQuery" type="search" aria-label="Search widgets" value="${esc(filter)}" placeholder="Find a widget"></label>
          <select id="widgetGroup" aria-label="Widget category">${options([['','All categories'],...[...new Set(Object.values(meta.widgets).map(d=>d.group))].map(g=>[g,g])],group)}</select>
        </div>
        <p>Drag an icon to open space or onto a tile to replace it. Tap a widget to add it.</p>
        <div id="widgetList"></div>
      </div>
    </div>`;
    if(atLimit)$('boardProfile').title='Remove a custom profile to add another.';
    sync();library();
  }
  function playback(){
    const rotating=c.display.rotation, included=rotating&&c.display.order.includes(profile);
    $('boardPlayback').innerHTML=`
      <button class="tool" data-board="pin" aria-pressed="${!rotating&&profile===c.active_profile}">${glyph('pin',17)}${!rotating&&profile===c.active_profile?'Pinned':'Keep on screen'}</button>
      ${rotating?`<button class="tool" data-board="cycle" aria-pressed="${included}">${glyph(included?'check':'add',17)}${included?'In rotation':'Add to rotation'}</button>`:'<button class="tool" data-tab="profiles">Set rotation</button>'}`;
  }
  function library(){
    const list=Object.entries(meta.widgets).filter(([k,d])=>(!group||d.group===group)&&[d.label,d.group,k].join(' ').toLowerCase().includes(filter.trim().toLowerCase()));
    $('widgetList').innerHTML=list.map(([k,d])=>`<button class="widget" data-kind="${esc(k)}" title="Add ${esc(d.label)}" aria-pressed="${pending===k}">
      ${art(d.icon,23)}<span>${esc(d.label)}</span></button>`).join('')||'<p>No matching widgets.</p>';
  }
  function redraw(){
    $('paperGrid').innerHTML=tiles().map((t,i)=>`<button class="tile" type="button" data-idx="${i}" aria-label="${esc(name(t))}, ${t.w} by ${t.h}" aria-pressed="${i===selected}" title="${esc(name(t))}" style="${measure(t)}">
      <span class="tile-face ${t.w<=5?'slim':''}">${art(iconId(t),27)}<span class="tile-name">${esc(name(t))}</span>
      <span class="resize" title="Drag to resize">${glyph('resize',18)}</span></span>
      </button>`).join('');
  }
  function sync(){
    selected=Math.min(Math.max(0,selected),tiles().length-1);
    playback();arrange();redraw();inspect();
    const stack=k=>k.get(profile)?.length;
    document.querySelector('[data-board="undo"]').disabled=!stack(history);
    document.querySelector('[data-board="redo"]').disabled=!stack(future);
  }
  function hint(msg){
    $('boardHint').textContent=msg|| (pending?'Select a tile to replace with '+meta.widgets[pending].label+'. Tap again to cancel.':'Drag to move or swap. Pull the corner to resize.');
  }
  function arrange(){
    rendering++;
    if(previewURL){URL.revokeObjectURL(previewURL);previewURL=null}
    $('paperGrid').hidden=false;$('paperProof').hidden=true;$('paperProof').replaceChildren();
    document.querySelector('[data-board="arrange"]').setAttribute('aria-pressed','true');
    document.querySelector('[data-board="preview"]').setAttribute('aria-pressed','false');
    hint();
  }
  async function proof(){
    if(!$('paperProof').hidden)return;
    const rid=++rendering;
    document.querySelector('[data-board="arrange"]').setAttribute('aria-pressed','false');
    document.querySelector('[data-board="preview"]').setAttribute('aria-pressed','true');
    $('paperGrid').hidden=true;$('paperProof').hidden=false;
    $('paperProof').textContent='Rendering on the Pi…';hint('Draft preview only. The physical display is unchanged.');
    try{
      const blob=await api('preview',payload(),true);
      if(rid!==rendering)return;
      const image=new Image();image.alt='Preview of '+board().label;previewURL=URL.createObjectURL(blob);image.src=previewURL;
      $('paperProof').replaceChildren(image);
    }catch(e){if(rid===rendering)$('paperProof').textContent=e.message}
  }

  function inspect(){
    const t=tiles()[selected];
    const dataGroup=Object.hasOwn(sourceDefs,t.kind)?t.kind:['agenda','next-event'].includes(t.kind)?'events':'';
    const auto=def(t).icon;
    const icons=['auto','none',...Object.keys(meta.icons)];
    const current=t.icon||'auto';
    const controls=[['x','Column',1,1+COLS-t.w],['y','Row',1,1+ROWS-t.h],['w','Width',MIN_W,COLS-t.x],['h','Height',MIN_H,ROWS-t.y]];
    $('inspector').innerHTML=`<div class="inspector-heading"><h2>Selected tile</h2>
      ${tool('remove','remove','Remove tile','',tiles().length===1)}</div>
      <label>Widget<select id="tileKind">${options(Object.entries(meta.widgets).map(([k,d])=>[k,d.label]),t.kind)}</select></label>
      ${t.kind==='sensor'?`<div class="sensor-link">
        <label>Home Assistant sensor<input id="sensorId" value="${esc(t.sensor)}" placeholder="sensor.example" spellcheck="false" autocapitalize="none"></label>
        <button class="mini" data-board="discover">Find sensors</button>
        <div id="sensorSearch" hidden><input type="search" id="searchEntities" placeholder="Search by name or ID" aria-label="Filter available sensors"><div id="entityMatches"></div></div>
        <small>New assignments use fresh readings after Apply.</small>
      </div>`:dataGroup||t.kind==='github'?`<button class="source-link" data-board="source" data-group="${dataGroup}">Edit ${esc(dataGroup?sourceDefs[dataGroup][0].toLowerCase():'GitHub')} sources →</button>`:''}
      <label>Title<input id="tileTitle" maxlength="40" autocomplete="off" placeholder="${esc(def(t).label)}" value="${esc(t.title)}"></label>
      <div class="size-controls">${controls.map(([axis,label,min,max])=>`<label>${label}<input type="number" step="1" inputmode="numeric" data-rect="${axis}" value="${t[axis]+Number(axis==='x'||axis==='y')}" min="${min}" max="${max}"></label>`).join('')}</div>
      <label>Swap with<select id="swapTile" ${tiles().length===1?'disabled':''}><option value="">Choose another tile</option>${options(tiles().flatMap((v,i)=>i===selected?[]:[[i,name(v)+' · '+(v.x+1)+', '+(v.y+1)]]))}</select></label>
      <div class="icon-heading"><h3>Icon</h3><span id="chosenIcon">${esc(current==='auto'?'Auto · '+auto:current)}</span></div>
      <div class="icon-grid">${icons.map(i=>`<button data-symbol="${esc(i)}" title="${esc(i)}" aria-label="Icon ${esc(i)}" aria-pressed="${current===i}">${i==='auto'?'Auto':i==='none'?'None':art(i,23)}</button>`).join('')}</div>
      <p class="help">Arrow keys move a selected tile. Hold Shift to resize.</p>`;
  }
  async function discover(button){
    button.disabled=true;button.textContent='Checking…';
    try{
      if(!sensors.length)sensors=(await api('sensors',payload())).sensors;
      if(!button.isConnected)return;
      $('sensorSearch').hidden=false;$('searchEntities').focus();matches();
    }catch(e){status(e.message,true)}
    finally{button.disabled=false;button.textContent='Find sensors'}
  }
  function matches(){
    const term=$('searchEntities').value.trim().toLowerCase();
    const result=sensors.filter(([id,title])=>/^(binary_)?sensor\./.test(id)&&[id,title].join(' ').toLowerCase().includes(term));
    $('entityMatches').innerHTML=`<small>${result.length} matches${result.length>40?' · showing first 40':''}</small>
      ${result.slice(0,40).map(([id,title])=>`<button data-entity="${esc(id)}">${esc(title)}<small>${esc(id)}</small></button>`).join('')}`;
  }

  // Every layout change passes through this geometry check, including keyboard moves.
  function valid(list){
    return list.length>=1&&list.length<=32&&list.every(({x,y,w,h},i)=>
      [x,y,w,h].every(Number.isInteger)&&x>=0&&y>=0&&w>=MIN_W&&h>=MIN_H&&x+w<=COLS&&y+h<=ROWS&&
      !list.slice(0,i).some(a=>a.x<x+w&&x<a.x+a.w&&a.y<y+h&&y<a.y+a.h));
  }
  function push(map){
    if(!map.has(profile))map.set(profile,[]);
    const stack=map.get(profile);
    stack.push({tiles:structuredClone(tiles()),selected});
    if(stack.length>60)stack.shift();
  }
  function travel(from,to){
    const step=from.get(profile)?.pop();if(!step)return;
    push(to);board().tiles=step.tiles;selected=step.selected;track();sync();
  }
  function commit(list,index=selected){
    if(!valid(list)){status('Leave room for every tile. Minimum size is 3 × 2.',true);return false}
    if(JSON.stringify(list)!==JSON.stringify(tiles())){
      push(history);future.delete(profile);board().tiles=list;track();
    }
    selected=index;sync();return true
  }
  function update(i,patch){
    return tiles().map((t,j)=>i===j?{...t,...patch}:t)
  }
  function replacement(kind,i){
    return tiles().map((t,j)=>i===j?{kind,...attrs(t)}:t)
  }
  function swap(i,j){
    return tiles().map((t,k)=>k===i?{...t,...attrs(tiles()[j])}:k===j?{...t,...attrs(tiles()[i])}:t)
  }
  function freeSpot(kind,point){
    // Largest available rectangle up to the widget's preferred size.
    const d=meta.widgets[kind];let best=null;
    for(let y=0;y<=ROWS-MIN_H;y++)for(let x=0;x<=COLS-MIN_W;x++){
      if(point&&(x>point.x||y>point.y))continue;
      let w=Math.min(COLS-x,d.w);
      for(let h=1;h<=Math.min(ROWS-y,d.h);h++){
        for(const a of tiles())if(a.x+a.w>x&&a.y<y+h&&y+h-1<a.y+a.h)w=Math.min(w,a.x-x);
        if(w<MIN_W)break;
        if(h<MIN_H||(point&&(point.x>=x+w||point.y>=y+h)))continue;
        if(!best||w*h>best.w*best.h)best={kind,x,y,w,h}
      }
    }
    return best
  }
  function cancelChoice(){
    if(pending){pending=null;library();hint()}
  }
  function add(kind){
    arrange();
    if(pending===kind){cancelChoice();return}
    cancelChoice();const spot=freeSpot(kind);
    if(spot)commit([...tiles(),spot],tiles().length);
    else{pending=kind;hint();library()}
    if($('paperGrid').getBoundingClientRect().top<0)document.querySelector('.board-main').scrollIntoView({block:'start'})
  }
  function select(index){
    if(pending){
      const kind=pending;cancelChoice();commit(replacement(kind,index),index);
    }else{
      selected=index;redraw();inspect();hint()
    }
    focusTile()
  }
  function focusTile(){
    document.querySelector(`[data-idx="${selected}"]`)?.focus({preventScroll:true})
  }
  function simpleEdit(key,value){
    const t=tiles()[selected];
    if(!t||value===(t[key]??''))return;
    // Keep form controls mounted until the actual next button click.
    push(history);future.delete(profile);
    if(value!=='')t[key]=value;else delete t[key];
    track();arrange();redraw();
    document.querySelector('[data-board="undo"]').disabled=false;
    document.querySelector('[data-board="redo"]').disabled=true;
  }

  function editProfile(action){
    const label=prompt('Layout name',action==='rename'?board().label:action==='copy'?board().label+' copy':'My layout')?.trim();
    if(!label)return;
    if(label.length>40){status('Use a name of up to 40 characters.',true);return}
    if(Object.values(c.profiles).some(p=>p.label.toLowerCase()===label.toLowerCase()&&(action!=='rename'||p!==board()))){status('Choose a different layout name.',true);return}
    if(action==='rename')board().label=label;
    else{
      let number=1;
      while(c.profiles['layout-'+number])number++;
      const key='layout-'+number;
      c.profiles[key]={label,description:'Custom layout',slots:structuredClone(board().slots),
        tiles:action==='copy'?structuredClone(tiles()):[{kind:'clock',x:0,y:0,w:6,h:8}]};
      profile=key;history.delete(key);future.delete(key)
    }
    track();render()
  }
  function removeProfile(){
    if(preset(profile)||!confirm('Delete the layout “'+board().label+'” from your draft?'))return;
    delete c.profiles[profile];
    const d=c.display;
    d.order=d.order.filter(k=>k!==profile);
    if(d.order.length<2)d.rotation=false;
    if(c.active_profile===profile)c.active_profile=d.order[0]||keys()[0];
    profile=keys()[0];track();render();
  }
  function action(key,btn){
    switch(key){
      case 'undo':travel(history,future);break;
      case 'redo':travel(future,history);break;
      case 'restore':commit(structuredClone((preset(profile)?meta.templates:meta.config.profiles)[profile].tiles),0);break;
      case 'new':case 'copy':case 'rename':editProfile(key);break;
      case 'delete':removeProfile();break;
      case 'remove':commit(tiles().filter((_,i)=>i!==selected));break;
      case 'preview':proof();break;
      case 'arrange':arrange();break;
      case 'discover':discover(btn);break;
      case 'pin':c.active_profile=profile;c.display.rotation=false;track();playback();break;
      case 'cycle':{
        const d=c.display,include=!d.order.includes(profile);
        d.order=include?[...d.order,profile]:d.order.filter(k=>k!==profile);
        if(d.order.length)c.active_profile=d.order[0];
        track();playback();break
      }
      case 'source':{
        const group=btn.dataset.group;
        document.querySelector('nav [data-tab="connections"]').click();
        const block=group?$('source-'+group):document.querySelector('[data-path="widgets.github"]')?.closest('details');
        if(block){block.open=true;block.scrollIntoView({block:'start'})}
        break
      }
    }
  }

  // Use one pointer model for pen, touch and mouse. Only commit on pointerup.
  let drag, suppressClick=false;
  function locate(event){
    const r=$('paperGrid').getBoundingClientRect();
    return {x:(event.clientX-r.left)*COLS/r.width,y:(event.clientY-r.top)*ROWS/r.height};
  }
  function begin(event){
    if(!event.isPrimary||event.button!==0||drag)return;
    const tile=event.target.closest('[data-idx]'),widget=event.target.closest('[data-kind]');
    if(!tile&&!widget)return;
    if(widget&&event.pointerType==='touch'&&!event.target.closest('svg'))return;
    if(tile&&pending)return;
    const btn=tile||widget,index=tile?+tile.dataset.idx:null;
    drag={id:event.pointerId,item:btn,index,kind:widget?.dataset.kind,
      resize:!!event.target.closest('.resize'),start:tile?locate(event):null,
      left:event.clientX,top:event.clientY};
    btn.setPointerCapture(event.pointerId);
  }
  function proposal(d,p){
    const list=tiles(), i=d.index, src=list[i];
    const dx=d.start?Math.round(p.x-d.start.x):0,dy=d.start?Math.round(p.y-d.start.y):0;
    if(d.resize){
      // Clamp against neighbouring tiles so a little sideways movement while
      // dragging vertically on a phone does not cancel the entire resize.
      let w=Math.max(MIN_W,Math.min(COLS-src.x,src.w+dx));
      let h=Math.max(MIN_H,Math.min(ROWS-src.y,src.h+dy));
      for(const other of list){
        if(other.x>=src.x+src.w&&other.y<src.y+h&&other.y+other.h>src.y)
          w=Math.min(w,other.x-src.x);
      }
      for(const other of list){
        if(other.y>=src.y+src.h&&other.x<src.x+w&&other.x+other.w>src.x)
          h=Math.min(h,other.y-src.y);
      }
      return {next:update(i,{w,h}),idx:i,message:`Resize · ${w} × ${h}`}
    }
    if(p.x<0||p.x>=COLS||p.y<0||p.y>=ROWS)return null;
    const j=list.findIndex(t=>p.x>=t.x&&p.x<t.x+t.w&&p.y>=t.y&&p.y<t.y+t.h);
    if(d.kind){
      if(j!==-1)return {next:replacement(d.kind,j),idx:j,message:'Replace '+name(list[j])+' with '+meta.widgets[d.kind].label};
      const t=freeSpot(d.kind,p);
      return t?{next:[...list,t],idx:list.length,message:'Add '+meta.widgets[d.kind].label}:null
    }
    if(j!==-1&&j!==i)return {next:swap(i,j),idx:i,message:'Swap with '+name(list[j])};
    const x=Math.min(COLS-src.w,Math.max(0,src.x+dx)),y=Math.min(ROWS-src.h,Math.max(0,src.y+dy));
    return {next:update(i,{x,y}),idx:i,message:`Column ${x+1} · Row ${y+1}`}
  }
  function move(event){
    if(!drag||drag.id!==event.pointerId)return;
    const d=drag;
    if(!d.active){
      if(Math.hypot(event.clientX-d.left,event.clientY-d.top)<5)return;
      d.active=true;arrange();d.item.classList.add('dragging');
      d.ghost=document.createElement('div');d.ghost.className='tile-ghost';
      $('paperGrid').appendChild(d.ghost)
    }
    d.pointer={clientX:event.clientX,clientY:event.clientY};
    showDropTarget(d)
  }
  function showDropTarget(d){
    if(d!==drag)return;
    // Keep the grid reachable when starting a drag near the bottom of the library.
    if(d.kind){
      cancelAnimationFrame(d.raf);
      const top=$('paperGrid').getBoundingClientRect().top;
      if(top<12&&d.pointer.clientY<115&&window.scrollY>0){
        window.scrollBy(0,-Math.min(12-top,Math.max(4,(115-d.pointer.clientY)*.45)));
        d.raf=requestAnimationFrame(()=>showDropTarget(d));
      }
    }
    const step=proposal(d,locate(d.pointer));
    d.step=step&&valid(step.next)?step:null;
    d.ghost.hidden=!step;
    if(step){
      d.ghost.style.cssText=measure(step.next[step.idx]);
      d.ghost.classList.toggle('blocked',!d.step);
      d.ghost.textContent=d.step?name(step.next[step.idx]):'Overlap'
    }
    hint(d.step?step.message:step?'That space overlaps another tile.':'Drop onto the grid or release to cancel.')
  }
  function finish(event){
    if(!drag||event.pointerId!==drag.id)return;
    const d=drag;drag=null;
    if(!d.active)return;
    suppressClick=true;setTimeout(()=>suppressClick=false,0);
    cancelAnimationFrame(d.raf);
    d.item.classList.remove('dragging');d.ghost.remove();
    if(event.type==='pointerup'&&d.step){
      cancelChoice();commit(d.step.next,d.step.idx);focusTile()
    }else hint()
  }
  const root=document.getElementById('boardStudio');
  root.addEventListener('pointerdown',begin);
  root.addEventListener('pointermove',move);
  for(const event of ['pointerup','pointercancel','lostpointercapture'])root.addEventListener(event,finish);
  root.addEventListener('click',e=>{
    const btn=e.target.closest('button');
    if(!btn||btn.disabled||suppressClick)return;
    const d=btn.dataset;
    if(d.kind){add(d.kind);return}
    if(d.idx!==undefined){select(+d.idx);return}
    if(!d.tab)cancelChoice();
    if(d.entity){
      simpleEdit('sensor',d.entity);$('sensorId').value=d.entity;
      $('sensorSearch').hidden=true;
    }
    if(d.symbol){
      simpleEdit('icon',d.symbol);
      root.querySelectorAll('[data-symbol]').forEach(b=>b.setAttribute('aria-pressed',b===btn));
      $('chosenIcon').textContent=d.symbol==='auto'?'Auto · '+def(tiles()[selected]).icon:d.symbol;
    }
    if(d.board)action(d.board,btn)
  });
  root.addEventListener('input',e=>{
    const el=e.target;
    if(el.id==='widgetQuery'){filter=el.value;cancelChoice();library()}
    if(el.id==='searchEntities')matches();
    if(el.id==='tileTitle')simpleEdit('title',el.value);
    if(el.id==='sensorId')simpleEdit('sensor',el.value.trim());
  });
  root.addEventListener('change',e=>{
    const el=e.target;
    if(el.id==='widgetGroup'){group=el.value;cancelChoice();library()}
    if(el.id==='boardProfile'){profile=el.value;render()}
    if(el.id==='tileKind'){cancelChoice();commit(replacement(el.value,selected))}
    if(el.id==='swapTile'&&el.value!=='')commit(swap(selected,+el.value));
    if(el.dataset.rect){
      const axis=el.dataset.rect, offset=Number(axis==='x'||axis==='y');
      const list=update(selected,{[axis]:+el.value-offset});
      if(el.value===''||!valid(list)){
        el.value=tiles()[selected][axis]+offset;
        status('Choose an open position or use Swap with.',true)
      }else{
        simpleEdit(axis,+el.value-offset);
        for(const input of root.querySelectorAll('[data-rect]')){
          const axis=input.dataset.rect,t=tiles()[selected];
          input.max=({x:COLS-t.w+1,y:ROWS-t.h+1,w:COLS-t.x,h:ROWS-t.y})[axis]
        }
      }
    }
  });
  root.addEventListener('keydown',e=>{
    if(e.target.matches('input,textarea,select'))return;
    if(e.key==='Escape'){cancelChoice();arrange()}
    if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){
      e.preventDefault();action(e.shiftKey?'redo':'undo');focusTile();return
    }
    const button=e.target.closest('[data-idx]');
    if(!button)return;
    const i=+button.dataset.idx,t=tiles()[i];
    const dir=({ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]})[e.key];
    if(dir){
      e.preventDefault();
      const [x,y]=dir;
      commit(update(i,e.shiftKey?{w:t.w+x,h:t.h+y}:{x:t.x+x,y:t.y+y}),i);
      focusTile()
    }
  });
  return {load,leave,cards,sources,render,pick,entityField}
})();
