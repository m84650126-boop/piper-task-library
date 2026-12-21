# 输入、证据和标定协议

## 相机和网格

每个场景有 render/final.blend 和 render/job.json。贴图须打包，场景为冻结快照。禁用外链库、视频贴图、合成器与序列编辑器。勿使用画面贴片、随相机移动的背景或以留出帧烘焙的材质。执行脚本只读取打包场景与相机任务。请把独立参考放在 refs/r1.png、refs/r2.png 等路径，refs/refs.json 的 views 按相同顺序记录 frame 与 sha256。像素尺寸须完全一致。

job.json 需要 asset_sha256、samples、train、prior_reviews 和 views。train 与 prior_reviews 是整数帧号数组。views 至少三条，每条含 frame、size 数组 [宽,高]、K 数组 [fx,fy,cx,cy] 和 4×4 c2w。约定相机坐标为右、下、前，米制世界。支持已去畸变图像。可选 local_rigid 为 Blender 空对象名到局部刚体矩阵的映射，必须记录 pose_sources 对应的训练帧。标定射线投影误差仅验证相机转换。外参精度需由实景地标独立验证。

新建网格时参考 smoke 生成的 synth/input.json。train 改为每帧一条记录，含 frame、K、c2w、path、sha256 和 to_initial。NPZ 中 depth_m 为沿相机 Z 的米制深度，rgb 为 H×W×3 uint8，labels 为同尺寸二维整数数组。负号表示排除，0 为静态背景，正整数表示独立实例。to_initial 将各正标签的世界坐标映射到初始状态。体素边长由 voxel_m 给出。视点变化过小、物体变形或观察不全时请补采，勿把空洞当作真实表面。

## 评审输入

匿名包名按 X、W、V 的顺序分配。评审员先冻结参考清单，按 rubric.md 提交逐项 scores.json、文字 audit.md 和 verdict.json。一个格式示例如下，分数仅用于说明结构。

```json
{"X":{"sufficient":false,"major":["insufficient parallax"],"rates":[0,0,0,0,0,0],"views":[0,0,0],"notes":"No decision"}}
```

程序根据 verdict 汇总计算门槛。逐项打分与证据的一致性由独立评审员负责。正式几何证据由独立标注者放在 case0/evidence/geometry.json 等目录，顶层包含 trace 对应 trace.json 的 SHA-256、reviewer、coverage、appearance_pass、files 和 views。files 把该目录下每个掩码的相对文件名映射到 SHA-256。每帧包含 frame、reference 和 candidate 两个 PNG 摘要、static_background 静态区域掩码文件名、full_masks 完整实例掩码文件名对的数组、landmarks 地标对数组。每对为 [[参考x,参考y],[渲染x,渲染y]]，失效点记 null。使用全部预登记实体与地标，以非零像素为前景。自动计算最小 IoU、背景 MAE、地标中位数、P90 和有效比例。全图 MAE 仅供诊断。

## 受控实验

先确定资产、接触材料对和运动轴。在同一时钟采集位置、速度以及经去皮与校准的实际输入。驱动器设定值、视频估算人手力和仿真生成的力不能用于实测。不要让实验人员在采集窗口接触目标。拟合和测试使用不同采集编号，保留完整试次。双向、多速度、加减速和多档法向载荷有助于区分不同参数。请在查看验证结果前固定分组和模型。每次更换模型应重新采集独立验证组。

以下为 session.json 的滑台示例。将名称替换为实际记录。capture 必须对应不同采集事件。instrument.json 需含 drive、serial、operator、calibrated_at、tare_verified、time_sync_verified 和 record 原始仪器校准记录的相对路径。后两个验证标志必须经人工核实。seal 读取这些文件并冻结摘要。

```json
{
 "kind":"controlled","subject":"unit-identifier and contact pair","units":"SI",
 "model":"slide","phase":"horizontal","drive":"load_cell",
 "free_of_hand_contact":true,"instrument_file":"instrument.json",
 "trials":[
   {"id":"a","capture":"run01","file":"a.csv","split":"fit"},
   {"id":"b","capture":"run02","file":"b.csv","split":"fit"},
   {"id":"c","capture":"run03","file":"c.csv","split":"fit"},
   {"id":"d","capture":"run04","file":"d.csv","split":"test"},
   {"id":"e","capture":"run05","file":"e.csv","split":"test"},
   {"id":"f","capture":"run06","file":"f.csv","split":"test"}
 ]
}
```

- 滑台 CSV 列为 `time,position,velocity,force,normal`，对应秒、米、米每秒、牛、牛。沿运动轴的力有符号，法向力为正。辨识质量、动摩擦系数和线性黏性阻尼。不得把低速平滑项当作静摩擦。
- 铰链设 model 为 hinge、drive 为 motor_torque。CSV 列为 `time,position,velocity,torque`，对应秒、弧度、弧度每秒、牛米。角度须展开。phase 为 down 时重力项为 G sin(q)，horizontal 时为 G cos(q)。输出转动惯量、重力矩幅值、库仑阻力矩和角阻尼。转动惯量无法单独确定质量或重心。
- 单次记录至少 20 点并覆盖六个 0.1 秒积分区间。采用非负最小二乘，试次等权，摩擦方向项为 clip(v/0.025,−1,1)。标准化设计矩阵须满秩且条件数小于 1000。整次重抽样 300 次估计条件区间，少量试次无法保证覆盖率。区间触零或宽度超过点估计两倍时拒绝回写。
- 单独的 fit 和 evaluate 允许在不同进程执行。前向验证只传首帧状态与外部载荷，未来位置和速度只用于误差计算。归一化尺度取拟合组各试次相对初值变化的均方根。Newton + Warp 在 CPU 上以不超过 1 ms 的步长计算单自由度响应，摩擦和重力显式加载。该计算不验证完整三维接触。三次以上独立实测的每段位置、速度 NRMSE 都须 ≤0.15。calibrate 调用 stage 再拟合及重放，成功时另存 proposal.json，原资产保持冻结。
- 笔记本应补测整机质量、脚垫与真实台面的起滑峰值和稳滑载荷、轴力矩与角度。毛巾应补测质量和面积、含水状态、受压厚度、经纬与斜向力伸长、悬垂与独立释放、巾与巾以及巾与桌布的摩擦。需另测实际指垫的夹持滑脱。柔性材料参数尚无此版自动回写通道。

## 整场物理审计

将对应实验目录放在 evidence/slide，铰链另加 evidence/hinge，分别包含 lab.json、原始记录和 output。evidence/world.json 含 asset 与 trace 摘要、reviewer、kind、files、calibrations、metrics。files 列出独立世界仿真及验收记录的路径和摘要，calibrations 按模型名嵌入完整 proposal。metrics 接收 gates.physical 定义的原有检查项、独立观测和对应模拟序列。完整世界的步长收敛、静置、穿透、装配与接触证据须由外部仿真和独立审核提供。本程序检查绑定并重新计算标定与门槛，不能从摘要判定人工声明的真实性。sheet 在缺少独立的柔性标定通道时始终阻断。不得用单轴测试给整场放行。
