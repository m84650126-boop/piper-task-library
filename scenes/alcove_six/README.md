# 木饰面陈列区 · 六件资产装配版

![台面实景渲染](table.png)

[下载独立运行包](https://github.com/m84650126-boop/piper-task-library/raw/refs/heads/alcove-simulation/scenes/alcove_six.zip) · [六件单体文件](../handled5_v3/README.md) · [环境全景](wide.png) · [工具近景](tools.png) · [螺纹近景](hardware.png) · [仿真记录](check.json)

下载独立运行包后解压，打开 alcove_six/index.html 查看三维场景。GitHub 的代码页面不会运行网页。若要重新装配，请克隆本分支，保留 scenes 下的三个目录。

~~~sh
git clone --depth 1 --branch alcove-simulation https://github.com/m84650126-boop/piper-task-library.git
cd piper-task-library/scenes/alcove_six
python -m pip install -r requirements.txt
python run.py --check
python run.py
~~~


本目录可以独立运行。原版 alcove 与 handled5_v3 保持不变，全部资产沿用原模型的米制尺寸。主视图来自同一仿真场景重力沉降 0.5 秒后的位姿。

## 查看与交互

- 解压后打开 index.html。可看四张 Cycles 渲染、六个三维视角，或播放剥线钳、全部柜门、右侧蕨类的求解轨迹。可用鼠标旋转、缩放、平移。网页为离线回放。
- Windows 中先安装 Python 和依赖，再双击 Open_MuJoCo.cmd 或运行 `python run.py`，在实时求解器中自由操作。其他电脑推荐 Python 3.12，运行 `python -m pip install -r requirements.txt`。模型依赖 mesh 目录。
- 数字 0 复位，1 开合全部柜门，2 握紧和松开剥线钳，3 推动右侧蕨类。数字 4 至 7 切换台面、全景、螺纹件和钳子相机，8 进入自由相机。自动演示从复位状态开始。可使用 MuJoCo 的 Control 面板修改分立的驱动目标。双击选中物体后按住 Ctrl 并用鼠标右键拖动可施加扰动力。
- counter.blend 可编辑完整场景，新增物品在 09 | Handled objects 集合内，14 张纹理已打包。counter.glb 含完整场景。six.glb 只含六件资产，保留世界坐标。GLB 和 Blender 为外观与层级，动力学使用 MuJoCo XML。

## 物理版本

- simulation.xml 为默认场景。卷尺在 0.10 m 展长下有五段柔性碰撞几何与双轴弯曲，自由外壳、独立滑钮和侧键。展长固定，拨动滑钮不会改变该版本的展长。
- `python run.py --reel` 运行 reel.xml，同一摆位，尺带初始收起。沿用卷筒联动、独立拇指锁和侧制动以及 pull_N 拉力输入。此版本为直线导向，未沿全长做分段柔性碰撞。两种表示不能同时运行，未将 V3 动态重分段台架嵌入陈列区。
- 两个版本都保留压簧和握力输入 grip_force_N。螺栓头朝下、螺杆朝上，螺母平放，两个独立自由体保留内外牙接触几何。未设置同轴夹具，也没有自动装配动作。
- 主场景六个自由根节点从左至右为 Mug、Fork、Cassette、FixedJaw、Bolt、Nut。另有原场景八个可移动物体和 24 扇独立铰链柜门。全部物体使用同一个重力和接触世界，物体没有粘在台面上。

## 检查与可复现性

台面几何名 Counter_run_7，局部坐标使用米和 +Z 向上，台面高度约 0.9681 m。原照片环境尺度和新物品摆位为估计与设计值。装配时匹配了钳柄包胶的碰撞半厚度，保留各模型原始质量和惯量。质量、摩擦、接触与弹簧参数均未经实物标定。柔性装饰腕带、植物叶片等外观细节无独立柔性求解。

1. `python run.py --check` 在主场景重跑 4 秒开关柜门、2 秒钳柄施力与释放、2 秒推动蕨类和六次单体抬升测试，更新 check.json、settled.json 和 motion.js。`python run.py --check --reel` 检查收放版的静置和抬升，生成 reel_check.json。
2. 两个场景均用 CPU MuJoCo 3.17.0、implicitfast、0.25 ms 物理步长和确定性初态。网页每秒保存 40 次姿态。检查初始无重叠、静置后六个根物体均接触台面、0.5 秒后静置漂移小于 1 mm、世界峰值接触重叠小于 1 mm。每次由 0.5 秒姿态静止开始，对一个物体根部质心施加两倍总重力大小的向上力 40 ms，要求抬升超过 2 mm 且其余五件位移均小于 1 mm。该试验验证独立运动。柜门开合目标 68°，验收同时至少 65°、关门残差小于 0.5°。以上为场景装配回归阈值。
3. 检查结论只覆盖本次摆位与受控扰动，未验证机器人抓取、螺纹旋合或实物迁移。原始输入散列和初始位置见 placement.json。SHA256SUMS.txt 记录分发时文件。
4. 运行和浏览不依赖原工程。若要从原资产重新构建，需将 alcove、handled5_v3 与本目录并列。依次运行 `python assemble.py`、上述两条检查、`python merge_glb.py`、`python web.py`。用 Blender 5.1.2 运行 `blender -b ../alcove/counter.blend --python studio.py -- all` 生成可编辑场景与四张渲染图。重新构建会覆盖当前目录同名产物。

