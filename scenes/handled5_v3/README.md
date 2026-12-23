# 六件独立资产与装配输入

[打开组合场景](../alcove_six/README.md) · [打包的六件资产 GLB](../alcove_six/six.glb)

这里提供装配所用的几何、仿真模型、卷尺分段工具和参数。单独加载时请保留 XML 旁边的 mesh 文件夹。除组合场景和 six.glb 外，单体的初始位姿在自身局部坐标系下。

| 物品 | 三维外观 | MuJoCo 单体 | 外观预览 |
|---|---|---|---|
| 杯子 | [mug.glb](inputs/mug.glb) | [mug.xml](inputs/mug.xml) | [渲染图](inputs/mug.png) |
| 餐叉 | [fork.glb](inputs/fork.glb) | [fork.xml](inputs/fork.xml) | [渲染图](inputs/fork.png) |
| 卷尺 | [tape.glb](inputs/tape.glb) | [tape.xml](inputs/tape.xml) | [渲染图](inputs/tape.png) |
| 剥线钳 | [stripper.glb](inputs/stripper.glb) | [stripper.xml](inputs/stripper.xml) | [渲染图](inputs/stripper.png) |
| 螺栓 | [bolt.glb](inputs/bolt.glb) | [bolt.xml](inputs/bolt.xml) | [渲染图](inputs/bolt.png) |
| 螺母 | [nut.glb](inputs/nut.glb) | [nut.xml](inputs/nut.xml) | [渲染图](inputs/nut.png) |

装配时使用 [弹簧钳](models/spring.xml) 与 [双自由体螺纹件](models/free.xml) 的部件。后者的独立试验模型关闭重力，组合场景恢复重力并将两件分开摆放。卷尺单体使用直线导向，主场景使用分段柔性表示。工程参数未经实物标定。此处只包含复现装配需要的 V3 模块与输入。
