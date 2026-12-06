# SCALE 缩放一致性清单 v3 (2026-12-07 凌晨, 判决版)

## 机制判决 (证据链)
- L1024: pixelSizeM = 30/scale; DetailedRiverCarver L24 同值命名 metresPerBlock, L44 用它把米换格
- 河网+刻蚀层跑在方块分辨率网格上; L1187 min(16, radius) = 16 格半径 = 32 格全宽
- s1: 32格x30m=960m; s6: 32格x5m=160m — 043② 全对, 物理米宽反缩成立
- 三网格图: 原生30m(高度/气候/群系,格数xscale正确) + 粗排水240m(正确) + 方块网格(河层,唯一病灶)

## A. 已正确随 scale (格数 x scale, 零改动)
高度(ScaledAltitude/HeightConverter), 群系 cell(256xscale), 气候场, 粗排水, 全部 _M 常量,
比例量(0.72/2.0/2.4), 坡度门(双轴同缩不变式)

## B. 病灶修复清单 (FluvialRiverNetwork + DetailedRiverCarver, common 两个文件)
按格常量 → 按米, 用 metresPerBlock 在使用点换算 (L44/L451 现成范式):
- MAX_CHANNEL_RADIUS_PX=16 → 480m (L1187)
- MIN_CHANNEL_RADIUS_PX=0.26 → 7.8m (radiusPixels 公式内部项同基准处理)
- LAKE_BOWL_MIN/MAX_BLOCKS 2/12 → 60/360m (L451)
- LAKE_BOWL_MIN/MAX_RADIUS_PX 4/40 → 120/1200m (L453)
- FREEBOARD_MIN_BLOCKS=0.5 → 15m
- RIVER_BIOME_DILATION_BLOCKS=2 → 60m
- carve: 湖深帽 20 格→600m (L44), maximumCutBlocks→米 (L62), edge/centreDepth 修时读
- 换算基准取 s1 等价值 → s1 世界输出逐字节不变, 仅 s>1 变化
- 配套: ALGORITHM_VERSION 16→17 (HydrologyProvider L40, 缓存键含它, 老缓存自动失效重生成)
- 发布说明: s>1 存量世界新旧区块河不对缝
工作量评级: 一般/能干

## C. 永不动
WorldPipeline 模型平铺常数, 粗排水 CORE/HALO_LATENT, 算法内脏(MAX_FLAT_BLOCKS 等)

## D. 保持格/人类尺度
SURFACE_DENSITY_FALLOFF(结构适配), 结构/植被/交互距离, ReliefMap 渲染参数

## 小待查 (不阻塞)
- FeaturePlacer ELEVATION 门是世界 Y 还是模型米 (物理含义随档漂移?)
- CAVE_REGION_SIZE_BLOCKS=256 (同上)

## Q1 待 max 拍板
格数读法(推荐, D11=修河+文档+门槛, 群系零改动) vs 群系物理跨度也 x scale (动模型层, 地形-群系错配)