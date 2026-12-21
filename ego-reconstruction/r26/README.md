# R26 · 单台笔记本与固定双 PiPER

本目录延续父目录的 R25 实现。[验证摘要](VALIDATION.md) 记录一次已完成的本地实验。整体视觉门和物理门仍为 BLOCK。只供仿真研究，不发送实机指令。

## 运行环境

在仓库的 ego-reconstruction 目录运行。使用 Python 3.12，主环境按父目录 requirements.txt 安装，另需 mujoco==3.17.0。渲染环境用 Blender 5.1.1 的 bpy 或对应 Blender 可执行文件。分开 Python 环境时，EGO_BPY_PYTHON 指向装有 bpy 的解释器，EGO_BPY_PATH 可选。Newton 1.9.0 和 Warp 1.20.1 在 CPU 运行单轴辨识验证，整场求解器为 MuJoCo。此次实测平台是 Windows CPU。Linux 和 GPU 未验证。

```sh
python -m pip install -r requirements.txt mujoco==3.17.0
python -B r26/test_r26.py -v
```

上述测试只用合成数据。原始视频、标定、旧版机器人和网格、先验文件均不在公开仓库。使用本地 R26 授权输入包时，解压到仓库以外的私有目录。构建必须使用新的输出目录。下列示例假定已设置私有输入目录 PRIVATE 和新运行目录 RUN。

```sh
python -B r26/run.py build "$RUN" --plan "$PRIVATE/input.json" --rig "$PRIVATE/rig.xml" --priors "$PRIVATE/prior.json"
python -B r26/run.py verify "$RUN"
python -B r26/run.py lab "$RUN"
python -B r26/run.py movie "$RUN"
python -B r26/anonymize.py "$RUN"
```

若从 R19.1 和 R23 的授权工程整理输入，可先执行以下命令。脚本只在本地收集已授权的原始视频和机器人网格，不可公开输出。

```sh
python -B r26/private_inputs.py PLAN.json B.xml B_prior.json "$PRIVATE"
```

- PLAN 沿用 video.py 的双目格式。media 为左右源文件和 SHA256，calibration 指向含 C[N,4,4] 的米制相机 NPZ，另需 K、right_K、right_from_left、size、length、train、history 和 rounds。只使用首轮至少三个独立时刻。用帧 0 估计屏幕角、中心、平面朝向、桌边和木纹。R25 解码器至少要求两个训练索引，多出的图像不参与拟合。历史留出集合须由数据所有者声明。摄像机与桌面坐标需满足本项目约定。
- B.xml 是 R19.1 的 B 场景，必须带原编号机器人和动力学属性。初态顺序为两侧各八个关节、底盘自由关节和机盖轴。两臂均有六个旋转伺服器及一个夹爪命令。R26 保留固定安装位、延迟、增益、限力、夹爪约束和碰撞网格。姿态映射使用统一刚体配准，注册后基座不随动作移动。
- B_prior.json 取 R23 的 prior 字段。六项边缘分位数依次用于总重、机盖质量、干摩擦、黏性阻尼、脚垫和桌面摩擦。初始抽样独立，按工程条件联合筛选，无法从单帧估出真实后验。类别尺寸和均匀机盖惯量有假设。仅支持本类已标定桌面与打开的笔记本。
- 初态确定后，simulate.py 只读封存模型和参数，向 14 个执行器发送命令。控制周期 20 ms，指令重放不再用反馈修正。导出过程使用已记录的真实求解状态做正向运动学。盲审时只改变相机、保持同一个初态，隐藏额外安装的机器人。整场图与动态序列显示双臂。play/solver_playback.blend 是状态回放，动力学入口为 world.xml 配合 scene.json 的 q0 与控制历史。
- 若有独立传感器数据，可在完成初态建模后为冻结的 render/final.blend 生成两份 R25 lab.seal 校准记录，分别放在设备目录下的 slide/lab.json 和 hinge/lab.json。使用 assemble.py RUN RIG PRIOR EQUIPMENT 生成新的候选，再在该候选下重新仿真、导出及盲审。必须使用独立运行目录，禁止复用旧结果。要求测力、角度、时间同步、无手干预、同一对象、至少三条拟合和三条留出记录，且 Newton 重放通过。装配时检查均匀薄板惯量和实测的一致性。尚未在该实物上执行此路径。

## 独立验收

1. 只向新评审员提供 blind/rubric.md 和 r1 至 r3，先冻结 reference.md。运行 `python -B r26/run.py reveal "$RUN"` 后再给候选图。评审员在 blind 写入 audit.md、verdict.json 和可选 points.json，分值字段见父目录 review.score。点位格式为含 view、name、ref、candidate 的逐点数组，坐标为原像素，缺测置 null。
2. 动作审查只展示 blindexec 文件夹，不提供 key.json 及运行摘要。收集独立意见后再解盲。匿名顺序用于本次验证，下一次须重新随机化。动作评审只作补充。
3. 运行 `python -B r26/run.py audit "$RUN"`，输出 decision.json。退出码 3 表示原门槛阻断。可按 evidence.py 添加独立 geometry.json 和 world.json，使用绑定到同版模型及指令的审查记录、完整物体掩膜、静态背景掩膜、覆盖率、仪器原始文件和独立响应。记录来源真实性需要外部审查。合成辨识永不作为实测。
4. verify 复核摘要、拓扑、固定基座、控制重放、正向运动学和已生成影片的采样。没有读入视频的必要。任务训练入口不随实验更新。

## 已知限制

视觉网格和碰撞体采用显式部件映射，环境是刚性代理，圆件和桌面结构仍有推断。场景坐标和开盖机制并非自主发现。物体在画面外的形状、足垫材料、阻力及真实外力未获验证。当前实现用于分段压盖与撤离，未完成从全闭状态插指开盖、全闭合、任意任务规划或实机验证。
