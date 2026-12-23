from pathlib import Path
D=Path(__file__).resolve().parent;A=D.parent/'alcove'
raw=(A/'viewer.js').read_text('utf8')
v=raw[:raw.index('function preset(name)')]
v=v.replace('motion.names.every(k=>nodes[k])','motion.names.slice(0,38).every(k=>nodes[k])').replace('motion.names.slice(24)','motion.names.slice(24,32)').replace('.012,55','.001,55').replace('.23,8.2','.045,8.2')
v=v.replace("const opts={color:", "const part=m.name.includes(' / ');const opts={color:").replace('Math.min(.48,p.metallicFactor??1)','Math.min(part?.91:.48,p.metallicFactor??1)').replace('   if(p.baseColorTexture)', '''   if(part){opts.envMap=studio;opts.envMapIntensity=.72}
   if(p.baseColorTexture)''')
v=v.replace(' const mats=g.materials', ''' const w=256,h=128,dat=new Float32Array(w*h*4);
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){let k=.07+.35*y/h;
   if(y>80&&y<100)k+=1.1;if((x%65)<8&&y>41&&y<105)k+=1.75;
   dat.set([k*1.025,k,k*.95,1],(y*w+x)*4)}
 const em=new T.DataTexture(dat,w,h,T.RGBAFormat,T.FloatType);em.mapping=T.EquirectangularReflectionMapping;em.needsUpdate=true;
 const pm=new T.PMREMGenerator(renderer),studio=pm.fromEquirectangular(em).texture;pm.dispose();em.dispose();
 const mats=g.materials''')
v=v.replace(" window.addEventListener('resize',resize);", """ scene.updateMatrixWorld(true);
 for(const k of ['Lever','ThumbLock','Brake','Blade00','Blade01','Blade02','Blade03','Blade04']){
   const part=scene.getObjectByName(k);scene.attach(part);nodes[k]=part;
 }
 nodes.ReturnCoil=scene.getObjectByName('ReturnCoil');
 for(const [key,w,h,x,y,spin] of [['Mug',.177,.139,0,0,0],['Fork',.202,.036,0,0,84],['Cassette',.133,.069,0,0,-14],['FixedJaw',.196,.103,-.034,-.031,41],['Bolt',.034,.029,0,0,0],['Nut',.033,.033,0,0,0]]){
  const sh=new T.Mesh(new T.PlaneGeometry(w,h),smat);
  sh.rotation.order='YXZ';sh.rotation.x=-Math.PI/2;sh.rotation.y=spin*Math.PI/180;
  sh.position.set(nodes[key].position.x+x,.96825,nodes[key].position.z-y);scene.add(sh)
 }
 window.addEventListener('resize',resize);""")
v+=r"""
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
"""
v+=raw[raw.index('function load()'):raw.index('function trialCam()')]
v+=r"""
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
"""
(D/'viewer.js').write_text(v,'utf8')
html=(A/'index.html').read_text('utf8').split('</style>')[0].replace('木饰面陈列区 · 三维仿真','木饰面陈列区 · 六件台面资产')
html+=r"""
#stage{aspect-ratio:5/3;background:#e4e1d9}
#stage img{background:#282a25}
.grid{grid-template-columns:minmax(0,1fr) 284px;gap:24px}
main,header,footer{max-width:1500px}
header{height:62px}.intro{margin-bottom:15px}.intro p{margin-bottom:5px}
h1{font-size:clamp(26px,3vw,42px);margin:15px 0 4px}
.block{padding:12px 0}h3{margin-bottom:8px;font-size:16px}.choices button,select{padding:6px 8px}
details{margin:14px 0}code{font-size:.92em}
@media(max-width:800px){.grid{grid-template-columns:1fr}header{height:auto}#stage{aspect-ratio:1.42}.dim{margin-bottom:3px}.choices{grid-template-columns:repeat(2,1fr)!important}}
</style></head>
<body><header><b>空间重建　/　台面装配</b><nav><a href="#sim">三维场景</a><a href="#check">接触检查</a><a href="#assets">模型文件</a></nav></header>
<main><div class="bar intro"><div><h1>木饰面陈列区</h1><p>杯子、餐叉、卷尺、剥线钳、螺栓和螺母　·　由左至右摆放</p></div>
<div class="dim"><span><b>6</b>件新增资产</span><span><b>14</b>个可移动物体</span><span><b>24</b>扇柜门</span></div></div>
<div class="grid" id="sim">
<figure><div id="stage"><img id="art" src="table.png" alt="台面六件资产近景"><canvas id="web" hidden></canvas><div id="label">CYCLES　/　台面近景</div></div>
<figcaption><span id="caption">同一场景的离线渲染。选择三维视角可自由缩放、旋转。</span><a id="original" href="table.png" target="_blank">查看大图 ↗</a></figcaption></figure>
<aside><div class="block"><h3>场景渲染</h3><div class="choices" id="gallery"><button data-img="table" class="on">台面近景</button><button data-img="wide">陈列区全景</button><button data-img="tools">工具细节</button><button data-img="hardware">螺纹细节</button></div></div>
<div class="block"><h3>三维视角</h3><div class="choices" id="views"><button data-cam="Table">六件资产</button><button data-cam="Photo_2">整体空间</button><button data-cam="Cup">杯子与餐叉</button><button data-cam="Rule">卷尺</button><button data-cam="Spring">剥线钳</button><button data-cam="Hardware">螺栓与螺母</button></div>
<p id="load">选择视角进入三维，拖动旋转、滚轮缩放。</p></div>
<div class="block"><div class="bar"><h3>物理回放</h3><small>MuJoCo · 40 Hz</small></div>
<select id="trial" aria-label="选择仿真"><option value="grip">剥线钳 · 施力与释放</option><option value="doors">24 扇柜门 · 开合</option><option value="push">右侧蕨类 · 水平推移</option></select>
<div class="controls"><button class="main" id="play">播放</button><button id="restore">复位</button><output id="seconds">0.00 s</output></div>
<input id="scrub" aria-label="拖动仿真时间" type="range" value="0" min="0" max="80"><p id="readout">播放或拖动时间轴查看仿真结果。</p></div></aside></div>
<section id="check"><small>01　/　CONTACT</small><h2>台面与交互</h2><div class="three">
<article><h3>六件独立资产</h3><p>每件都有独立的自由关节。六件均与同一石英台面接触，可单独施力抬起。螺栓头朝下，与螺母分开放置。</p></article>
<article><h3>保留原有交互</h3><p>保留八件原有陈设。全部 24 扇柜门可开合，柜门测试中没有接触新增资产。剥线钳保留压簧与双柄运动。</p></article>
<article><h3>卷尺与参数</h3><p>主场景的柔性尺带固定展长 10 cm。另有可收放版本，采用直线导向。质量、摩擦、弹簧等参数仍为仿真假设。</p></article></div></section>
<section id="assets"><small>02　/　FILES</small><h2>模型与仿真文件</h2><div class="downloads">
<a class="download" href="counter.blend">可编辑场景与灯光 <small>BLENDER ↗</small></a>
<a class="download" href="counter.glb">完整三维场景 <small>GLB ↗</small></a>
<a class="download" href="simulation.xml">柔性尺带场景 <small>MJCF ↗</small></a>
<a class="download" href="reel.xml">可收放卷尺场景 <small>MJCF ↗</small></a>
<a class="download" href="README.md">运行与操作说明 <small>README ↗</small></a>
<a class="download" href="check.json">仿真检查记录 <small>JSON ↗</small></a></div>
<p>网页展示三维视角和预先求解的轨迹。实时操作请保留整个目录，双击 <code>Open_MuJoCo.cmd</code>。控制方式见使用说明。</p></section></main>
<footer>木饰面陈列区　·　六件资产装配版<span>+Z 向上　/　米制估计</span></footer>
<script src="vendor/three.min.js"></script><script src="motion.js"></script><script src="viewer.js"></script></body></html>
"""
(D/'index.html').write_text(html,'utf8')

