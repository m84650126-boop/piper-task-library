# 评审接口

训练与评审隔离。每轮从 audit/rN 取 rubric.md 和各匿名编号下的 reference，预登记前不得交付 candidate 或 alternative。评审者使用全新上下文，不透露数据集、轮次、历史分数和候选版本。训练流程只接收冻结清单哈希、书面审查和量表结果。分组目录名用一组不冲突的匿名编号，不能和场景目录重名。每个场景每轮出现一次。

## 宿主给独立评审者的指令

仅看指定组的参考图与 rubric.md。按图登记可见实体及编号、权重、分母、布局、遮挡、支撑、材质、动态豁免和视差证据，写入 registration.md，提交后不得修改。等待候选解封。对每套匿名结果分别逐图检查，给出可复核分子分母、重大根因、证据不足和未知区域。不得从评分高低猜测模型身份。同轮多个匿名候选共用登记及参考。按未舍入的百分数给出实体、几何、支撑、材质、空间、跨视角六维得分和每张图的单视角得分。明确模糊、重影、反射表现、遮挡、结构、材质六项问题的严重度，整数 0 到 3 分别表示无、轻微、明显、严重。若缺乏足够视差，sufficient 必须为 false。书面评审写入 review.md。

## 交接

在 audit/rN/组号/ 保存 UTF-8 的 registration.md，解封前由宿主对原始字节计算 SHA-256，保存 precommit.json，唯一字段为 registration。主候选评分写 grading.json。第三轮双候选先随机置换匿名顺序，收齐结果后解盲，主线写 grading.json，附加方案写 alternative.json。两份均用相同哈希，review.md 应说明两者。下例为三视角的空白格式示意，双目加两帧为四个视角。评分文件中不得含标识个人的数据。

```json
{"registration":"sha256","cases":{"U":{"scores":[0,0,0,0,0,0],"views":[0,0,0],"major":0,"sufficient":false,"issues":{"blur":0,"ghost":0,"reflectance":0,"occlusion":0,"structure":0,"materials":0}}}}
```

code/assess.py 复算加权分、阈值和证据绑定。code/proposal.py 在整批上等权汇总严重度，不读取图像、场景编号、单例坐标或个别物体名称。对通过了全部门槛的批次停止，否则在预留组数内继续。若主候选的跨场景平均开发目标未下降，或任一项退化超过 3%，则不替换原组的开发版本。诊断性补充评估不提供发布权限。

## Local inbox adapter

Run `python3 dispatch.py 1` for the first review, replacing 1 with the current round. Give each new reviewer access only to its own directory under inbox/rN. Write registration.md and then registered.flag. Wait for grade.flag containing the registration digest. For a single candidate submit grading.json. For paired review submit X.json and Y.json with the same schema. Submit review.md and finally complete.flag. The adapter verifies registration, restores anonymous order and returns the results to audit/rN. Use the next command in README when all reviews are in. The host must isolate reviewer contexts and permissions.
