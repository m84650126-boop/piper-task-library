# R8.1 多视角重建与修复实验

这一分支保留 R8 的场景结构、R6 的逐件资产和表面处理，并把 R11 的同机位复验、退化回滚接到两段新片。适用范围是带双目相机标定和头部位姿的 EgoStandard MCAP。历史样例为 11 瓶、5 册书、球篮与 6 只球。新样例为双杯和双水槽。覆盖静态工作区和独立刚体。没有接机器人，没有实现任意视频自动建模或柔性海绵辨识。

## 最小验证

在装有 NumPy、SciPy 和 OpenCV 的 Python 环境运行。测试覆盖旧版本补丁拒收、越权与越界编辑、支撑边沿碰撞的几何修正。

```bash
cd ego-reconstruction/r81
python3 -B src/tests.py
```

## 复现实验

公开树只包含代码、模板、说明和测试。视频、用户授权输入、具体点提示、旧决策、实拍和生成资产另存。获授权的复现者将随交付的私有输入包解压到仓库之外。请勿提交材料目录。不要把视频上传到公共推理服务。

- 在 Linux 和支持 OptiX 的 NVIDIA 设备上运行。渲染环境为 Blender 5.1.1。默认读取 /opt/blender/blender，可通过 BLENDER 修改。
- Python 3.10 用于解码和视觉。实跑组合为 numpy 1.26.4、scipy 1.15.3、opencv-python-headless 4.11.0.86、mcap 1.7.0、mcap-protobuf-support 0.6.0、torch 2.6.0、torchvision 0.21.0、hydra-core 1.3.8、iopath 0.1.10、Pillow 12.3.0。安装兼容的 SAM 2 源码，使 sam2 包在此解释器可导入。使用 SAM 2.1 Hiera Large，脚本校验权重 SHA256。未使用 SAM 3。历史 wrapper 需要 OptiX。
- 独立的 Python 3.13 环境运行物理，设置 SIM_PY 为绝对路径。实跑组合为 newton 1.6.1、warp-lang 1.20.0、newton-usd-schemas 0.9.0、usd-core 26.11、numpy 2.5.5、scipy 1.18.1。Newton XPBD 在 CPU 上运行，固定 16 次迭代。权重、依赖和驱动不随代码发布。
- environment.sh 设置了相对于运行目录的可选依赖路径 deps、torch-lib、sam2-main、sim。也可将包安装在相应解释器的 site-packages。不要用 python -O。

```bash
export SRC="$PWD"
export RUN=/data/r81-work
export PRIVATE=/data/authorized/private
export BLENDER=/opt/blender/blender
export SIM_PY=/opt/conda/bin/python
python3 -B src/stage.py "$RUN" "$PRIVATE"
cp /data/models/sam2.1_hiera_large.pt "$RUN/input/large.pt"
cd "$RUN"
bash src/replay.sh
```

RUN 必须指向新的路径。脚本先检验私有清单，再创建新的工作树。可单独运行 bash src/replay.sh history 或 bash src/replay.sh new，每次开新路径。私有包包含 manifest.json、input/{source,books,toys,cup,sponge}.mcap、r6 下的协议和决策、r8/prompts.json、patches 下的 seg.json、decisions.json、pass2.json。首次新场景探索由当前会话中的视觉模型看图，代码记录固定提案。复跑此命令只复现保存的提案。没有内置付费模型代理。

历史流程重新解码、分割、拟合、生成材质和 USD，执行物理试验，再从保存的场景渲染。历史 R6 为 sim 版的两组视角，R8 为 release 版 M/N，未复刻额外的 daylight。若另有两个原始归档目录，可在完整重跑后执行以下命令，核对历史同机位像素差与位姿差，并生成新场景的诊断图。

```bash
source env.sh
python3 src/evaluate.py /data/prior/r6 /data/prior/r8
```

新场景输出在 cup 和 sponge 目录。selection.json 锁定模型与物理证据，results/对应版本/scene.blend 和 scene.glb 提供视觉资产，physics.usdc 提供碰撞和质量，traces.npz 保存求解轨迹，inspect.blend 为独立回放副本。blind 目录提供独立评审用的等比例缩图。授权交付目录中的汇总可用 python3 /path/to/r81/src/admission.py /data/ego_r81 重新执行 R18.1 双门。admission.py 需要交付格式的 assets、diagnostics 和可选 blind/outcome.json。它复核文件绑定，封装已有测量，不执行实测。缺证据时阻断。

## 用于下一段视频

阅读 [接手与模型接口](HANDOFF.md)。先产生新场景假设与材料提案，再走同机位复验。不要用历史得分给新场景背书。物理参数只用了工程先验，历史稳定和受力提放都不足以证明实物接触真实性。
