'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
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
 camera=new T.PerspectiveCamera(56,4/3,.012,55);target=new T.Vector3();scene=new T.Scene();scene.background=new T.Color(0xd4dfdf);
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
 const mats=g.materials.map(m=>{
   const p=m.pbrMetallicRoughness||{},glass=m.name==='glass',co=p.baseColorFactor||[1,1,1,1];
   const opts={color:new T.Color(...co.slice(0,3)),metalness:Math.min(.48,p.metallicFactor??1),roughness:p.roughnessFactor??1,side:T.DoubleSide,transparent:glass,opacity:glass?.20:1,depthWrite:!glass};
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
 if(!motion.names.every(k=>nodes[k]))throw Error('missing body');
 scene.add(new T.HemisphereLight(0xfff6e9,0xe6d9cd,1.35));
 const sun=new T.DirectionalLight(0xffefd9,1.18);sun.position.set(3,4,6);scene.add(sun);
 const side=new T.DirectionalLight(0xe1edff,.59);side.position.set(6,1,1);scene.add(side);
 for(let i=-1.5;i<=1.5;i++){let lamp=new T.PointLight(0xffdfa6,.26,1.26,1.3);lamp.position.set(i*1.57,1.852,-.53);scene.add(lamp)}
 const cv=document.createElement('canvas');cv.width=cv.height=100;const ctx=cv.getContext('2d'),grad=ctx.createRadialGradient(50,50,0,50,50,50);grad.addColorStop(0,'rgba(33,22,12,.62)');grad.addColorStop(.54,'rgba(33,22,12,.35)');grad.addColorStop(1,'rgba(33,22,12,0)');ctx.fillStyle=grad;ctx.fillRect(0,0,100,100);
 const smat=new T.MeshBasicMaterial({transparent:true,depthWrite:false,map:new T.CanvasTexture(cv)});
 motion.names.slice(24).forEach(k=>{
   const [w,h]=k.includes('Fern')?[.28,.27]:k.includes('Orchid')?[.57,.53]:k.includes('Tent')?[.36,.14]:k.includes('Glass')?[.81,.72]:[.55,.46];
   const shadow=new T.Mesh(new T.PlaneGeometry(w,h),smat);shadow.rotation.x=-Math.PI/2;shadow.position.y=.00065;nodes[k].add(shadow)
 });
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
 web.onwheel=e=>{e.preventDefault();const v=camera.position.clone().sub(target);v.setLength(T.MathUtils.clamp(v.length()*Math.exp(e.deltaY*.001),.23,8.2));camera.position.copy(target).add(v);draw()};
 document.body.dataset.ready='ok'
}
function preset(name){
 if(name==='Fern'){camera.position.set(.65,1.36,.64);target.set(.35,1.16,-.47);camera.lookAt(target);camera.fov=35}
 else{
   const d=defs[name];camera.position.copy(d.p);camera.quaternion.copy(d.q);camera.fov=d.f;
   target.copy(d.p).add(new THREE.Vector3(0,0,-({Photo_2:4.08,Oblique:5.1,Bloom:1.36,Detail:2.09}[name]||4)).applyQuaternion(d.q))
 }
 camera.updateProjectionMatrix();resize()
}
function stop(){playing=false;play.textContent='播放'}
function tick(){
 if(!playing)return;
 let t=Math.min((performance.now()-t0)*.03,frame+5);if(t===frame+5)t0=performance.now()-t/.03;
 if(t>=119){t=119;stop()}
 if(Math.floor(t)!==frame)seek(Math.floor(t));if(playing)requestAnimationFrame(tick)
}
function seek(f){
 frame=f;scrub.value=f;$('#seconds').textContent=(f/30).toFixed(2)+' s';
 if(!renderer)return;
 const a=motion.tracks[trial.value],poses=a[f];
 poses.forEach(([x,y,z,w,i,j,k],idx)=>{const ob=nodes[motion.names[idx]];ob.position.set(x,z,-y);ob.quaternion.set(i,k,-j,w).normalize()});
 const dx=1000*(poses[31][0]-a[0][31][0]);
 const angle=2*Math.acos(Math.min(1,poses[8][3]))*180/Math.PI;
 $('#readout').textContent=trial.value.startsWith('p')?'右侧蕨类水平位移　'+dx.toFixed(1)+' mm':trial.value==='rest480'?'静置测试，所有位置由重力及接触求解。':'下柜 09　'+angle.toFixed(1)+'°　·　轨迹采样 '+(f+1)+' / 120';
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
function trialCam(){return trial.value.startsWith('p')?'Fern':trial.value==='open480'?'Oblique':'Photo_2'}
gallery.forEach(b=>b.onclick=()=>{
 ++queue;stop();mark(b);web.hidden=true;art.hidden=false;art.src=b.dataset.img+'.png';art.alt=b.textContent;
 $('#original').hidden=false;$('#original').href=art.getAttribute('src');$('#label').textContent='CYCLES　/　'+b.textContent;
 $('#caption').textContent=b.dataset.img==='opened'?'MuJoCo 求解 1.80 秒后的状态，四扇柜门打开。':'同一三维场景的离线渲染。点击“进入三维”查看其他角度。'
});
views.forEach(b=>b.onclick=()=>{stop();enter(b.dataset.cam)});
trial.onchange=()=>{stop();frame=0;enter(trialCam())};
play.onclick=async()=>{
 if(playing){stop();return}
 if(web.hidden && !await enter(trialCam()))return;
 if(frame>=119)seek(0);t0=performance.now()-frame/.03;playing=true;play.textContent='暂停';requestAnimationFrame(tick)
};
scrub.oninput=async()=>{stop();frame=+scrub.value;if(web.hidden)await enter(trialCam());else seek(frame)};
$('#restore').onclick=()=>{stop();frame=0;enter(trialCam())};
