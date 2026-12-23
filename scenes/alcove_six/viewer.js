'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
for(const c of $$('.comparison')) c.nextElementSibling.oninput=e=>c.style.setProperty('--cut',e.target.value+'%');
const art=$('#art'),web=$('#web'),trial=$('#trial'),scrub=$('#scrub'),play=$('#play'),views=$$('#views button'),gallery=$$('#gallery button');
const all=views.concat(gallery);
let scene,camera,renderer,target,frame=0,playing=false,t0=0,nodes={},defs={},pending=null,queue=0;
const mark=b=>all.forEach(x=>x.classList.toggle('on',x===b));
let scheduled=false;
function draw(){
 if(scheduled||!renderer||web.hidden)return;
 scheduled=true;requestAnimationFrame(()=>{scheduled=false;if(!web.hidden)renderer.render(scene,camera)})
}
function resize(){
 if(!renderer||web.hidden)return;
 const b=renderer.getSize(new THREE.Vector2());if(b.x!==web.clientWidth||b.y!==web.clientHeight)renderer.setSize(web.clientWidth,web.clientHeight,false);camera.aspect=web.clientWidth/web.clientHeight;camera.updateProjectionMatrix();draw()
}
function init(){
 const T=THREE;
 renderer=new T.WebGLRenderer({canvas:web,antialias:true,preserveDrawingBuffer:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));renderer.outputColorSpace=T.SRGBColorSpace;
 renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.06;
 camera=new T.PerspectiveCamera(56,4/3,.001,55);target=new T.Vector3();scene=new T.Scene();scene.background=new T.Color(0xd4dfdf);
 const bytes=Uint8Array.from(atob(payload),x=>x.charCodeAt(0)),buf=bytes.buffer;
 const len=new DataView(buf).getUint32(12,true),g=JSON.parse(new TextDecoder().decode(bytes.subarray(20,20+len))),start=28+len;
 function acc(i){
   const a=g.accessors[i],b=g.bufferViews[a.bufferView],n=({SCALAR:1,VEC2:2,VEC3:3,VEC4:4})[a.type],C=({5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array})[a.componentType];
   if(b.byteStride)throw Error("Interleaved buffer");
   return new T.BufferAttribute(new C(buf,start+(b.byteOffset||0)+(a.byteOffset||0),a.count*n),n,!!a.normalized)
 }
 const cache={};
 function tex(i) {
   if(cache[i])return cache[i];
   const src=g.images[g.textures[i].source],b=g.bufferViews[src.bufferView],o=start+(b.byteOffset||0);
   const url=URL.createObjectURL(new Blob([bytes.subarray(o,o+b.byteLength)],{type:src.mimeType}));
   const map=new T.TextureLoader().load(url,()=>{URL.revokeObjectURL(url);draw()});
   map.flipY=false;map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;map.wrapS=map.wrapT=T.RepeatWrapping;return cache[i]=map
 }
 const w=256,h=128,dat=new Float32Array(w*h*4);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){let k=.07+.35*y/h;
   if(y>80&&y<100)k+=1.1;if((x%65)<8&&y>41&&y<105)k+=1.75;
   dat.set([k*1.025,k,k*.95,1],(y*w+x)*4)}
 const em=new T.DataTexture(dat,w,h,T.RGBAFormat,T.FloatType);em.mapping=T.EquirectangularReflectionMapping;em.needsUpdate=true;
 const pm=new T.PMREMGenerator(renderer),studio=pm.fromEquirectangular(em).texture;pm.dispose();em.dispose();
 const mats=g.materials.map(m=>{
   const p=m.pbrMetallicRoughness||{},glass=m.name==='glass',co=p.baseColorFactor||[1,1,1,1];
   const part=m.name.includes(' / ');const opts={color:new T.Color(...co.slice(0,3)),metalness:Math.min(part?.91:.48,p.metallicFactor??1),roughness:p.roughnessFactor??1,side:T.DoubleSide,transparent:glass,opacity:glass?.20:1,depthWrite:!glass};
   if(part){opts.envMap=studio;opts.envMapIntensity=.72}
   if(p.baseColorTexture)opts.map=tex(p.baseColorTexture.index);
   if(m.emissiveFactor){opts.emissive=new T.Color(...m.emissiveFactor);opts.emissiveIntensity=2.1}
   return new T.MeshStandardMaterial(opts)
 });
 const objects=g.nodes.map(n=>{
   const o=new T.Group();o.name=n.name;if(n.translation)o.position.fromArray(n.translation);if(n.rotation)o.quaternion.fromArray(n.rotation);if(n.scale)o.scale.fromArray(n.scale);
   if(n.matrix!==undefined)new T.Matrix4().fromArray(n.matrix).decompose(o.position,o.quaternion,o.scale);
   if(n.mesh!==undefined)for(const part of g.meshes[n.mesh].primitives){
     const geo=new T.BufferGeometry(),a=part.attributes;geo.setAttribute('position',acc(a.POSITION));
     if(a.NORMAL!==undefined)geo.setAttribute('normal',acc(a.NORMAL));
     if(a.TEXCOORD_0!==undefined)geo.setAttribute('uv',acc(a.TEXCOORD_0));
     if(part.indices!==undefined)geo.setIndex(acc(part.indices));if(a.NORMAL===undefined)geo.computeVertexNormals();
     o.add(new T.Mesh(geo,mats[part.material]))
   }
   if(n.camera!==undefined)defs[n.name]={p:o.position.clone(),q:o.quaternion.clone(),f:g.cameras[n.camera].perspective.yfov*180/Math.PI};
   return o
 });
 g.nodes.forEach((n,i)=>(n.children||[]).forEach(j=>objects[i].add(objects[j])));
 for(const i of g.scenes[0].nodes){const n=objects[i];nodes[n.name]=n;scene.add(n)}
 if(!motion.names.slice(0,38).every(k=>nodes[k]))throw Error('missing body');
 scene.add(new T.HemisphereLight(0xfff6e9,0xe6d9cd,1.35));
 const sun=new T.DirectionalLight(0xffefd9,1.18);sun.position.set(3,4,6);scene.add(sun);
 const side=new T.DirectionalLight(0xe1edff,.59);side.position.set(6,1,1);scene.add(side);
 for(let i=-1.5;i<=1.5;i++){let lamp=new T.PointLight(0xffdfa6,.26,1.26,1.3);lamp.position.set(i*1.57,1.852,-.53);scene.add(lamp)}
 const cv=document.createElement('canvas');cv.width=cv.height=100;const ctx=cv.getContext('2d'),grad=ctx.createRadialGradient(50,50,0,50,50,50);grad.addColorStop(0,'rgba(33,22,12,.62)');grad.addColorStop(.54,'rgba(33,22,12,.35)');grad.addColorStop(1,'rgba(33,22,12,0)');ctx.fillStyle=grad;ctx.fillRect(0,0,100,100);
 const smat=new T.MeshBasicMaterial({transparent:true,depthWrite:false,map:new T.CanvasTexture(cv)});
 motion.names.slice(24,32).forEach(k=>{
   const [w,h]=k.includes('Fern')?[.28,.27]:k.includes('Orchid')?[.57,.53]:k.includes('Tent')?[.36,.14]:k.includes('Glass')?[.81,.72]:[.55,.46];
   const shadow=new T.Mesh(new T.PlaneGeometry(w,h),smat);shadow.rotation.x=-Math.PI/2;shadow.position.y=.00065;nodes[k].add(shadow)
 });
 scene.updateMatrixWorld(true);
 for(const k of ['Lever','ThumbLock','Brake','Blade00','Blade01','Blade02','Blade03','Blade04']){
   const part=scene.getObjectByName(k);scene.attach(part);nodes[k]=part;
 }
 nodes.ReturnCoil=scene.getObjectByName('ReturnCoil');
 for(const [key,w,h,x,y,spin] of [['Mug',.177,.139,0,0,0],['Fork',.202,.036,0,0,84],['Cassette',.133,.069,0,0,-14],['FixedJaw',.196,.103,-.034,-.031,41],['Bolt',.034,.029,0,0,0],['Nut',.033,.033,0,0,0]]){
  const sh=new T.Mesh(new T.PlaneGeometry(w,h),smat);
  sh.rotation.order='YXZ';sh.rotation.x=-Math.PI/2;sh.rotation.y=spin*Math.PI/180;
  sh.position.set(nodes[key].position.x+x,.96825,nodes[key].position.z-y);scene.add(sh)
 }
 window.addEventListener('resize',resize);
 let drag;
 web.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,b:e.button||e.shiftKey};web.setPointerCapture(e.pointerId)};
 web.oncontextmenu=e=>e.preventDefault();web.onpointerup=web.onpointercancel=()=>drag=null;
 web.onpointermove=e=>{
   if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;
   const v=camera.position.clone().sub(target);
   if(drag.b){
     const delta=new T.Vector3(-dx,dy,0).applyQuaternion(camera.quaternion).multiplyScalar(v.length()*1.25/web.clientHeight);
     target.add(delta);camera.position.add(delta)
   }else{
     const sp=new T.Spherical().setFromVector3(v);
     sp.theta=T.MathUtils.clamp(sp.theta-dx*.006,-1.5,1.5);sp.phi=T.MathUtils.clamp(sp.phi-dy*.006,.47,2.62);
     camera.position.copy(target).add(v.setFromSpherical(sp));camera.lookAt(target)
   }
   draw()
 };
 web.onwheel=e=>{e.preventDefault();const v=camera.position.clone().sub(target);v.setLength(T.MathUtils.clamp(v.length()*Math.exp(e.deltaY*.001),.045,8.2));camera.position.copy(target).add(v);draw()};
 document.body.dataset.ready='ok'
}

const cameras={
 Table:[[.05,1.56,.59],[-.018,.993,-.18],38], Spring:[[.244,1.255,.018],[.229,.978,-.17],28],
 Hardware:[[.432,1.05,-.048],[.392,.979,-.152],31],
 Cup:[[-.291,1.185,.019],[-.362,1.003,-.176],33],
 Rule:[[-.073,1.124,.109],[-.106,.995,-.202],31],
 Fern:[[.65,1.36,.64],[.35,1.16,-.47],35]
};
function preset(name){
 if(cameras[name]){
  const [p,t,f]=cameras[name];camera.position.fromArray(p);target.fromArray(t);camera.lookAt(target);camera.fov=f
 }else{
  const d=defs[name];camera.position.copy(d.p);camera.quaternion.copy(d.q);camera.fov=d.f;
  target.copy(d.p).add(new THREE.Vector3(0,0,-(name==='Photo_2'?4.08:5.1)).applyQuaternion(d.q))
 }
 camera.updateProjectionMatrix();resize()
}
const chosen=()=>motion.tracks[trial.value];
function stop(){playing=false;play.textContent='播放'}
function tick(){
 if(!playing)return;
 const max=+scrub.max;let t=(performance.now()-t0)*.001*motion.hz;
 if(t>frame+5){t=frame+5;t0=performance.now()-t*1000/motion.hz}
 if(t>=max){t=max;stop()}
 if(Math.floor(t)!==frame)seek(Math.floor(t));if(playing)requestAnimationFrame(tick)
}
function seek(f){
 const a=chosen();frame=f;scrub.max=a.poses.length-1;scrub.value=f;
 $('#seconds').textContent=(f/motion.hz).toFixed(2)+' s';
 if(!renderer)return;
 const poses=a.poses[f];
 poses.forEach(([x,y,z,w,i,j,k],idx)=>{
  let name=motion.names[idx];if(name==='span_5')return;
  if(name.startsWith('span_'))name='Blade0'+name.slice(-1);
  const ob=nodes[name];ob.position.set(x,z,-y);ob.quaternion.set(i,k,-j,w).normalize()
 });
 const T=THREE,t=23*Math.PI/180,seat0=new T.Vector3(-.021,0,-.0071);
 const dir=u=>new T.Vector3(-.021,0,.0071).applyAxisAngle(new T.Vector3(0,1,0),u).sub(seat0);
 const start=dir(t),end=dir(t-a.close[f]),angle=x=>Math.atan2(x.x,x.z),g=nodes.ReturnCoil;
 g.matrixAutoUpdate=false;
 g.matrix.makeTranslation(seat0.x,0,seat0.z).multiply(new T.Matrix4().makeRotationY(angle(end))).multiply(new T.Matrix4().makeScale(1,1,end.length()/start.length())).multiply(new T.Matrix4().makeRotationY(-angle(start))).multiply(new T.Matrix4().makeTranslation(-seat0.x,0,-seat0.z));g.matrixWorldNeedsUpdate=true;
 $('#readout').textContent=trial.value==='push'?'右侧蕨类位移　'+(1000*(poses[31][0]-a.poses[0][31][0])).toFixed(1)+' mm':
  trial.value==='grip'?'钳柄闭合　'+Math.max(0,a.close[f]*180/Math.PI).toFixed(1)+'°　簧长 '+(end.length()*1000).toFixed(1)+' mm':
  '下柜 09　'+(2*Math.acos(Math.min(1,poses[8][3]))*180/Math.PI).toFixed(1)+'°　·　共 24 扇';
 draw()
}
function load(){
 if(!pending)pending=new Promise((resolve,reject)=>{
   $('#load').textContent='正在读取本地三维网格…';const s=document.createElement('script');s.src='model.js';
   s.onload=()=>{try{init();resolve()}catch(e){reject(e)}};s.onerror=()=>reject(Error('asset'));document.body.appendChild(s)
 });
 return pending
}
async function enter(name){
 const id=++queue;
 try{await load()}catch(e){console.error(e);$('#load').textContent='无法加载 WebGL。请用桌面浏览器打开，或直接使用 GLB 文件。';return false}
 if(id!==queue)return false;
 web.hidden=false;art.hidden=true;$('#original').hidden=true;
 $('#caption').textContent='拖动旋转　·　滚轮缩放　·　右键拖动平移';
 $('#load').textContent='实时光照。使用视角按钮可重置相机。';$('#label').textContent='3D　/　物理轨迹回放';
 if(name){preset(name);mark(views.find(x=>x.dataset.cam===name))}
 resize();seek(frame);return true
}

function trialCam(){return {push:'Fern',doors:'Photo_2',grip:'Spring'}[trial.value]}
gallery.forEach(b=>b.onclick=()=>{
 ++queue;stop();mark(b);web.hidden=true;art.hidden=false;art.src=b.dataset.img+'.png';art.alt=b.textContent;
 $('#original').hidden=false;$('#original').href=art.getAttribute('src');$('#label').textContent='CYCLES　/　'+b.textContent;
 $('#caption').textContent='同一场景的离线渲染。选择三维视角可自由缩放、旋转。';
 $('#load').textContent='选择视角进入三维，拖动旋转、滚轮缩放。'
});
views.forEach(b=>b.onclick=()=>{stop();enter(b.dataset.cam)});
trial.onchange=()=>{stop();frame=0;enter(trialCam())};
play.onclick=async()=>{
 if(playing){stop();return}
 if(web.hidden && !await enter(trialCam()))return;
 if(frame>=+scrub.max)seek(0);t0=performance.now()-frame*1000/motion.hz;playing=true;play.textContent='暂停';requestAnimationFrame(tick)
};
scrub.oninput=async()=>{stop();frame=+scrub.value;if(web.hidden)await enter(trialCam());else seek(frame)};
$('#restore').onclick=()=>{stop();frame=0;enter(trialCam())};
