# EGO Reconstruction 开发交接版

**[从这里接手 R6、R11、R26 与 R27](handoff/README.md)** · [首轮任务提示词](handoff/TAKEOVER.md) · [研发复盘](handoff/retrospective/EGO_Reconstruction_R27_Review.md) · [验证记录](handoff/TESTED.md)

这条独立分支汇集可复用实现、历史案例、复现入口和已知失败。仅限研究仿真，真实双门尚未放行。以下保留各版原说明。

# EGO Reconstruction Agent R27

[多视角重建与双臂接触验证](r27/README.md) · [三轮验证结果](r27/VALIDATION.md)

入口为 `r27/workflow.py`。独立表面与光照模块、连续视频运动分析、固定双臂开合、反事实复算和匿名盲审已串联。真实接触与完整视觉验收尚未通过。R26 代码保持原样。

# EGO Reconstruction Agent R26

[笔记本重建与双 PiPER 运行手册](r26/README.md) · [本次验证摘要](r26/VALIDATION.md)

新入口是 `r26/run.py`。本分支把首帧几何、固定双臂、接触求解、反事实与 Blender 回放绑定到同一版本。只提供研究验证，双门尚未放行。历史 R25 入口和安装说明保留如下。

# EGO Reconstruction Agent R25

本分支提供原视频解码、相机与表面恢复、可分离网格、三维资产直渲、匿名评审交换、物理辨识与阻断检查。[R25 使用手册](VIDEO.md) 介绍新的视频入口和能力边界。[实验记录](VALIDATION.md) 提供去标识化结果。R24 基线保留在独立分支。

完成下方安装后运行 `python synthetic_video.py "$RUN/stereo"`，从两路合成视频开始验证整个渲染链。真实输入请遵循各自授权。

本目录在独立分支上运行。它接受两类输入。已有项目可提交打包的 Blender 终版场景和已配准相机。新项目也可提交带位姿、米制深度、实例标签的 RGB-D 关键帧，生成可分离的物体网格。视觉和几何验收共用同一个终版文件、相机清单和 Cycles 输出。物理标定通过同一文件的 SHA-256 绑定到目标版本。

公开仓库只带源码、规则、公开数据索引和合成回归测试。真实场景、授权视频、测量记录、评审密钥与结果均由使用方保管。默认无网络调用。独立评审员通过匿名文件交换结果，不依赖指定模型接口。程序不能证明评审员身份或传感器真伪。请分离采集、建模和验收权限。

## 在新服务器开始

建议使用 Python 3.12 和 Blender 5.1.1。下面以 Linux shell 为例。将已安装的 Blender 加入 PATH，或设置 BLENDER 为可执行文件的绝对路径。若独立 Python 已安装 bpy，可设置 EGO_BPY_PYTHON 和可选的 EGO_BPY_PATH。不要将两个 Python 环境的 site-packages 混用。默认使用 CPU。

```bash
git clone --branch ego-r25 --single-branch https://github.com/m84650126-boop/piper-task-library.git
cd piper-task-library/ego-reconstruction
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export RUN=$(mktemp -d)
EGO_TEST_NEWTON=1 python -m unittest -v
python agent.py demo "$RUN/slider" --newton
python agent.py smoke "$RUN/render"
```

demo 会生成六次解析滑台实验，三次拟合、三次整段验证。真值为 0.72 kg、0.29 和 0.38 N·s/m。smoke 会从三帧合成 RGB-D 生成两个网格、保存 final.blend 并渲染三个视角。检查 `$RUN/render/scene/render/trace.json`。这些命令不需要私有数据，也不会授予场景通过状态。输出目录应是新目录。不同 Blender 构建和 CPU 可能导致像素或文件摘要变化，请在本次运行内校验绑定。

## 真实场景复验

如有私有输入包，解压后将 KIT 指向含 B 和 D 的 inputs 目录。已有完整 R23 工作区时也可执行 `python prepare_r23.py /path/to/project "$RUN/inputs"` 生成同一协议的输入。这一步才需要历史工程及有权使用的本地素材。

```bash
export KIT=/secure/inputs
python agent.py render "$RUN/review" "$KIT/B" "$KIT/D"
cd "$RUN/review"
ls anonymous
cd -
```

只把 anonymous 交给独立评审员。先按 rubric.md 看参考并冻结 reference.md，再打开候选，交回 audit.md、scores.json 和 verdict.json。不要把映射、旧评分或拟合结果交给评审员。严格隔离时由另一位操作者分两批交付 r 和 c 图。每轮应在训练前登记留出集并把历史帧并入 prior_reviews。重复本包只能复核本轮。

```bash
python agent.py audit "$RUN/review/anonymous" "$RUN/decision.json" "$RUN/review/case0" "$RUN/review/case1"
```

audit 会重算 PNG、场景、相机、脚本和配对摘要，按未舍入六维分与单图下限检查盲审。R18.1 的视觉与物理规则在 policy.json 与 gates.py。缺少独立证据时结果为 BLOCK，进程以 2 退出。输入损坏或验证异常同样不得放行。验收只写判定文件，不启动任务或轨迹生成。参考 [数据协议](PROTOCOL.md)。

## 新场景和独立标定

```bash
python agent.py build /secure/sequence/input.json "$RUN/frozen"
# Supply independent refs/ next to frozen/render/ before calling render.
python agent.py render "$RUN/new_review" "$RUN/frozen"
python agent.py seal /secure/slide/session.json "$RUN/frozen/render/final.blend"
python agent.py calibrate /secure/slide/lab.json "$RUN/frozen/render/final.blend" /secure/slide/output
```

兼容的 build 入口使用已标定的 RGB-D 和实例追踪结果。仅融合至少两帧观察到的表面，按标签分离，颜色为测得的外观近似。未知表面、材质分解、连续布料变形和铰链建模仍需上游重建或修订。修订资产后必须生成新清单与新留出集。本目录未打包历史私有工程。R25 的视频入口能估计新场景表面，无法保证任意单目视频的尺度、遮挡区和可交互资产都能完整恢复。

## 公共传感器基准

以下命令会从 [DFKI 摆台项目](https://github.com/dfki-ric-underactuated-lab/torque_limited_simple_pendulum) 下载 dfki.json 固定提交的七段记录并校验摘要。索引文件只充当基准标识。

```bash
python agent.py dfki "$RUN/rig"
python agent.py calibrate "$RUN/rig/lab.json" dfki.json "$RUN/rig_eval"
```

预期为 BLOCK 和退出码 2。三段拟合、四段前向验证，统一单摆参数在不同控制记录上误差很大。不同采集配置和力矩含义需核查。另可对本地 [MIT Push](https://web.mit.edu/mcube/push-dataset/) 指定的 rect1 重复实验归档执行 `python push_probe.py /path/to/archive.zip "$RUN/push.json"`。该脚本仅检查力的重复性，核对归档摘要后读取 80 次拟合与 20 次留出。请遵守各数据源许可。

已知范围与实测清单见 [数据协议](PROTOCOL.md)。套件只处理可信来源的 Blender 和数值文件。摘要用于发现错配，不能代替签名、权限隔离或独立审查。
