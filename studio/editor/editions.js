// The offline editor uses the fixture gallery. Connected previews use the Pi renderer.
const editionCache=new Map();
async function editionPreview(t,dark,dt){
 if(!editionCache.has(t.kind))editionCache.set(t.kind,getImage('data:image/png;base64,'+D.thumbs[t.kind]));
 const pic=t.kind==='postmark'?await getPhotoArt({asset:'daily-album'},dark,dt):null;
 return {image:await editionCache.get(t.kind),pic}
}
function drawEditionPreview(c,w,h,{image,pic}){
 const scale=Math.min(w/1360,h/480);
 c.save();c.translate((w-1360*scale)/2,(h-480*scale)/2);c.scale(scale,scale);
 c.drawImage(image,0,0,1360,480);
 if(pic){
  const [x,y,pw,ph]=[27,29,786,422];
  const fit=Math.min(pw/pic.width,ph/pic.height);
  c.beginPath();c.rect(x,y,pw,ph);c.clip();c.fillStyle="white";c.fillRect(x,y,pw,ph);
  c.drawImage(pic,x+(pw-pic.width*fit)/2,y+(ph-pic.height*fit)/2,pic.width*fit,pic.height*fit)
 }
 c.restore()
}
function newsSummary(){
 const s=hub.readings.series||{},status=s.newsStatus||hub.news||{};
 const count=s.news?.length||0;
 return ({pending:'Checking feeds',live:count+' headlines',partial:'Some feeds offline',cached:'Saved headlines',empty:'No matches',unavailable:'Check feeds',disconnected:'Connect'})[status.state]||'Connect'
}
function editionCards(){
 const count=state.photos?.filter(p=>p.album).length||0;
 const stateName=hub.readings.series?.newsStatus?.state;
 function card(key,icon,label,detail,badge,status){
  return '<button data-hb="'+key+'" class="hbCard" data-state="'+status+'"><i>'+ico(icon)+'</i><span><strong>'+label+'</strong><small>'+detail+'</small></span><em>'+safe(badge)+'</em></button>'
 }
 return card('news','globe','News','RSS and Atom headlines',newsSummary(),['cached','unavailable','partial'].includes(stateName)?'warn':stateName==='live'?'live':'off')+
  card('photos','camera','Photo studio','Take a photo or choose an album',count?count+' in album':'Import',count?'live':'off')
}
const feedExamples=[
 ['NRK · Siste nytt','https://www.nrk.no/nyheter/siste.rss'],
 ['BBC · World','https://feeds.bbci.co.uk/news/world/rss.xml'],
 ['NASA','https://www.nasa.gov/news-release/feed/'],
 ['GitHub · Changelog','https://github.blog/changelog/feed/']
];
function showNews(){
 const n=hub.news||{feeds:[],topic:''};
 hbPage('News','Choose up to six public feeds. Your Pi checks them every 20 minutes, independently of dashboard rotation.',
 '<div class="hbSteps pbNews"><div class="newsHead"><div><strong>Paperboard Post</strong><p>One lead story, two more headlines and a link you can scan.</p></div>'+
 hubButton('add','Add dashboard','bordered','data-key="paper-post"')+'</div>'+
 '<label>RSS or Atom · one HTTPS address per line<textarea id="editionFeeds" rows="4" maxlength="6144" autocapitalize="off" autocomplete="off" spellcheck="false" placeholder="https://example.org/feed.xml"></textarea></label>'+
 '<div class="newsPicks">'+feedExamples.map(([name],i)=>hubButton('chooseFeed','+ '+safe(name),'bordered','data-feed="'+i+'"')).join('')+'</div>'+
 hubInput('editionTopic','Filter by words or categories · optional','text',n.topic||'','Science, local, technology')+
 '<p>Match any comma-separated term. Leave blank for all stories. Use public feed addresses without tokens. Publishers will see requests from your network.</p>'+
 '<div class="newsActions">'+hubButton('saveNews','Save feeds','primary')+(n.feeds.length?hubButton('disconnectNews','Disconnect news','danger'):'')+'</div>'+
 '<div id="newsSample" aria-live="polite"></div></div>');
 $('editionFeeds').value=n.feeds.join('\n');$('editionTopic').maxLength=64;
 drawNews()
}
function drawNews(){
 const el=$('newsSample');if(!el)return;
 const series=hub.readings.series||{},ts=series.newsStatus?.ts;
 el.innerHTML='<strong>'+safe(newsSummary())+(ts?' · '+safe(ago(ts)):'')+'</strong>'+
 (series.news||[]).slice(0,3).map(item=>'<article><small>'+safe(item.source||'News')+(item.ts?' · '+safe(ago(item.ts)):'')+'</small><b>'+safe(item.title)+'</b></article>').join('')
}
function feedsFromInput(){
 return [...new Set($('editionFeeds').value.split(/\r?\n/).map(v=>v.trim()).filter(Boolean))]
}
function pickFeed(index){
 const feeds=feedsFromInput(),entry=feedExamples[index];
 if(entry&&!feeds.includes(entry[1])){
  if(feeds.length>=6)return hbStatus('Choose up to six feeds.',true);
  $('editionFeeds').value=[...feeds,entry[1]].join('\n')
 }
}
async function saveFeeds(remove=false){
 const feeds=remove?[]:feedsFromInput();
 if(!remove&&!feeds.length)return hbStatus('Add at least one public feed.',true);
 if(remove&&!confirm('Remove news subscriptions and clear saved headlines? Your dashboards stay in place.'))return;
 await mutate('news',{feeds,topic:remove?'':$('editionTopic').value.trim()});
 if(!remove){showNews();hbStatus('Feeds saved. The first headlines can take a minute or two.')}
}
