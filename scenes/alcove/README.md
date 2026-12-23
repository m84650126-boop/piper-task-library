# 木饰面陈列区 | 双照片三维仿真

![第二机位渲染](photo2.png)

[32 个独立资产](assets/README.md) · [开柜效果](opened.png) · [MuJoCo 画面](physical.png) · [参数和验证](simulation.json)

此分支发布可独立运行的环境与资产，版本为 1.0.0。使用下列命令获取完整目录，进入场景后可直接双击 index.html 离线查看。GitHub 的文件预览不会执行三维网页。

```shell
git clone --depth 1 --branch alcove-simulation https://github.com/m84650126-boop/piper-task-library.git
cd piper-task-library/scenes/alcove
python -m pip install -r requirements.txt
python run.py --check
python run.py
```

网页回放和 MuJoCo 实时交互共用同一套资产坐标。整个目录随项目复制，单独下载 simulation.xml 会缺少 mesh 资源。

## 快速使用

- 解压并保留目录结构。双击 `index.html`，选“进入三维”可旋转和缩放，右键拖动可平移。页面支持本地离线使用。点击“播放”或拖动时间轴查看 MuJoCo 预先计算的动作。页面下方可查看两组相机渲染。
- 在装好依赖的 Windows 电脑上可双击 `Open_MuJoCo.cmd`。启动器调用 PATH 中的 Python。或在此目录运行 `python run.py`，使用原生求解器实时交互。Esc 退出。MuJoCo 控制面板的 Control 栏可以调节每个门的目标角度，单位为弧度。执行自动动作期间脚本会持续更新有关的驱动目标。
- 在 Blender 中打开 `counter.blend` 可分别编辑部件、材质和灯光。所有外部材质图已打包。活动相机为 Photo_2。渲染用 Cycles，在无兼容 GPU 的电脑上可切换到 CPU。另提供 `counter.glb` 供通用三维软件导入。
- `simulation.xml` 与 `mesh/` 一起使用，包含全部精细可视网格和独立碰撞体。可用 `python -m mujoco.viewer --mjcf=simulation.xml` 直接打开标准查看器。标准查看器没有本项目的脚本快捷键。`contact.xml` 是无需其他文件的轻量求解场景。两者都有 24 个位置驱动器和 8 个带自由关节的台面刚体。共 72 个速度自由度。
- 两张实拍原片保留在本地。公开版包含建模使用的木纹、石纹和标贴等局部纹理以及三维渲染。

### run.py 键盘操作

| 主键盘数字 | 动作 |
| --- | --- |
| 0 | 重置物体和关节状态 |
| 1 | 打开并闭合上柜 03、04 和下柜 09、10 |
| 2 | 驱动全部 24 扇柜门 |
| 3 / 4 | 向右 / 向左推右侧蕨类 |
| 5 / 6 | 切换两张照片对应的相机 |
| 7 | 切到自由相机 |

每次选择 1–4 会先复位。可在仿真器中用鼠标对物体施加扰动。三维网页使用 GLB 的顶层节点重放世界姿态，完整的物理计算在 MuJoCo 中运行。Blender 和 GLB 用于编辑与展示，关节、接触、惯性和驱动配置在 MJCF 中。

## 还原了什么

场景以柜门正面中线处地面为原点，朝右为 +X，向背板为 +Y，向上为 +Z。Blender 与 MuJoCo 采用米、千克、秒，GLB 使用标准 Y 向上。对应坐标为 (x, z, −y)。门板原点位于各自转轴，台面物体原点在各自底部附近。

| 对象 | 直接可见部分 | 建模或动力学假设 |
| --- | --- | --- |
| 建筑 | 柜体、墙面、吊顶分块、轨道灯、灯带、喷淋、地面、边框 | 视野外的延伸、吊顶截面及进深、墙后空间不确定，模型仅覆盖这个陈列区 |
| 柜体 | 上下各 12 格木纹门面、白色台面、插座、踢脚 | 为每格补全开门结构、内部层板和交替的竖轴铰链，限位 86°。真实门数、开向、限位、内部结构及开启方式待确认 |
| 四盆植物 | 高低两组蝴蝶兰、两盆蕨类、盆器和托盘 | 程序化三维枝叶及花瓣，花序近似。花、叶与盆整体运动，以盆体近似碰撞，不求解叶片变形或碰撞 |
| 两张桌牌 | 折板、正面印刷 | 刚性包围盒，不能折叠 |
| 黄色设备 | 圆角外壳、两列共十二个槽位、标贴和指示灯 | 整机刚体，槽位没有取出功能 |
| 黑色展示柜 | 玻璃、立柱、金属层架、顶盖、脚垫 | 整机刚体，正面玻璃不独立开启，无制冷、电气或线缆动力学 |

### 照片与尺度

在两张 8064×6048 图像上，以 3669 像素宽度标注门缝和台面、踢脚与后缘等结构。部分边线按端点插值得到，近景右端的一处门缝稍超画幅，属于外推约束。两个插座组提供跨机位约束。采用中心主点、方形像素、无畸变的针孔模型，带尺度与高度先验进行稳健最小二乘拟合。两个机位方向很接近，纵深、焦距与绝对尺度容易相互补偿。

- 单格节距假定 0.56 m，12 格跨度约 6.72 m。台面高度 0.968 m，台面深度约 0.834 m，吊柜下沿约 1.945 m。尺寸均为估算。若获得实际净宽，可先按实测宽度除以 6.72 的系数整体调整，并重新检查台高、台深、质量和惯性。
- 107 项结构拟合的重投影误差中位数为 3.32 px。两机位分别为 3.25 px 和 3.34 px。坐标基准为宽 3669 px 的标注图。原图和 Cycles 机位图统一采样至 1160×870，全画面 RGB 平均绝对误差分别为 24.00 和 26.70，通道量程 0–255。两张均参与建模，无独立留出照片。这些数值不能证明真实三维误差、隐蔽结构或其他机位的精度。
- 木纹来自 6 处独立面板样本，石纹、桌牌和设备标贴来自局部材料区域。木纹与石纹去除低频亮度变化后随模型表面铺设。其余结构独立建模，照明、基色、粗糙度等根据外观调节。反射、叶片、地面纹理和阴影与照片仍有差异。网页及 MuJoCo 使用较简化光照，渲染对照以 Cycles 图为准。
- 早期横梁过低，开门测试部分门在约 44° 处受阻。将未标定的横梁及底饰上移 56 mm，保留两者碰撞，并再次渲染验证。此项是消除模型干涉的结构推断。

### 物理测试

在 MuJoCo 3.17.0 中使用 implicitfast、重力 9.81 m/s²、椭圆摩擦锥，分别用 240 Hz 和 480 Hz 各跑 5 组、每组 4 秒。每秒记录 30 帧。下表取 480 Hz。

| 测试 | 结果 |
| --- | --- |
| 静置 | 八个台面物体最大位移 0.213 mm。初始接触穿入 0，步进期间最大接触穿入 0.134 mm 以内 |
| 四门联动 | 峰值约 67.96°，1.80 s 状态记录在 states.json，同时用于 opened.png |
| 全部柜门 | 每个铰链均达到 67.95° 以上，最后采样时最大残余角约 0.102° |
| 右推 / 左推 | 0.50 至 0.70 s 给 Fern_east 施加 ±7.65 N，沿 X 位移 +61.565 / −61.641 mm |
| 两个步长 | 五组末帧的位置差最大 0.373 mm，角差最大约 0.276°。仅比较末态，不代表全程收敛 |
| 精细模型复算 | 同步长下对每个动作的 120 帧、32 个运动体逐一对照，位置相同，姿态差小于 0.00001° |

所有质量、惯性、摩擦和阻尼均为工程假设。上门 7.05 kg、下门 6.55 kg、两盆蕨类各 1.12 kg、兰花分别 4.6 / 3.45 kg、桌牌各 0.033 kg、黄色设备 6.8 kg、黑色展示柜 22 kg。滑动摩擦系数统一使用 0.48，门轴黏性阻尼 1.9 N·m·s/rad，干摩擦矩 0.045 N·m。铰链驱动仅供仿真操纵。碰撞代理覆盖主要承重与运动结构，装饰和薄小零件并非逐面碰撞。未验证真实承载、接触参数、驱动功率或机器人可达性。实物操作前应补测实际宽、高、深、机构开向和限位、目标物质量、台面滑动及启闭力矩。

## 复现

运行环境为 Python 3.12、MuJoCo 3.17.0、NumPy 2.5.4、SciPy 1.18.1、OpenCV 5.0.0，建模与渲染用 Blender 5.1.1。需要重新生成时建议在副本目录操作，生成命令会覆盖同名派生文件。先在解压后的 alcove 目录执行以下命令。

```powershell
python -m pip install -r requirements.txt
python run.py --check
python run.py --render
python run.py
```

只需轻量模型可执行 `python run.py --proxy`。主要建模步骤如下，Blender 需在 PATH 中。已提供全部贴图与相机数据。仅在另备两张原图时才可重新提取材料及计算照片差异。

```powershell
python src/calibrate.py
blender -b --factory-startup --python-exit-code 17 -P src/studio.py -- model
Copy-Item out/scene.json,out/counter.glb,out/counter.blend -Destination . -Force
python src/physics.py
python src/visual.py
python run.py --check --render
blender -b --factory-startup --python-exit-code 17 -P src/studio.py -- beauty
blender -b --factory-startup --python-exit-code 17 -P src/studio.py -- motion
Copy-Item out/*.png -Destination . -Force
python src/export_parts.py
python src/verify_parts.py
```

- `scene.json` 保存共享坐标、碰撞代理和运动类型。可直接修改质量，再执行 physics.py、visual.py 和 run.py --check。结构几何变化应从 studio.py 开始更新。改动求解器时应让 run.py 中的测试驱动保持同步。
- `calibration.json`、`surface_sources.json`、`comparison.json` 记录相机、纹理来源及本次拟合指标。`simulation.json`、`verification.json`、`motion.npz` 保存数值验证结果和姿态序列。轨迹中的一行依次是 x、y、z、qw、qx、qy、qz，物体顺序见 simulation.json 的 roles。
- `model.js` 是内嵌 GLB 的离线读取版本。`motion.js` 存储 480 Hz 求解后以 30 Hz 导出的序列。`vendor/` 含 Three.js 及 MIT 许可证。网页文字及拟合指标为本次交付的记录，更改几何或参数后需重新对照。


## 来源与许可

本场景依据项目所有者提供的两张照片建模。植物、建筑、柜门和陈列物由参数化脚本生成。渲染和仿真验证记录随场景提供。未包含机器人模型、第三方 EGO 视频或实拍原片。本仓库的[许可说明](../../LICENSE_STATUS.md)适用于此项目。Three.js 的许可见 [vendor/LICENSE](vendor/LICENSE)。
