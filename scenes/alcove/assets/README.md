# 可复用资产

每个资产有一份自包含的 GLB 网格和一份 MuJoCo XML。XML 复用同级目录外的 [mesh](../mesh/) 几何与贴图，请下载完整分支。GLB 保留材质与局部坐标，物理参数、碰撞体及关节保存在 XML 中。完整场景和运行方法见[场景说明](../README.md)。

- 台面物件的局部原点在底部附近，独立 XML 没有台面，启动后自由体会受重力影响。使用时请放置于目标环境的支撑面上方。
- 各柜门的局部原点在铰链位置，01 从左侧起算。限位及开启方向是仿真假设。独立柜门包含驱动器。
- 原始世界位置与估计质量见 [inventory.json](inventory.json)。全场景坐标以米为单位，Z 向上。GLB 使用 Y 向上。
- 从场景根目录执行 `python src/export_parts.py` 重新提取，执行 `python src/verify_parts.py` 对比独立资产和全场景中的几何、惯量与关节，并进行运动检查。

## 台面物体

| 物体 | 三维网格 | 物理模型 |
| --- | --- | --- |
| 黄色槽位设备 | [Yellow_station.glb](Yellow_station.glb) | [Yellow_station.xml](Yellow_station.xml) |
| 玻璃展示柜 | [Glass_display.glb](Glass_display.glb) | [Glass_display.xml](Glass_display.xml) |
| 桌牌 1 | [Tent_1.glb](Tent_1.glb) | [Tent_1.xml](Tent_1.xml) |
| 桌牌 2 | [Tent_2.glb](Tent_2.glb) | [Tent_2.xml](Tent_2.xml) |
| 左侧蝴蝶兰 | [Orchid_west.glb](Orchid_west.glb) | [Orchid_west.xml](Orchid_west.xml) |
| 中间蝴蝶兰 | [Orchid_center.glb](Orchid_center.glb) | [Orchid_center.xml](Orchid_center.xml) |
| 左侧蕨类 | [Fern_west.glb](Fern_west.glb) | [Fern_west.xml](Fern_west.xml) |
| 右侧蕨类 | [Fern_east.glb](Fern_east.glb) | [Fern_east.xml](Fern_east.xml) |

## 柜门

| 物体 | 三维网格 | 物理模型 |
| --- | --- | --- |
| 下柜 01 | [Low_01.glb](Low_01.glb) | [Low_01.xml](Low_01.xml) |
| 下柜 02 | [Low_02.glb](Low_02.glb) | [Low_02.xml](Low_02.xml) |
| 下柜 03 | [Low_03.glb](Low_03.glb) | [Low_03.xml](Low_03.xml) |
| 下柜 04 | [Low_04.glb](Low_04.glb) | [Low_04.xml](Low_04.xml) |
| 下柜 05 | [Low_05.glb](Low_05.glb) | [Low_05.xml](Low_05.xml) |
| 下柜 06 | [Low_06.glb](Low_06.glb) | [Low_06.xml](Low_06.xml) |
| 下柜 07 | [Low_07.glb](Low_07.glb) | [Low_07.xml](Low_07.xml) |
| 下柜 08 | [Low_08.glb](Low_08.glb) | [Low_08.xml](Low_08.xml) |
| 下柜 09 | [Low_09.glb](Low_09.glb) | [Low_09.xml](Low_09.xml) |
| 下柜 10 | [Low_10.glb](Low_10.glb) | [Low_10.xml](Low_10.xml) |
| 下柜 11 | [Low_11.glb](Low_11.glb) | [Low_11.xml](Low_11.xml) |
| 下柜 12 | [Low_12.glb](Low_12.glb) | [Low_12.xml](Low_12.xml) |
| 上柜 01 | [High_01.glb](High_01.glb) | [High_01.xml](High_01.xml) |
| 上柜 02 | [High_02.glb](High_02.glb) | [High_02.xml](High_02.xml) |
| 上柜 03 | [High_03.glb](High_03.glb) | [High_03.xml](High_03.xml) |
| 上柜 04 | [High_04.glb](High_04.glb) | [High_04.xml](High_04.xml) |
| 上柜 05 | [High_05.glb](High_05.glb) | [High_05.xml](High_05.xml) |
| 上柜 06 | [High_06.glb](High_06.glb) | [High_06.xml](High_06.xml) |
| 上柜 07 | [High_07.glb](High_07.glb) | [High_07.xml](High_07.xml) |
| 上柜 08 | [High_08.glb](High_08.glb) | [High_08.xml](High_08.xml) |
| 上柜 09 | [High_09.glb](High_09.glb) | [High_09.xml](High_09.xml) |
| 上柜 10 | [High_10.glb](High_10.glb) | [High_10.xml](High_10.xml) |
| 上柜 11 | [High_11.glb](High_11.glb) | [High_11.xml](High_11.xml) |
| 上柜 12 | [High_12.glb](High_12.glb) | [High_12.xml](High_12.xml) |
