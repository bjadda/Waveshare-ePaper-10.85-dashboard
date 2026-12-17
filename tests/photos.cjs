// Synthetic pixels only. Node 20+ is sufficient, no browser or camera access.
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {resolve} = require('node:path');
const {inflateSync} = require('node:zlib');
const {runInNewContext} = require('node:vm');

class FileReader {
  async readAsDataURL(file) {
    this.result='data:image/png;base64,'+Buffer.from(await file.arrayBuffer()).toString('base64');
    this.onload();
  }
}
const env = {Blob, Response, CompressionStream, FileReader, TextEncoder, state:{photos:[]}, SCENES:[]};
runInNewContext(readFileSync(resolve(__dirname,'../studio/editor/photos.js'),'utf8'), env);
const {photoFor,photoDither,photoCrop,photoChoices,photoPNG}=env;
env.state.photos.push({id:'mine-1',src:'private'});
assert.equal(photoFor('daily-album'),null);
env.state.photos.push({id:'mine-2',album:true},{id:'mine-3',album:true});
const day=date=>photoFor('daily-album',new Date(date)).id;
assert.equal(day('2026-03-29T00:01'),day('2026-03-29T23:59'));
assert.notEqual(day('2026-03-29T00:01'),day('2026-03-30T00:01'));
assert.equal(photoChoices()[0].id,'daily-album');
assert.equal(env.state.photos.length,3);
const {x,y,w,h,outW,outH}=photoCrop(4200,3200,1.5,2,2,-1);
assert.deepEqual([x,y,w,h,outW,outH],[2100,0,2100,1400,960,640]);
const ramp=()=>({width:9,height:2,data:Uint8ClampedArray.from({length:72},(_,i)=>i%4===3?255:Math.floor(i/4)*14)});
const image=photoDither(ramp(),0);
const sum=ev=>photoDither(ramp(),ev).data.reduce((a,b)=>a+b,0);
assert.ok(sum(1)>sum(-1));
assert.ok(image.data.every(n=>n===255||n===0));
(async()=>{
  const png=await photoPNG({...image,getContext:()=>({getImageData:()=>image})});
  env.state.photos.push({id:'mine-4',src:png});
  assert.equal(decodeURIComponent(env.picturePreview('mine-4')),png);
  assert.equal(env.picturePreview('missing'),'');
  for(const src of ['https://example.invalid/image.png','data:image/svg+xml,svg',png+'"',null])
    assert.equal(env.previewPng(src),'');
  const bytes=Buffer.from(png.split(',')[1],'base64');
  assert.equal(bytes.readUInt32BE(16),9);
  assert.equal(bytes.readUInt32BE(20),2);
  assert.equal(bytes[24],1);
  assert.equal(bytes[25],0);
  const data=inflateSync(bytes.subarray(41,41+bytes.readUInt32BE(33)));
  for(let y=0;y<2;y++)for(let x=0;x<9;x++)
    assert.equal(!!(data[y*3+1+(x>>3)]&(128>>(x&7))),!!image.data[4*(y*9+x)]);
  console.log('Photo crop, exposure, one-bit PNG and album checks passed.');
})().catch(err=>{console.error(err);process.exitCode=1});
