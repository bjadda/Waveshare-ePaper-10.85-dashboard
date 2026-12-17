// Private e-paper pictures. Nothing in this module requests a stream or uploads a source file.
function photoFor(id,date=new Date()){
 if(id!=='daily-album')return state.photos.find(p=>p.id===id);
 const daily=state.photos.filter(p=>p.album===true);
 if(!daily.length)return null;
 // Use the local calendar date. 23-hour and 25-hour days still change once.
 const day=Date.UTC(date.getFullYear(),date.getMonth(),date.getDate())/86400000;
 return daily[((day%daily.length)+daily.length)%daily.length]
}
function photoChoices(){
 const today=photoFor('daily-album');
 return [...SCENES,...(today?[{id:'daily-album',group:'Mine',name:'Daily album',src:today.src}]:[]),...state.photos]
}
function previewPng(src){
 const prefix='data:image/png;base64,';
 if(typeof src!=='string'||!src.startsWith(prefix+'iVBORw0KGgo')||src.length>4000000)return '';
 const payload=src.slice(prefix.length);
 if(payload.length%4!==0||!/^[a-zA-Z0-9+/]+={0,2}$/.test(payload))return '';
 return 'data:image/png;base64,'+encodeURIComponent(payload);
}
function picturePreview(key){
 // A library item selects an asset by ID. Only built-in scenes can use SVG.
 const scene=SCENES.find(item=>item.id===key);
 return scene?scene.src:previewPng(photoFor(key)?.src);
}
async function getPhotoArt(t,dark,date){
 const p=photoFor(t.asset,date);if(!p)return null;
 if(!artCache.has(p.id))artCache.set(p.id,getImage(p.src).catch(()=>null));
 const img=await artCache.get(p.id);
 if(!img||!dark||!p.positive)return img;
 const k='negative:'+p.id;
 if(!artCache.has(k)){
  // Only this rectangle is pre-inverted. Captions, seams and paired data keep their theme.
  const cv=document.createElement('canvas');cv.width=img.naturalWidth;cv.height=img.naturalHeight;
  const ctx=cv.getContext('2d');ctx.drawImage(img,0,0);
  ctx.globalCompositeOperation='difference';ctx.fillStyle='white';ctx.fillRect(0,0,cv.width,cv.height);
  artCache.set(k,getImage(cv.toDataURL()).catch(()=>null))
 }
 return artCache.get(k)
}

function photoCrop(width,height,ratio,zoom,x,y){
 const w=Math.min(width,height*ratio)/zoom,h=w/ratio;
 const bounded=t=>Math.max(0,Math.min(t,1)),scale=Math.min(1,1080/w,640/h);
 return {x:(width-w)*bounded(x),y:(height-h)*bounded(y),w,h,
   outW:Math.max(1,Math.round(w*scale)),outH:Math.max(1,Math.round(h*scale))}
}

function photoDither(frame,exposure){
 // Floyd–Steinberg diffusion with a short, reusable error buffer.
 const {width:w,height:h,data}=frame,err=new Float32Array(w+2),gamma=Math.pow(2,-exposure);
 const table=Float32Array.from({length:256},(_,v)=>255*Math.pow(v/255,gamma));
 for(let y=0,n=0;y<h;y++){
  let right=0,downLeft=0,down=0;
  for(let x=1;x<=w;x++,n+=4){
   const level=table[Math.round(data[n]*.299+data[n+1]*.587+data[n+2]*.114)]+err[x]+right;
   const bit=level>127?255:0,error=(level-bit)/16;
   data[n]=data[n+1]=data[n+2]=bit;data[n+3]=255;
   right=7*error;
   err[x-1]=downLeft+3*error;
   downLeft=down+5*error;
   down=error
  }
  err[w]=downLeft
 }
 return frame
}

// Encode one bit per pixel to leave room for several pictures on the original Zero.
// Browsers without CompressionStream still get a normal monochrome canvas PNG.
async function photoPNG(canvas){
 if(typeof CompressionStream==='undefined')return canvas.toDataURL();
 const {width:w,height:h}=canvas,stride=1+Math.ceil(w/8);
 const bits=new Uint8Array(h*stride),pixels=canvas.getContext('2d').getImageData(0,0,w,h).data;
 for(let y=0,p=0;y<h;y++)for(let x=0;x<w;x++,p+=4)
  if(pixels[p])bits[y*stride+1+(x>>3)]|=128>>(x&7);
 const deflate=new Blob([bits]).stream().pipeThrough(new CompressionStream('deflate'));
 const compressed=new Uint8Array(await new Response(deflate).arrayBuffer());
 function chunk(type,bytes){
  const block=new Uint8Array(12+bytes.length),view=new DataView(block.buffer);
  view.setUint32(0,bytes.length);block.set(new TextEncoder().encode(type),4);block.set(bytes,8);
  let crc=-1;
  for(let i=4;i<block.length-4;i++){
   crc^=block[i];for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0)
  }
  view.setUint32(block.length-4,~crc);return block
 }
 const header=new Uint8Array(13),view=new DataView(header.buffer);
 view.setUint32(0,w);view.setUint32(4,h);header[8]=1;
 const file=new Blob([new Uint8Array([137,80,78,71,13,10,26,10]),
   chunk('IHDR',header),chunk('IDAT',compressed),chunk('IEND',new Uint8Array(0))],{type:'image/png'});
 return new Promise((resolve,reject)=>{
  const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(reader.error);reader.readAsDataURL(file)
 })
}

function registerPhotoCamera(dialog, importStill, hasPreview){
 // Tickets are kept only for the lifetime of the open picker. DOM option
 // values are local indexes. Neither the ticket nor the label enters photos.
 const trigger=$('phHome'),bar=$('phHomeBar'),list=$('phHomeList'),use=$('phHomeStill');
 const status=$('phHomeStatus'),retry=$('phHomeRetry');
 const password=$('phHomePassword'),unlock=$('phHomeUnlock'),setup=$('phHomeSetup');
 let sequence=0,tickets=[];
 function clear(){
  sequence++;tickets=[];
  list.replaceChildren();list.hidden=use.hidden=retry.hidden=true;
  password.value='';password.hidden=unlock.hidden=setup.hidden=true;
  status.textContent=''
 }
 function close(){
  clear();bar.hidden=true;trigger.setAttribute('aria-expanded','false')
 }
 function active(n){return sequence===n&&dialog.open&&!bar.hidden}
 async function discover(confirm=false){
  if(!onPi||!dialog.open)return;
  const credentials=confirm===true?{password:password.value}:{};
  clear();bar.hidden=false;trigger.setAttribute('aria-expanded','true');
  if(!hub.ha?.active){
   status.textContent='Connect Home Assistant in Connections to choose a camera.';
   return
  }
  const n=sequence;status.textContent='Finding cameras…';
  try{
   const response=hubRequest('/cameras',hAuth(credentials));
   delete credentials.password;
   const result=await response;
   if(!active(n))return;
   if(result.cameraAuth==='setup'){
    status.textContent='Set a Paperboard password under Device before using cameras on this network.';
    setup.hidden=false;retry.hidden=false;return
   }
   if(result.cameraAuth==='limited'){
    status.textContent='Too many attempts. Wait five minutes and try again.';
    retry.hidden=false;return
   }
   if(result.cameraAuth){
    status.textContent=result.cameraAuth==='retry'?'Check your Paperboard password and try again.':
      'Confirm your Paperboard password to access cameras in this browser for five minutes.';
    password.hidden=unlock.hidden=false;
    password.focus();return
   }
   const cameras=result.cameras||[];
   if(!cameras.length){
    status.textContent='No cameras available for this Home Assistant account.';
    retry.hidden=false;return
   }
   list.add(new Option('Select a camera',''));
   cameras.forEach(({id,label},i)=>{
    tickets.push(id);list.add(new Option(label||'Camera '+(i+1),String(i)))
   });
   list.hidden=use.hidden=false;use.disabled=true;
   status.textContent='Get one still from the selected camera. '+(hasPreview()?'This replaces the open preview.':'Review it before saving.');
   list.focus({preventScroll:true})
  }catch{
   if(!active(n))return;
   status.textContent='Camera list unavailable. Check your Home Assistant connection.';
   retry.hidden=false
  }
 }
 trigger.hidden=!onPi;
 trigger.onclick=()=>bar.hidden?discover():close();
 retry.onclick=discover;
 unlock.onclick=()=>{if(!unlock.hidden&&password.reportValidity())discover(true)};
 password.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();unlock.click()}};
 list.onchange=()=>{use.disabled=list.value===''||!tickets[Number(list.value)]};
 use.onclick=async()=>{
  if(!onPi||use.disabled||!dialog.open||bar.hidden||list.value==='')return;
  const id=tickets[Number(list.value)];if(!id)return;
  clear();const n=sequence;status.textContent='Getting one still…';
  try{
   const file=await hubRequest('/camera',hAuth({id}),true);
   if(!active(n))return;
   if(!['image/jpeg','image/png'].includes(file.type)||!file.size)throw Error();
   await importStill(file,()=>active(n))
  }catch{
   if(!active(n))return;
   status.textContent='Still unavailable or selection expired. Refresh the camera list to try again.';
   retry.hidden=false
  }
 };
 return close
}

function registerPhotos(){
 const dialog=document.createElement('dialog');
 dialog.id='photoStudio';dialog.setAttribute('aria-labelledby','phTitle');
 dialog.innerHTML='<header><div><small>PICTURES / MINE</small><h2 id="phTitle">Photo studio</h2></div>'+
  '<button type="button" class="icon" id="phClose" aria-label="Close photo studio">×</button></header>'+
  '<div class="phBody"><div class="phSources"><button id="phChoose" class="primary" type="button">'+
  '<svg width="19" height="19" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V3M6 9l6-6 6 6M3 15v6h18v-6"/></svg>Choose file</button>'+
  '<button type="button" id="phTake" class="bordered"><svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 7h5l2-3h6l2 3h5v13H2Z"/><circle cx="12" cy="13" r="4"/></svg>Take photo</button>'+
  '<button type="button" id="phHome" class="bordered" aria-controls="phHomeBar" aria-expanded="false" hidden>'+
  '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10l9-7 9 7v11H3Z M12 21V10m0 6 4-4m-4 5-4-4"/></svg>Home Assistant</button>'+
  '<input id="phCamera" type="file" accept="image/*" capture="environment" hidden>'+
  '<span>Up to 20 MB · JPEG, PNG, WebP or AVIF</span></div>'+
  '<div id="phHomeBar" hidden><p id="phHomeStatus" role="status"></p>'+
  '<input id="phHomePassword" type="password" aria-label="Paperboard password" placeholder="Paperboard password" autocomplete="current-password" maxlength="128" required hidden>'+
  '<button type="button" class="primary" id="phHomeUnlock" hidden>Confirm password</button>'+
  '<a id="phHomeSetup" href="/?device" target="_blank" rel="noopener" hidden>Open device settings</a>'+
  '<select id="phHomeList" aria-label="Home Assistant camera" autocomplete="off" hidden></select>'+
  '<button type="button" class="primary" id="phHomeStill" hidden disabled>Get still</button>'+
  '<button type="button" class="bordered" id="phHomeRetry" hidden>Refresh camera list</button></div>'+
  '<div class="phGrid"><div id="phStage">'+
  '<div id="phEmpty"><svg viewBox="0 0 260 116" width="225" role="img" aria-label="Sun over mountains"><circle cx="173" cy="36" r="26" fill="currentColor"/>'+
  '<path d="M8 99L88 22l48 47 25-19 41 32 12-13 37 30ZM52 57l35-7 10 9 18-9M8 106h243M38 113h161"/></svg>'+
  '<strong>Drop a picture here</strong><span>Or choose a source above. Only a black-and-white copy is saved.</span></div>'+
  '<canvas id="phPreview" tabindex="0" aria-label="Black and white crop. Drag or use arrow keys to reposition." hidden></canvas>'+
  '<div id="phCaption" hidden><span id="phResolution"></span><span id="phDragHelp">Drag to reframe</span></div></div>'+
  '<div id="phOptions" hidden><label class="phField" for="phName">Picture name<input id="phName" maxlength="40" autocomplete="off"></label>'+
  '<div id="phAdjust"><label class="phField" for="phRatio">Crop<select id="phRatio">'+
  '<option value="original">Original shape</option><option value="tile">Selected tile</option><option value="panel">Full panel</option>'+
  '<option value="wide">Landscape · 3∶2</option><option value="square">Square</option><option value="portrait">Portrait · 3∶4</option></select></label>'+
  '<label class="phField" for="phZoom"><span>Zoom <output id="phZoomValue"></output></span><input type="range" min="100" max="400" value="100" step="5" id="phZoom"></label>'+
  '<label class="phField" for="phEV"><span>Exposure <output id="phEVValue"></output></span><input type="range" min="-1.6" max="1.6" step="0.1" value="0" id="phEV"></label></div>'+
  '<label class="phOption"><input type="checkbox" id="phPositive" checked>Keep positive in dark mode</label>'+
  '<label class="phOption"><input type="checkbox" id="phAlbum">Include in Daily album</label></div></div>'+
  '<div id="phMine" hidden><div class="phListHead"><strong>Mine</strong><span id="phCount"></span></div><div id="phList"></div>'+
  '<p>Choose a picture to rename it or change its options. Place Daily album on a dashboard for one picture per day.</p></div>'+
  '<p class="phNotice" id="phMessage" role="alert" hidden></p></div>'+
  '<footer><button type="button" id="phReset" hidden>Reset crop</button><button type="button" class="bordered" id="phCancel">Cancel</button>'+
  '<button type="button" id="phSave" class="primary" disabled>Add to Mine</button></footer>';
 document.body.append(dialog);
 const file=$('photo'),camera=$('phCamera'),cv=$('phPreview'),stage=$('phStage'),commitPhoto=$('phSave');
 $('phChoose').after(file);
 const ctx=cv.getContext('2d',{willReadFrequently:true});
 let original=null,editing=null,x=.5,y=.5,drag=null,pending=0,job=0,busy=false;
 const closeCamera=registerPhotoCamera(dialog,(file,active)=>load(file,null,active),()=>!!original);
 const message=text=>{
  const p=$('phMessage');p.hidden=!text;p.textContent=text;
  if(text)p.scrollIntoView({block:'nearest'})
 };
 function invalidate(){
  closeCamera();
  job++;cancelAnimationFrame(pending);pending=0;original=null;editing=null;drag=null;
  cv.width=cv.height=1;cv.hidden=true;commitPhoto.disabled=true;
  $('phOptions').hidden=$('phCaption').hidden=$('phReset').hidden=true;
  $('phEmpty').hidden=false;dialog.classList.remove('phReady');message('')
 }
 function albumList(){
  $('phMine').hidden=!state.photos.length;
  const count=state.photos.filter(p=>p.album).length;
  $('phCount').textContent=count+' in Daily album · '+Math.round(JSON.stringify(state.photos).length/21000)+'% of storage used';
  const list=$('phList');list.replaceChildren();
  state.photos.forEach(p=>{
   const btn=document.createElement('button'),img=document.createElement('img'),label=document.createElement('span');
   img.src=p.src;img.alt='';label.textContent=p.name;
   btn.type='button';btn.title=p.name+(p.album?' · Daily album':'');btn.dataset.photoKey=p.id;
   btn.setAttribute('aria-pressed',String(p===editing));btn.append(img,label);
   if(p.album){const badge=document.createElement('small');badge.textContent='Daily';btn.append(badge)}
   btn.onclick=()=>load(null,p);list.append(btn)
  })
 }
 function settings(){
  const ratio={original:original.naturalWidth/original.naturalHeight,tile:xpx(sel().w)/(60*sel().h),
    panel:1360/480,wide:1.5,square:1,portrait:.75}[$('phRatio').value];
  return photoCrop(original.naturalWidth,original.naturalHeight,ratio,$('phZoom').valueAsNumber/100,x,y)
 }
 function draw(){
  pending=0;
  if(!original)return;
  const area=settings(),ev=$('phEV').valueAsNumber;
  cv.width=area.outW;cv.height=area.outH;
  ctx.fillStyle='white';ctx.fillRect(0,0,cv.width,cv.height);
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(original,area.x,area.y,area.w,area.h,0,0,cv.width,cv.height);
  if(!editing)ctx.putImageData(photoDither(ctx.getImageData(0,0,cv.width,cv.height),ev),0,0);
  $('phZoomValue').textContent=$('phZoom').value+'%';
  $('phEVValue').textContent=(ev>0?'+':'')+ev.toFixed(1);
  $('phResolution').textContent=cv.width+' × '+cv.height+' · 1-bit';
  const canPan=!editing&&(area.w<original.naturalWidth-.5||area.h<original.naturalHeight-.5);
  $('phDragHelp').textContent=editing?'Saved picture':canPan?'Drag to reframe':'Zoom to reframe';
  cv.style.cursor=canPan?'grab':'auto';cv.style.touchAction=canPan?'none':'pan-y';
 }
 function queue(){if(!pending)pending=requestAnimationFrame(draw)}
 function reset(){
  x=y=.5;$('phZoom').value=100;$('phEV').value=0;$('phRatio').value='original';draw()
 }
 async function load(f,p,active=null){
  if(busy||(!f&&!p))return;
  if(f&&(!['image/jpeg','image/png','image/webp','image/avif','image/heic','image/heif'].includes(f.type)||f.size>20*1024*1024))
   return message('Choose a JPEG, PNG, WebP or AVIF up to 20 MB.');
  if(!active)closeCamera();
  let version=++job;
  const url=p?p.src:URL.createObjectURL(f);
  try{
   const source=await getImage(url);
   if(version!==job||busy||active&&!active())return;
   if(!source.naturalWidth||!source.naturalHeight)throw Error();
   invalidate();version=job;
   original=source;editing=p;
   $('phName').value=p?.name||'Photo '+(state.photos.length+1);
   $('phPositive').checked=p?p.positive===true:true;$('phAlbum').checked=p?.album===true;
   $('phEmpty').hidden=true;dialog.classList.add('phReady');
   $('phAdjust').hidden=$('phReset').hidden=!!p;
   $('phOptions').hidden=$('phCaption').hidden=cv.hidden=false;
   commitPhoto.disabled=false;commitPhoto.textContent=p?'Save changes':'Add to Mine';
   reset();albumList();$('phOptions').closest('.phBody').scrollTop=0
  }catch{
   if(version===job){
    if(active&&active())throw Error();
    message('This browser could not open the picture. Try a smaller JPEG or PNG.')
   }
  }finally{if(!p)URL.revokeObjectURL(url)}
 }
 $('upload').onclick=()=>{
  invalidate();albumList();commitPhoto.textContent='Add to Mine';dialog.showModal();
  dialog.querySelector('.phBody').scrollTop=0
 };
 $('phChoose').onclick=()=>file.click();
 $('phTake').onclick=()=>camera.click();
 for(const input of [file,camera])input.onchange=()=>{
  const f=input.files?.[0];input.value='';load(f,null)
 };
 dialog.onkeydown=e=>e.stopPropagation();
 dialog.onclose=()=>{invalidate();$('phList').replaceChildren()};
 $('phClose').onclick=$('phCancel').onclick=()=>dialog.close();
 $('phReset').onclick=reset;
 $('phRatio').onchange=()=>{x=y=.5;queue()};
 $('phEV').oninput=$('phZoom').oninput=queue;
 dialog.ondragover=e=>{e.preventDefault();stage.classList.add('phDrop')};
 dialog.ondragleave=e=>{if(!dialog.contains(e.relatedTarget))stage.classList.remove('phDrop')};
 dialog.ondrop=e=>{e.preventDefault();stage.classList.remove('phDrop');load(e.dataTransfer.files?.[0],null)};
 cv.onpointerdown=e=>{
  if(!original||editing||!e.isPrimary||e.button!==0||cv.style.cursor!=='grab')return;
  const a=settings(),box=cv.getBoundingClientRect();
  drag={id:e.pointerId,px:e.clientX,py:e.clientY,x,y,
    sx:a.w/box.width/Math.max(.01,original.naturalWidth-a.w),
    sy:a.h/box.height/Math.max(.01,original.naturalHeight-a.h)};
  cv.setPointerCapture(e.pointerId)
 };
 cv.onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return;
  x=clamp(drag.x-(e.clientX-drag.px)*drag.sx,0,1);
  y=clamp(drag.y-(e.clientY-drag.py)*drag.sy,0,1);queue()
 };
 cv.onlostpointercapture=cv.onpointercancel=cv.onpointerup=()=>{drag=null};
 cv.onkeydown=e=>{
  if(editing||!e.key.startsWith('Arrow'))return;
  e.preventDefault();const n=e.shiftKey ? .15 : .03;
  if(e.key==='ArrowLeft')x-=n;if(e.key==='ArrowRight')x+=n;
  if(e.key==='ArrowUp')y-=n;if(e.key==='ArrowDown')y+=n;
  x=clamp(x,0,1);y=clamp(y,0,1);queue()
 };
 commitPhoto.onclick=async()=>{
  if(!original||busy)return;
  closeCamera();
  const name=$('phName').value.trim();
  if(!name||/[<>\u0000-\u001f]/.test(name))return message('Give this picture a short name without angle brackets.');
  const version=job;busy=true;commitPhoto.disabled=true;
  try{
   if(pending){cancelAnimationFrame(pending);draw()}
   const src=editing?editing.src:await photoPNG(cv);
   if(version!==job)return;
   if(!editing&&state.photos.some(p=>p.src===src))return message('This picture is already in Mine. Choose its thumbnail below to edit it.');
   const id=editing?.id||'mine-'+Array.from(crypto.getRandomValues(new Uint32Array(3)),n=>n.toString(16).padStart(8,'0')).join('');
   const item={id,src,name,group:'Mine',positive:$('phPositive').checked,album:$('phAlbum').checked};
   const next=editing?state.photos.map(p=>p===editing?item:p):[item,...state.photos];
   if(src.length>2000000||next.length>100||JSON.stringify(next).length>2100000)
    return message('Picture storage is full. Remove an unused picture or try a tighter crop.');
   state.photos=next;save();examplesCache.clear();
   const warning=$('saved').textContent.startsWith('Unsaved')||$('saved').textContent.includes('until this page closes');
   dialog.close();previousCategory.picture='Mine';previousScroll.picture=0;
   if(panel==='picture'){category='Mine';$('search').value='';populate()}
   else openLibrary('picture');
   withLibrary(render);
   toast(warning?(onPi?'Browser storage full. Apply to Pi before closing.':'Browser storage full. Save a private backup before closing.'):
     (item.album?'Saved in Mine and Daily album.':'Saved in Mine. Drag the picture onto a dashboard.'))
  }catch{if(version===job)message('Could not save this picture. Try a smaller image.')}
  finally{busy=false;commitPhoto.disabled=!original}
 }
}
