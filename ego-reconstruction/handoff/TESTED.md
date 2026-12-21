# 来源、复现等级与检查记录

[交接入口](README.md) · [研发复盘](retrospective/EGO_Reconstruction_R27_Review.md) · [原始数值摘要](retrospective/R27_evidence.json)

## 版本和文件去向

基础版本是 [ego-r27 的固定提交](https://github.com/m84650126-boop/piper-task-library/tree/b549dedcab6d0699c5836af3763e273657151a1b/ego-reconstruction)。保留其 R25 共用代码、R26 与 R27。公开变更限于 ego-reconstruction 的入口说明和 handoff 目录。独立分支可单独取出这个子树。

```sh
git clone --single-branch --branch ego-reconstruction-handoff --filter=blob:none --sparse https://github.com/m84650126-boop/piper-task-library.git ego-handoff
cd ego-handoff
git sparse-checkout set ego-reconstruction
cd ego-reconstruction
python -B handoff/tools/smoke.py --integrity-only
```

| 来源 | 本次保留 | 可复核的位置 |
|---|---|---|
| ego_r6_novel_20261215 | 26 个 Python、8 个 Bash、补测规则、原量表、脱敏协议与字段结构 | r6/agent，r6/evaluation，私有包 replays/R6.zip |
| ego_r11_cycle_20261216 | 31 个 Python、4 个 Bash、问题触发条件、原协议与量表 | r11/agent，私有包 replays/R11.zip |
| R26 / R27 | 分别 17 和 28 个 Python，原版验证、规则及测试 | 上级 r26 与 r27，私有包 replays/R26.zip、R27.zip |
| 研发复盘 | 原 Markdown 及机器可读数值记录 | retrospective，文中老目录均相对原项目交付目录 |
| 新增交接内容 | 四个辅助程序、工作流、角色模板、迁移和运行记录 | tools、workflows、prompts、INTEGRATION.md、RUN_RECORD.md |

R6、R11 从本机历史交付筛选。各自 env.sh 去掉了机器专用路径，改由环境变量指定。量表保留原字节。去掉历史报告发布脚本、无关中间试验、权重及受限素材。R11 的 issues.json 只保留问题组与触发条件。R6 的原始逐物体决策和片段摘要仅在授权输入包中。早期原档还带有旧版 HTML、图片、材质、完整评审和旧运行路径，请勿公开推送。R26/R27 的轻量档用于控制重放，不等同全轮次素材。

## 本次交接实际做过的检查

测试主机为 Windows CPU，Python 3.12.16，NumPy 2.5.4，SciPy 1.18.1，OpenCV 5.0.0，MuJoCo 3.17.0。父级 requirements.txt 钉住 NumPy 2.5.5，与本次本机小版本有差别。早期服务器记录为 Blender 5.1.1、Newton 1.6.1 和 Warp 1.20.0，R26/R27 合成台架的原锁定版本为 Newton 1.9.0、Warp 1.20.1。不同环境不要直接共用依赖目录。没有在全新 Linux 主机逐项验证安装。

| 检查 | 执行情况与观察 | 不能由此推出 |
|---|---|---|
| 公开冒烟检查 | R6 合成立体投影、轴系、截面与留出拒读。R11 合成配对、材质硬门及参考篡改拒绝。R26 五项、R27 七项自测。验收接口缺项与完整合成正例对照 | 未训练场景，未做新盲审 |
| 私有输入完整性 | 从打包副本解压，按文件摘要校验 r6 共 7 项、r11 共 22 项、rig 共 496 项。含 479 个 STL、9 个 OBJ。另核对四个内层归档的摘要 | 完整性无法证明独立性和数据许可范围 |
| R6 原片 | 从 MCAP 解码，1,044 对双目，主解码抽取 96 个时刻，运行 extra6、anchors、axes、bottles 生成初值 | 使用历史观察。未新跑 SAM、Open3D 全管线、Blender 及新评审 |
| R6 旧档及力学 | audit.py 核对 345 项。r6_scores.py 重算三轮逐项算术，末轮 168 项得 97.03965。另在副本运行 verify6.py sim，Warp 使用 CPU，22 次逐瓶提放及静置检查通过 | 无真实夹爪、目标称重或实测摩擦 |
| R11 原片与旧档 | 两段 MCAP 重新解码，调度器生成两个第一轮参考评审请求。旧档 coordinator.py 严格核验与 test_cycle.py 四项测试通过。货架三轮、毛毯一轮 | 未把历史结论填入新运行。未重做四轮渲染或盲审 |
| R26 重放 | 从单独解压的归档核验 73 个状态、495 项绑定。命令重放和正向运动学差为 0，矩阵最大分量误差约 5.13×10⁻⁷ | 未验证实物交互 |
| R27 末轮与三轮对比 | 从单独解压的归档复算末轮 1,755 行命令，状态最大分量误差为 0。完整原目录 round_diff.py 确认二、三轮只在被比较字段中的 shape、controller 有变化，三轮 eligible 均为 false | 未重新训练、未证明所有文件只有这两处差异，整场物理真实性仍缺证 |

## 复现应选哪一种

1. **无私有数据**　运行 [smoke.py](tools/smoke.py)。有依赖问题时先用 `--integrity-only`。修改基线文件会使摘要失败，请在单独工作树开发。
2. **只核对原结果**　按私有包 README_LOCAL.md 解压副本。R6 在旧 evaluation、evaluation/second、evaluation/release 上分别运行 [r6_scores.py](tools/r6_scores.py)，参数为 AB、XY、K，不加 `--seal`。R11 跑原协调器和测试。R26、R27 的重放命令见私有说明。
3. **用原片复建**　按 [R6](workflows/R6.md)、[R11](workflows/R11.md)、[双臂](workflows/R26-R27.md) 手册执行。原片与旧决策重放单列。R11 还依赖 R10 起点。GPU、Blender、SAM 和独立评审都需要另外准备。
4. **验证泛化**　重新划分未见过的数据源和留出动作段，隔离旧评分和答案。用 [新任务书](TAKEOVER.md) 和 [运行记录](RUN_RECORD.md) 记录真实模型输入、自动改动与人工介入。不得复用原盲测称为新实验。

所有工具默认用于研究。授权包中的历史报告附带旧命令，运行前按当前工作区核实。发布基线不含可用于外部模型服务的密钥。
