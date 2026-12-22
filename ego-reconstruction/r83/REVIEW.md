# 独立评审接口

每轮使用全新上下文，无法查看上轮成绩、场景名称、训练图、源代码、基准输出和算法设置。仅允许获得匿名文件夹、原量表和操作说明。审核投递方负责权限隔离。

1. register 阶段只提供 rubric.md 和各组 reference/1.jpg 至 4.jpg。前两张是同一时刻双目，后两张是各自时刻的左目。按静态初态评价。记录参考实体权重、分母、可见范围、遮挡、动态变化、主要结构与支撑关系。提交 registration.md 并锁定 SHA-256。
2. grade 阶段追加候选 candidate/1.jpg 至 4.jpg 和 precommit.json 中的 registration 哈希。按原始量表记录逐图依据、评分、重大错误和不确定性。提交 review.md 与 grading.json。示例使用合成数字。
3. 文件投递时将四个文件提交到 audit/rN，precommit.json 形如 `{"registration":"<sha256>"}`，最后写 complete.flag。适配器模式由 run.py 管理预登记和交付，适配器接收 register 和 grade 两次调用。两次调用需使用同一匿名登记，每轮须换新评审上下文。

```json
{"registration":"<sha256>","cases":{"X":{"scores":[94,86,81,79,82,89],"views":[87,82,81,78],"major":0,"sufficient":true,"issues":{"blur":2,"ghost":1,"reflectance":1,"occlusion":2,"structure":2,"materials":1}}}}
```

依次为实体、几何、支撑、材质、空间、跨视角百分数，不提前取整。重大项按独立根因计数。六项反馈等级为 0 无、1 轻微、2 明显、3 严重。程序仅向修复策略传递按类聚合的最大严重度。禁止传入掩码、图像位置、实例名称或帧编号。本地实验由三个独立 Astra 会话完成，公共仓库不提供模型访问服务。
