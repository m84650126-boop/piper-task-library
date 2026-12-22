# R8.2 受独立盲审约束的场景修复

本模块在一个已经配准的三维重建上改进可见表面、局部结构和材质。输入包括既有 Blender 场景、以米为单位的刚体世界、双目 MCAP 的解码流和逐帧标定。R8 归档保持只读。R8.1 的固定输出可作为输入。原始场景提案、对象清单与初始姿态属于输入条件，未解决任意视频的初次建模。

## 复现

在独立的空工作目录中放置本目录的 code 文件夹。原始文件、提示点、纹理、评审表及实例配置应在公开仓库外管理。Python 3.10 的视觉环境使用 NumPy 1.26.4、SciPy 1.15.3、opencv-python-headless 4.11.0.86。Blender 5.1.1 使用 Cycles 和 OptiX。仿真使用 Python 3.13、newton 1.6.1、warp-lang 1.20.0、usd-core 26.11、newton-usd-schemas 0.9.0 和 SciPy。可以使用独立解释器的 site-packages，或用 SIM_DIR 指向依赖目录。

```bash
python3 -B code/tests.py
export SIM_PY=/path/to/physics/python
export SIM_DIR=/path/to/physics/site-packages
export BLENDER=/path/to/blender
export PYTHONPATH="$PWD/code"
python3 -B code/runner.py
```

cases.json 将匿名编号映射到 R8.1 执行目录。示例中的路径是占位符，R8.1 输入目录应保留完整 cache、evidence、input 和 results 结构。使用上一分支 [R8.1](../r81/README.md) 的授权输入包生成这些文件。stage.py 并不生成新的物体假设。更换项目时可提供符合相同契约的输入适配器。分割评估用现有掩码，不把其当作留出真值。

```json
{"X":{"base":"/data/previous/scene_one"},"Y":{"base":"/data/previous/scene_two"}}
```

初始反馈文件 audit/r0/issues.json 由上次评审按遮挡恢复、空间结构、材质各 0–3 级提取。只有三项严重度允许传入策略，不得传入实例 ID、坐标、帧号或裁剪。示例为合成输入。

```json
[{"occlusion":2,"structure":1,"materials":3},{"occlusion":1,"structure":2,"materials":2}]
```

第一次启动会完成留出划分、双目一致性、空间融合、材质拟合、Newton 物理回归与渲染并等待审核。每次看到 audit/rN 时，独立评审先在未接触候选的环境登记参考图，再看候选。将 registration.md、review.md 和 grading.json 放在本轮目录，最后写入 complete.flag，或指定经授权的本地适配器。参见 [评审协议](REVIEW.md)。文件投递模式下的权限隔离由评审执行环境负责。本轮实验用独立 Astra 子会话完成判读，程序校验预登记哈希和图像绑定，接收三类严重度并自动执行下一轮。仓库不附带模型服务或用量凭据。

```bash
python3 -B code/runner.py --adapter /absolute/path/to/authorized-local-reviewer
python3 -B code/runner.py --resume
```

--resume 检查已有提交的清单、开发输入、模型和评审记录。可从等待评审处继续。程序变化会显示差异，在开发中断且没形成完整提交时使用新目录。不能覆盖已审版本。测试前移除 PYTHONOPTIMIZE。使用真实输入的评审适配器只允许访问授权的数据。

## 通用算法

- prepare.py 通过源数据哈希、左右时间戳和相机矩阵复核输入。隔离原训练与历史留出。每轮三个新时刻，其中首个时刻看双眼，另两个看左眼。隔离带为前后两帧。短片的新帧仍可能只有微小视角差异。
- fuse82.py 将双目一致的点投向有界 UV 平面，跨时刻取稳健颜色，分离直接证据和补全。operators.py 剔除运动体的初态足迹。空洞用多尺度边界传播填充，后续允许沿连续方向补全。旧图集只能在低冲突区域补充外观，不能获得新的观测标签。
- render82.py 输出材质编号与深度。跨视角颜色残差校正基础色，亮度对比与视图离散度调节粗糙度，保留凸凹细节。detail.py 从实测支持的有向表面学习局部纹理。edges.py 检查多视角边缘对齐。只有通过几何保护的修正才同步进入可视和碰撞表示。只处理已注册图集及部分箱型结构。材质近似仍可能包含光照。
- iterate.py 只读取汇总严重度，用相同策略处理所有匿名输入。开发选型权重在 protocol.json 中固定。开发整图、边框、最差视角与物体掩码的误差加权，必须平均改善且单场景退化不超过 3%，物理回归必须通过。独立评审在选择之后进行。后续轮次基于同一冻结种子和新策略重新生成，避免累积污染。开发的优选候选与生产准入分开。
- physics.py 用 Newton XPBD 测试静置与受力释放。基座、真实接触响应、材料辨识、形变等证据缺失会触发 R18.1 阻断。collect.py 保留全部未验证项，未把整图误差当背景真值。只要仍有阻断就继续至三个预留组用完。原 criteria 文件为 gates.py、policy.json 与 rubric.md。
- 输出包括 runs/代号/rN 下的 scene.blend、scene.glb、world.json、physics.usdc、traces.npz、state.json、纹素证据、清单和完整渲染。rounds 存决策和观测，audit 存独立评审。没有授权视频与旧场景时可运行合成测试，无法复现真实画面。

## 使用边界

本模块不自动装配机器人，不将盲审通过等同真实物理，未授权传输任何原始影像。本次验证只覆盖两个同源工作区，泛化仍需在从未参与研发的视频上冻结代码验证。
