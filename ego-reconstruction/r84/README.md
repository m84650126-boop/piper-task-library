# EGO R8.4 · 多视角空间几何、三维高斯和逆向着色

[实验与局限](EXPERIMENT.md) · [独立盲审流程](REVIEW.md) · [量表](code/rubric.md) · [物理与视觉阈值](code/policy.json)

R8 保留原状。带有既有装配的输入沿用 [R8.3](../r83/README.md) 第一轮物理体与 Blender 工程作为只读参照。新增数据只需带标定的 EgoDex 视频或 Project Aria Gen1 的 VRS 和 MPS 位姿。两条数据接入路径均输出米制相机与多视角观测，随后共用优化器。未标定视频、动态实例重建和自动形成闭合房间碰撞体尚未实现。

## 运行方式

使用独立的 Linux 工作目录，复制整个 r84 文件夹并在其内部运行。训练端使用 Python 3.10、CUDA、PyTorch 2.6.0+cu124、gsplat 1.5.3、Ninja、开发头和 nvcc。先安装匹配驱动的 PyTorch，再安装 requirements.txt。若不同 SDK 的依赖版本有冲突，可将 Project Aria 工具单独安装到额外路径。只有导入旧装配才需要 Blender 5.1.1 Cycles OptiX 与独立物理解释器。物理端使用 Python 3.13、Newton 1.6.1、warp-lang 1.20.0、usd-core 26.11、newton-usd-schemas 0.9.0、NumPy 和 SciPy。

```bash
export PYTHONPATH="$PWD/code"
export BLENDER=/path/to/blender
export SIM_PY=/path/to/physics/python
export SIM_DIR=/path/to/physics/site-packages
python3 -B tests.py
```

创建私有的 cases.json。下面是两个可独立运行的接入示例，保留有授权数据的行即可。EgoDex 同名 hdf5 含 transforms/camera、camera/intrinsic 及手部变换。VRS 用与设备时间对齐的 closed_loop_trajectory.csv。输入影像和真实资产不随仓库发布。

```json
{
  "U":{"source":"egodex","file":"input/recording.mp4"},
  "V":{"source":"aria","file":"input/session.vrs","trajectory":"input/closed_loop_trajectory.csv"}
}
```

可选的旧工程行形如 `"W":{"source":"registered","prev":"../previous/runs/W","record":"../calibrated/record"}`。prev 下需要 R8.3 的 split、seed/registration、private、alignment、surfaces、dev、anchor 和 r1 封存文件，record/evidence 下需要 record_cal.json。旧工程内的链接须仍指向对应依赖。程序验证指纹并为固定相机重渲染基准。运行需要 GNU sha256sum 和符号链接支持。

```bash
python3 -B run.py setup
python3 -B run.py start
# Collect the first independent review, see REVIEW.md
python3 -B run.py next 1
# Collect the second review. Choose a paired third run
python3 -B run.py repair
# Collect the paired third review
python3 -B run.py finish-pair
python3 -B run.py diagnose 1 2 3
```

单候选路线在第二轮评审后改用 `python3 run.py next 2`，第三轮后运行 `python3 run.py next 3`。保留每一轮的结果，不要在上次结果上原地重跑。首轮使用 decisions.json 的初始问题列表。后两轮由本次的新盲审驱动。文件另含历史匿名问题向量，便于检查 policy 的响应。原实验在首轮看到严重失真后加入第三轮配对分支，独立冻结 detail.py 和 paired.py。主路径三轮参数规则不变。

## 证据与复现边界

- code/depth.py 对注册输入用已有双目点和训练位姿。其余输入在标定位姿上进行 96 层逆深度扫描。code/space.py 交叉检查深度、颜色、手部遮挡，合并体素，过滤跨深度边界的三角面，从全场景点中拟合最多 12 组平面。没有对不可见区域虚构墙体。
- code/light.py 在训练掩码内联合拟合三维高斯、固有色、粗糙度、镜面强度、环境照明、方向高光和曝光。照明采用近似线性色域着色，重投影损失在显示色域计算。code/predict.py 从世界坐标渲染，有既有装配时保护运动体。code/detail.py 使用训练相机深度邻域和跨相机颜色一致性生成独立定向外观层，带有烘焙光照，不能把它当作重新辨识的 BRDF 或碰撞面。
- 空间网格为 space.ply，优化变量为 radiance.npz，几何约束为 geometry.npz。相机采用右、下、前三轴的光学坐标，T 是相机到世界。可单独运行 `python3 render.py runs/U/r1 runs/U/split.json output.png --key left_0` 查看纯高斯透明渲染，或传入包含 wh、T、K 的新 JSON。支持 --flat 和 --flip。旧装配混合及附加层的精确复现需原私有工作区。
- 完整物理门需要可交互几何、可追溯材料和独立实测。旧装配运行 Newton 回归，无装配输入只评价视觉几何。缺证一律阻断。训练子集上的开发值只用于回退，不能替代留出集。级别与光照没有实测真值。外观层不参与自动晋级。
- GPU 原子操作、驱动和独立评审可能造成差异。公开包可运行算法与合成回归测试，不含独立模型调用服务。每轮调用新评审者由宿主完成，本地脚本负责验证反馈和执行下一轮。
