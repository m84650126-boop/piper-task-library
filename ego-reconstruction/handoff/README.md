# EGO 三维重建与双 PiPER 仿真 · 开发交接

给接手的模型或工程师。第一步读 [首轮任务书](TAKEOVER.md)，第二步用下方命令核对源码，第三步打开 [研发复盘](retrospective/EGO_Reconstruction_R27_Review.md) 与 [R27 对比证据](retrospective/R27_evidence.json)。先复核一个已有判断，再决定要改哪个模块。整个目录须和上级的 R25 共用代码、r26、r27 一起保留。

**当前能力边界**　能复核几组特定场景的视觉修复、刚体接触与控制回放。尚无一条已通过完整双门、可迁移到陌生视频的自动生产线。历史盲审已用过的视角只可做复现与开发。不能把静态分数、仿真运动成功或脚本完成率合并成重建通过率。

| 从哪里接手 | 保留的实现 | 原实验局限 |
|---|---|---|
| [R6 饮料瓶](workflows/R6.md) · [源码](r6/agent/) | 双目锚点、逐实例拟合、跨时刻揭露面、开发渲染、按物体施力 | 同一片段、决策已写入文件。局部覆盖不等于整屋恢复 |
| [R11 视觉修复](workflows/R11.md) · [源码](r11/agent/) | 预注册、同相机双候选、独立评分、缺陷排序、回归与停止 | 旧布景和补丁有专门坐标。新补丁与独立评审依赖外部执行者 |
| [R26 固定双臂](workflows/R26-R27.md) · [源码](../r26/) | 初态和零件映射、被动轴、只驱动机器人、干预与逐步重放 | 从打开状态压盖，单臂也能压，未证明双臂必要 |
| [R27 开合与撤手](workflows/R26-R27.md) · [源码](../r27/) | 连续视频运动分析、独立表面与光照、子步接触诊断、双盲包 | 末轮仍有自碰、非预期碰撞与视觉缺证。两道门均 BLOCK |

## 直接交给另一个模型

给它整个公开目录及 [可直接粘贴的任务书](TAKEOVER.md)。开发者阅读 [接口与迁移顺序](INTEGRATION.md) 和 [试验记录模板](RUN_RECORD.md)。提示词分三组，按角色单独发送。不要让独立评审看到这份索引、历史分数、控制目标的解盲键或其他角色的工作区。

- [全视频、几何、材质、修复与辨识](prompts/BUILD.md)
- [只看参考、逐项评分与视觉封存](prompts/VISION.md)
- [物理交互审查及解盲后的反事实](prompts/MOTION.md)

历史原文包括 [R6 量表](r6/evaluation/rubric.md)、[补测约定](r6/agent/second.json)、[R11 协议](r11/agent/protocol.json)、[R11 量表](r11/agent/rubric.md)、[R26 协议](../r26/protocol.json) 和 [R27 规则](../r27/rules.json)。R6 的 [协议模板](r6/protocol.template.json) 隐去了原片摘要，[决策字段](r6/decision-fields.json) 仅描述历史 JSON 的结构。角色提示词由本次交接依照代码接口和真实决策重新编写。没有找到完整逐字对话或可移植的 Astra 服务端。模型名不证明调用，运行时记录真实服务与输入。未接模型时停在请求文件。

## 公开包的第一条命令

在仓库的 `ego-reconstruction` 目录运行。示例为 Bash，PowerShell 可用 `$env:PYTHONUTF8="1"`，Python 命令相同。使用 Python 3.12 新环境，禁用优化模式，保留断言。只核对完整性无需外部包。完整冒烟检查使用父目录已列依赖，包含 CPU Newton、Warp 与 MuJoCo 环境。

```sh
export SRC="$PWD"
export PYTHONUTF8=1
python -B handoff/tools/smoke.py --integrity-only
python -m pip install -r requirements.txt mujoco==3.17.0 zstandard==0.24.0
python -B handoff/tools/smoke.py
```

[离线检查](tools/smoke.py) 使用生成的微型数据和 R26/R27 自测，不依赖授权视频、GPU、API 或 Blender。[验证记录](TESTED.md) 列出已执行项与未执行项。源码清单 [MANIFEST.json](MANIFEST.json) 相对 `ego-reconstruction`，不含自身。完整性检查针对原始快照。开发前保存基线，修改后在独立运行目录记录差异，避免覆盖旧清单。

## 取得授权后的复现

授权输入包单独保存在用户本机。公开下载不包含该包、外部权重、标定、机器人网格、历史场景、参考帧或评审答案。只在获授权环境中解压。设置 `PRIVATE` 为包含 r6、r11、rig 和 README_LOCAL.md 的私有目录。照该说明先复核旧版，再按各工作流选择全新输出目录。禁止把私有目录放进 Git 工作树。

```sh
python -B "$SRC/handoff/tools/stage.py" r6 "$PRIVATE"
python -B "$SRC/handoff/tools/stage.py" r11 "$PRIVATE"
python -B "$SRC/handoff/tools/stage.py" rig "$PRIVATE"
```

无授权输入时仍可读实现、复算公开摘要、做合成测试和接口开发。没有独立评审或实测时保留缺项。不要用复盘中的数字生成新的评审文件。
