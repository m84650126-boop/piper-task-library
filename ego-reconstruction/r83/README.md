# EGO R8.3 · 显式资产与三维高斯混合重建

[三轮实测](EXPERIMENT.md) · [评审协议](REVIEW.md) · [固定规则](code/protocol.json) · [原视觉量表](code/rubric.md) · [双门阈值](code/policy.json)

## 输入和边界

这是已配准工作区的通用细化器。接收 [R8.2](../r82/README.md) 第二轮的冻结 Blender 资产、世界描述、已校准双目流、训练帧和立体点云。实例名称、材质槽和有界平面均来自输入。程序按图集、深度、置信度处理，所有输入共用一条策略。预先存在的网格、物品初态和机位系仍限制结果，缺失拓扑没有自动补齐。附带的合成测试可以脱离真实记录运行。公共仓库没有授权影像、资产、评审器凭据或可识别个体的原始计量日志。

## 环境与启动

在 Linux、Python 3.10、NVIDIA L40S、CUDA 12.8、PyTorch 2.6.0+cu124、gsplat 1.5.3、NumPy 1.26.4、SciPy 1.15.3、opencv-python-headless 4.11.0.86、Blender 5.1.1 Cycles OptiX 下验证。gsplat 需要可用的编译器、Python 开发头、Ninja 和 nvcc。物理解释器独立使用 Python 3.13、Newton 1.6.1、warp-lang 1.20.0、usd-core 26.11、newton-usd-schemas 0.9.0、NumPy 和 SciPy。建议在独立环境中安装与驱动兼容的 PyTorch，初始化空工作目录，复制本目录文件。

```bash
python3 -m pip install numpy==1.26.4 scipy==1.15.3 opencv-python-headless==4.11.0.86
python3 -B tests.py
# Install torch matching the platform before this step
python3 -m pip install gsplat==1.5.3 ninja
export BLENDER=/path/to/blender
export SIM_PY=/path/to/physics/python
export SIM_DIR=/path/to/physics/site-packages
export PYTHONPATH="$PWD/code"
export LD_LIBRARY_PATH="$(python3 -c 'import torch,pathlib; print(pathlib.Path(torch.__file__).parent/"lib")'):${LD_LIBRARY_PATH:-}"
export MAX_JOBS=5
python3 -c 'from gsplat.cuda._backend import _C; assert _C is not None'
```

在工作目录中提供 cases.json。例如

```json
{"X":{"legacy":"/data/previous/runs/X","record":"/data/recording/session"}}
```

legacy 指向 R8.2 的原始执行目录，保留 dev、seed、r2、training.json、private.json 和 split.json。record 为 R8.1 的原始执行目录，basename 用作输入文件名前缀。更换服务器后在新的输入副本中修正 private.json 的左右视频流路径。路径不得写入公共仓库。若使用其他数据源，需将其转换为这些文件约定。仅凭上一版的展示包无法重新拟合，已导出的新版本可直接渲染。

准备 audit/r0/issues.json。每个场景一条匿名诊断。初值在测试前设定，未使用未来视角。示例

```json
[{"blur":3,"ghost":3,"reflectance":2,"structure":2,"occlusion":2,"materials":2}]
```

```bash
# Supply a trusted independent review adapter, or omit --adapter for file delivery
python3 -B run.py --adapter /absolute/path/to/authorized-reviewer
python3 -B run.py --resume --adapter /absolute/path/to/authorized-reviewer
```

运行脚本依次锁定划分、配准、拟合、渲染基准、训练、物理回归、开发选择、封存、生成评审包与审核。独立文件审核流程也可用 python3 code/assess.py 1 消费已提交的轮次 1，并自动执行下一轮。两种模式不要同时启动。仅在一轮完整封存等待评审时恢复，已有半成品时保留原目录并从新的空目录重跑。每轮分配新时刻，无剩余时刻时拒绝重用。

## 渲染新相机

使用训练后的工作目录或授权本地导出包，目录内只需要 runs、rounds 下的描述、第二版代码对应的封存资产和策略。显式层可单独查看 scene.blend 或 scene.glb。完整视觉需要 scene.blend、gaussians.npz、材质表、世界描述和混合器。高斯层没有烘焙到 GLB。

```bash
python3 render.py /path/to/bundle X r1 left_0 out1
python3 render.py /path/to/bundle X r1 left_0 out2 --hide --offset-m 0.04 -0.03 0.02
python3 render.py /path/to/bundle X r1 /path/to/camera.json out3
```

相机 JSON 含 T 和 K。T 为相机到世界的 4×4 变换，以米为单位，光轴朝前、右下为正。K 为与原始图像尺寸相符、方形像素、无畸变的 3×3 矩阵。输出目录应尚不存在。view.png 为混合结果，view_mesh.png 为显式层，view_weight.png 为高斯合成权重。--cpu-mesh 仅切换 Blender，gsplat 仍需 CUDA。可用 python3 diagnostics.py /path/to/bundle r1 对已完成的授权评审包追加边缘诊断。

## 五项能力的实现范围

1. align.py 用受深度约束的 SIFT 跨帧对应，联合拟合训练姿态和支撑面法向偏移。保留约 20% 对应点内部检查。偏移限于外观取样配准，底层物理拓扑不变。验证机位不修正。
2. gaussian.py 在有双目与跨时刻证据的已注册表面初始化各向异性三维高斯。用 gsplat 对真实训练相机做可微光栅化，更新位置、旋转、尺度、不透明度、颜色和方向项。hybrid.py 以显式可见面编号、深度差、透明度与边缘保护做遮挡合成。只在支持的表面生效，未覆盖全部房间。求解和碰撞只用显式层。
3. observe.py 将深度支持、局部清晰度、角度和采样密度用于源视图选择。局部主视图以两倍线性密度重采样，保留源时刻和证据。低可信区保留旧外观，不能保证没有残影，未宣称生成新观测。
4. reflectance.py 估计帧间亮度校正、低频照度和有限角度下的反光项。角度不足时使用粗糙度先验。使用简化光源和正则化约束，不能唯一辨识真实灯光与 BRDF。细节面回退策略可能损失真实纹理。
5. hybrid.py 同时度量 RGB、边缘、细节误差和两尺度 SSIM。封存前的开发视角用于选版，评审与同机位对照在封存后生成。投影区域只用于诊断，不能充当独立真值。双门规则不变。原始物理参数和机器人绑定缺证，发布路径保持阻断。

机器间浮点、OptiX 及 GPU 光栅化的实现差异可能导致结果不逐位相等。保留所有封存哈希用于核对同一轮的输入和输出。
