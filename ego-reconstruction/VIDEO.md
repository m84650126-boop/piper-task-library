# 从原视频建立 R25 实验

所有实验使用新的输出目录。准备 Python 3.12 和 Blender 5.1.1，按 README 安装依赖。没有预计算相机轨迹的单目实验还需安装 `python -m pip install -r requirements-sfm.txt`。推荐先运行合成视频自测，再接入授权数据。

```bash
python synthetic_video.py "$RUN/check"
python from_video.py "$DATA/left.mp4" "$RUN/stereo_scene" \
  --right "$DATA/right.mp4" --stereo "$DATA/rig.json" \
  --K 800 800 960 540 --calibration "$DATA/poses.npz" --size 960 540
```

上面的数值是示例。K 使用原图 fx、fy、cx、cy。poses.npz 的 C 是按原视频解码顺序排列的相机到世界矩阵，形状为 N×4×4。米制轴约定见 PROTOCOL.md。rig.json 含 right_K 和 right_from_left，分别为处理分辨率下右眼 3×3 内参和从左相机到右相机的 4×4 变换。左右流须已同步。若用裸 H.264，请先确认播放器和 OpenCV 能完整解码。标定来源及首尾索引由采集方核对。

### 可用路径

| 参数 | 它会构建什么 | 使用条件 |
| --- | --- | --- |
| 默认 auto 加双目 | 左右一致性检查、米制深度、体素融合、按实例生成网格 | 需双目外参和左相机轨迹 |
| auto 加单目与相机轨迹 | 双向平面扫描与重复观测融合 | 依赖视差、纹理及静态假设 |
| auto 只提供单目与 K | 在训练帧上运行 PyCOLMAP，选最大连通分量，时序匹配和留出重定位 | 实验性，相对尺度，可能无法初始化，须按重建单位指定 voxel |
| auto 加 --tracker hinge 或 stack | 在融合前估计闭合笔记本或整叠布的位置 | 以已校准两类片段为原型，遮挡或状态变化会导致检测中断 |
| --profile hinge 或 stack | 从训练帧检测边界，按类别补全支撑结构、铰链或分层布料，保存新的 Blender 场景 | 使用相机轨迹和对应类别先验，用户须明确选择类别。支持可选 --seed 增量修订已有场景 |
| --profile factory | 由金属导轨、立柱和点阵识别局部坐标，提取小件，直接建模渲染 | 仅适配指定鱼眼工位，需 --fisheye。单位相对，不能直接接入米制机器人 |

示例中的环境变量 DATA 指向数据根目录，RUN 指向实验输出根目录。布料与笔记本配置分别按 960×540、960×728 处理。相机轨迹必须与对应片段同步，并落在同一支持平面约定下。笔记本使用闭合运动阶段，铰链开合范围为构造先验，未辨识真实轴阻力。布料保存分层静止网格与整叠位姿，未恢复手持时逐点变形。工厂使用每个视角相邻训练帧估计独立槽位，缺测实例停放在视域外，没有证明帧间身份或总数。未提供 tracker 时，仅按高饱和色相分组，可能合并或拆错物体。无证据的几何与材料不应作为测量值。

### 分帧、复现和评审

from_video.py 会顺序计数并解码，根据 stride 指定训练采样步长。默认先生成三个留出视角，--rounds 可一次预留多轮，--prior 指向历史使用的帧号 JSON 数组。计划和原始视频摘要保存在运行目录中。已有精确分帧时可以先建立 plan.json。下方示例假设已准备包含完整媒体路径的计划。相对媒体路径相对于计划文件解析，独立运行建议使用绝对路径。

```bash
python pipeline25.py hinge "$RUN/data" "$RUN/first" --decode "$DATA/plan.json"
python agent.py packet "$RUN/anonymous" "$RUN/first"
# Obtain a separate reviewer verdict using only the anonymous directory.
python agent.py audit "$RUN/anonymous" "$RUN/first.json" "$RUN/first"
python pipeline25.py hinge "$RUN/data" "$RUN/second" --round 2
python agent.py packet "$RUN/next" "$RUN/second"
```

plan.json 含 media 数组，每项含 file 和 sha256。另需 length、size、K、train、rounds、history。rounds 是多组互斥的整数序列，每组至少三帧。calibration 以 file 和 sha256 指向 NPZ。可选 samples 控制每像素采样数，keyframes 控制深度融合采样数，voxel_m 控制体素大小。工厂 fisheye 同样为文件和 SHA-256，内参 JSON 需含 fx、fy、cx、cy、k1 到 k4。该配置将对应鱼眼校正至 456×256，不能直接套其他相机。factory 的 --sparse 可指向同一训练帧上的 COLMAP 模型，图像名为四位帧号加 .png，用于另行校核。工位的主定位只依赖导轨局部坐标及跟踪点。分出每第三个点作检查后，才对拟合集做稳健求解。小像素残差不证明三维尺度或完整覆盖。每个槽位变换只取自训练帧。留出图仅允许进入相机重定位及最终审查。

盲审由与建模隔离的评审员执行。没有 API 凭据也可通过文件包完成。禁止把同一评分复制到不同的渲染文件。若定位失败、物体不可跟踪或训练视差不足，保留失败目录并重新登记未用视角。原双重验收门槛与材质下限均保持不变。指标不完整就保留 BLOCK。

### 物理诊断

```bash
python agent.py dfki "$RUN/rig"
python diagnose.py "$RUN/rig/lab.json" "$RUN/diagnostics"
```

diagnose.py 只处理公开摆台基准。它检查拟合试次间的力矩一致性，报告每段不加非负约束的解，按相同权重与尺度进行鲁棒估计，再用 Newton 和独立积分核查。测试动作完全保留，计算仍使用 R24 的归一化尺度。试次质量检查与姿态、力矩、法向力等采集要求见 PROTOCOL.md。真实 controlled 输入遇到训练试次秩不足、相对残差超过 0.40、前两项参数非正，会拒绝回写。0.40 是新增工程诊断线，完整响应的 0.15 上限保持不变。实验脚本退出码 0 只代表完成分析，须查看 eligible 和独立验收决定。

### 单独核验生成网格

对于不使用 --seed 生成的 stack 资产，可从终版提取顶层中面再做独立悬挂测试。下面的 BLENDER 为可执行文件路径。请把 FILE 和 RUN 设置为绝对路径。

```bash
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P cloth_export.py -- "$FILE" "$RUN/rest.npz"
python cloth_test.py "$FILE" "$RUN/rest.npz" "$RUN/xpbd.json" xpbd
python cloth_test.py "$FILE" "$RUN/rest.npz" "$RUN/vbd.json" vbd
```

XPBD 使用附加弹簧，VBD 使用三角膜与弯曲项。两种离散模型并非完全相同。每种各用 60、120 步模拟 0.1 秒，分别报告应变与终点差。系数为试验选择，孤立悬挂不包含桌面、布间和自接触。不能作为整场景通过证据。inspect_axis.py 接受两个路径，可按 cloth_export.py 相同方式在 Blender 中核查铰链资产并将结果写到 JSON 文件。
