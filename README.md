# CG-World Benchmark

第三人称成片上的三列评测：空间理解、可供性、流体。打开 `index.html`。

三列各有各的金值，不合一个总分。

| 列 | 题量 | 金值从哪来 | 已跑模型 |
| --- | ---: | --- | --- |
| 空间理解 | 693 | 4D 几何 | deepseek 0.4928，Qwen2.5-VL-7B 0.4865，MiMo-VL-7B 0.3046 |
| 可供性 | 59 | 三维部件投影 | Qwen2.5-VL-7B 点命中 0.4545 |
| 流体 | 18 | 过检粒子厘米，人工签署的可见事件 | Qwen3-VL-4B 主均分 0.5294，注水厘米单独成列 |

对照 [WorldModelBench](https://worldmodelbench-team.github.io/)、[WorldScore](https://haoyi-duan.github.io/WorldScore/)、[WorldLens](https://worldbench.github.io/worldlens)。他们评生成视频、相机轨迹和驾驶世界。这边评的是成片上的位置、可供区域和过检粒子的厘米。

源材料仍在各自仓库：Exo-Understanding、`benchmark_affordance_v1`、`cgw-fluid-open`。这个目录只放总览页和已审示例。
