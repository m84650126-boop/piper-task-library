# R27 · 多视角重建与双臂接触验证

本版延续 [R26](../r26/README.md)。[实验结果](VALIDATION.md) 给出三轮独立审查及完整门槛。当前视觉门和物理门均为 BLOCK。只用于研究仿真，不含实机下发功能。

## 适用条件与模块

- 输入适配器针对这一段已标定的 317 帧双目视频。依赖 R26 的桌面配准、类别尺寸、固定双 PiPER 网格与动力学输入和 R23 边缘先验。相机轨迹、初始闭合帧、跟踪区间、铰链类型、夹持方案和重定位条件仍需按数据源配置。
- surfaces、refine 负责多视角平面采样、融合和投影曲线搜索。materials 和 illumination 是独立的 Blender 表面与光照模块。studio 将场景语义与数值配方映射给它们。模型没有从视频唯一辨识光源、粗糙度和反射率。
- observe、handlog、inference、slide 和 depth_check 独立处理视频时间、关节点、转角、滑移与逆动力学。MCAP 适配器依赖此录制的通道 ID、Zstd 与特定 protobuf 结构。没有对应原始记录时仍可重建和仿真，不能得到同步逆动力学证据。
- pinch 和 trial 用机器人 IK、重力补偿与切向力前馈生成指令。只有 14 个机器人执行器。主世界由 MuJoCo 积分。独立合成标定用 Newton、Warp 和 SciPy。闭合角取机械止挡。模拟后不再按视频移动资产。不同渲染入口分别检查相机投影和求解器正向运动学。
- cycle 和 workflow 在独立评审之间执行预设的故障分支。自动变更、仿真、重放、重新封装、核验及停止。独立评审需要外部评审员或新会话。仓库不含模型服务或模型授权，不能自行签发盲审结论。

## 复现

在仓库外使用新的私有运行目录。下例使用 POSIX 变量。SRC 指向本分支的 ego-reconstruction 绝对路径，PRIVATE 为原 R26 授权输入包解压目录。先安装父目录锁定依赖、MuJoCo 3.17.0 和 Zstandard 0.24.0。主环境 Python 3.12，渲染环境为 Blender 5.1.1 的 bpy。EGO_BPY_PYTHON 可设为有 bpy 的解释器，EGO_BPY_PATH 指向额外模块。也可设 BLENDER 为 Blender 可执行文件。若 Zstandard 和 NumPy 位于另一个环境，可另设 EGO_HAND_PYTHON。

```sh
python -m pip install -r "$SRC/requirements.txt" mujoco==3.17.0 zstandard==0.24.0
python -B "$SRC/r27/test_r27.py" -v
mkdir "$RUN"
cd "$RUN"
python -B "$SRC/r27/workflow.py" prepare "$PRIVATE" "$MCAP"
python -B "$SRC/r27/workflow.py" resume "$PRIVATE"
```

PRIVATE 需要 input.json、两个 H264、含 K/C/T 的相机 NPZ、rig.xml、assets 和 prior.json。原始 MCAP 可省略最后一个参数。不要将空字符串作为文件名。新视频应先更换数据适配器和切分，不能沿用该片段索引。授权视频、标定、模型、网格和审查材料均不公开。公开仓库可直接运行合成测试。

## 每轮操作

1. prepare 先写 round1/visual。resume 返回 freeze_reference 时，请全新评审仅查看当轮 rubric.md 和 r1～r3.png，冻结 reference.md。不同轮使用不同评审。
2. 再执行 resume。根据上一轮失败原因选择参数，自动建模、求解、反事实、渲染和重放。等待 blind_reviews 时，只向原视觉评审揭示同目录的 c1～c3.png。返回 audit.md、verdict.json 和 points.json。判定含 sufficient 布尔、major 列表、rates 六个按量表顺序排列的 0–1 分率、views 三个百分制分数和 notes。地标数组的每项含 view、name、ref 和 candidate，两个像素坐标均为 [x,y]。缺测填 null。
3. 另一个全新评审只查看当轮 motion 下的 A～D.csv 与 m0～m5.png，返回 motion.md 和 verdict.json。travel 是同次开合撤手的字母数组，numerical 是其中速度和穿透均过线的字母数组，notes 记录异常和限制。CSV 的速度指双臂 12 个旋转关节峰值。力和穿透按每 20 ms 区间保留子步峰值，不能当作同步测量。图像对应匿名工况，解盲前不提供 key.json。
4. 重复 resume 至返回 pass 或 holdouts_exhausted。每轮用新的三个留出相机，固定任务初态，实拍移动物按冻结量表处理。当前没有整物真值和目标独立响应的完整导入器。缺项必然阻断，不可用静态盲审、合成试验或姿态重放代替。

```sh
python -B "$SRC/r27/workflow.py" movie round3
python -B "$SRC/r27/events.py" round3
python -B "$SRC/r26/identify.py" round2 round2/lab
python -B "$SRC/r27/audit27.py" 1 2 3
```

movie 写入已绑定的 solver_playback.blend，按 10 Hz 检查全部回放姿态并默认每 6 帧渲染一次。可用 EGO_STRIDE=1 输出全部帧。detail.py 在 bpy 环境中接受 play/job.json 的绝对路径。events 对峰值周围 140 ms 逐子步复算。若另有真实传感器记录，measurement/hinge 和 measurement/slide 必须满足 R26 的受控实验及冻结资产绑定条件。需要新版本复验，禁止覆盖已审查记录。
