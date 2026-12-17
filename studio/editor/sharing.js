// Build a new document, never a copy of the user's backup with some fields removed.
function shareProject(project){
 const p=project.sets.find(v=>v.id===project.activeSet);
 const out={layouts:{},appearances:{},copies:{},sets:[],activeSet:'set-1-1',photos:[]};
 const boards=p.boards.map((_,i)=>'copy-1-'+(i+1));
 const publicFields=new Set(Object.keys(hub?.catalog||{}).filter(k=>!k.startsWith('custom_')));
 for(const k of Object.values(READ_GROUPS).flatMap(g=>g[1].split(' '))){
  if(!k.startsWith('custom_')&&!onPi)publicFields.add(k)
 }
 for(const k of clockKeys)publicFields.add(k);
 const icons=new Set(['none',...Object.values(ICON_GROUPS).flat()]);
 const scenes=new Set(SCENES.map(a=>a.id));
 const style=s=>{
  const result={};
  for(const [k,v] of Object.entries(s||{})){
   if(!Object.hasOwn(BASE,k)&&k!=='custom')continue;
   if(typeof v==='boolean'||Number.isFinite(v)||THEMES.some(t=>t.style[k]===v)||
       ('solid double dots dash dashdot wave none slash stars branch ticks diamond blocks line auto plain upper off on paper night'.split(' ').includes(v)))result[k]=v;
  }
  return result
 };
 function tile(t){
  const {kind,x,y,w,h}=t,r=t.readout;
  const item={kind,x,y,w,h};
  if(icons.has(t.icon))item.icon=t.icon;
  if(scenes.has(t.asset))item.asset=t.asset;
  else if(kind==='picture')item.asset=SCENES[0].id;
  for(const k of ['cover','keepTile','positive'])if(typeof t[k]==='boolean')item[k]=t[k];
  if(r){
   const {format,art,scale,share,captions,position}=r;
   item.readout={format,art,scale,share,captions,position,items:r.items.map(m=>{
    const value={key:publicFields.has(m.key)?m.key:'unlinked',size:m.size};
    if(icons.has(m.icon))value.icon=m.icon;
    return value
   })};
   if(scenes.has(r.picture))item.readout.picture=r.picture;
  }
  return item
 }
 p.boards.forEach((key,i)=>{
  const k=boards[i],appearance=project.appearances[key]||{};
  const origin=project.copies[key]?.origin||key;
  if(!Object.hasOwn(D.profiles,origin))throw Error('Unknown dashboard');
  out.layouts[k]=project.layouts[key].map(tile);
  out.copies[k]={origin,label:'Dashboard '+(i+1)};
  out.appearances[k]={base:style(appearance.base),parts:{}};
  if(appearance.independent)out.appearances[k].independent=true;
  for(const [index,s] of Object.entries(appearance.parts||{})){
   if(/^\d{1,2}$/.test(index))out.appearances[k].parts[index]=style(s);
  }
 });
 out.sets.push({id:out.activeSet,label:'Shared profile',minutes:5,boards,order:p.order.map(k=>boards[p.boards.indexOf(k)]),durations:{}});
 if(p.profileStyle)out.sets[0].profileStyle=style(p.profileStyle);
 return out
}
function addSharedProfile(project,shared){
 const keys=new Map(),p=shared.sets[0];
 for(const k of p.boards){
  const local=freshID('copy');
  keys.set(k,local);
  project.layouts[local]=shared.layouts[k];
  project.appearances[local]=shared.appearances[k];
  project.copies[local]=shared.copies[k];
 }
 const id=freshID('set'),order=p.order.map(k=>keys.get(k));
 project.sets.push({...p,id,label:uniqueLabel('Imported profile',project.sets.map(s=>s.label)),boards:[...keys.values()],order,lastKey:order[0],lastIndex:0});
 project.activeSet=id;
 return project
}
