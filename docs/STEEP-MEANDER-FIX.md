# 山地河去蜿蜒设计稿（STEEP-MEANDER-FIX）

- 状态: 已部署TEST实例（2026-12-23 230.1.9.0, 旧230.1.8.0→.bak-v38）; 待max游戏内过目（山地直/平原不动/过渡带自然）+初值校准批改
- 拍板: 2026-12-22 23:57 max 原话"现实什么样就做什么样"（对形态问+衰减轴问的合并拍板）
- 前序: 五案结案 → 辫状河调研 → max 拍板"山地河去蜿蜒先做"

## 1 问题

引擎现状: 全坡度域同一套全幅蜿蜒（主频段 λ=11W, A=min(1.6W, 0.42谷宽); 第二频段 8W/0.25W 只用剩余谷宽预算）。山地陡坡河也全幅摆动, 现实不成立。

## 2 现实行为（设计目标）

- sinuosity（弯曲度=河长/直线长）随坡度连续下降, 山地段顺直或微弯（sinuosity 约 1.0-1.1）
- 蜿蜒波长 λ=11W 是跨坡度经验标度（Leopold scaling）, 与坡度无关 → 波长不动
- 衰减只作用振幅: R_min = λ^2 / (4·π^2·A), 振幅缩 → 弯曲半径增 → 弯变缓 → 河变直
  （设计笔记: 12-22 深夜曾判"只缩振幅=小半径急弯", 几何算反, 本稿更正; "振幅+波长同衰减"方案随之作废）
- 依据: Lazarus & Constantine 2013, PNAS 110(21):8447-8452（sinuosity 由阻力/坡度比控制, 20 河样本 ~88% 方差; 阻力项无数据, 吸收进阈值常数）; Montgomery & Buffington 1997, GSA Bull 109(5):596-611（山地河段形态分型; 摘要未直述"陡坡=顺直", 该句为分类的常识性推论, 证据力弱于前者）
- 衰减曲线数值无现成定律 → 方向有据, 数值自标定

## 3 设计

### 3.1 门函数

x = S · A_cell^-γ（S=该格局部坡度, A_cell=该格汇流格数, γ=流量指数, 默认 0.44 = Leopold-Wolman 1957 判别式系数的记忆值, 待核, config 可调; γ=0 退化为纯坡度判据）

gate: x ≤ x_low → 1（全幅蜿蜒）; x ≥ x_high → 0（直）; 中间 log-smoothstep

量纲算例（以 A=1 格为参考河）: A=100 格溪 x ≈ 0.132·S; 主流约 6000 格 x ≈ 0.022·S。取 x_high=0.01 时主流需 S≥0.46 才直 = 永不直——正确, 陡+大流量归辫状河管; 本门专管"陡+小"山地溪。

### 3.2 落点（shapeReaches, FRN L898 起 parallel loop 内）

- L934 后: physicalAmpM 乘 gate（K 之前, 物理空间）
- 第二频段同乘: 主频先乘 gate, 谷宽预算 = valleyBudget − physicalAmpM（已乘值）, band2 幅 = min(0.25W, 预算)·gate。gate 压主频腾出的预算 band2 也吃不到（它自己同乘）, 两频段能量比恒定
- 波长 L943 / L970 两处不动; 爬坡闸门 MEANDER_CLIMB_M 不动（振幅小 → 更少触发, 方向一致）

### 3.3 坡度源（顺序死结的解法）

数据流单向链: shapeReaches → shape → solveWaterLevels(P0) → reachSlope → channelDepths。真剖面坡度在蜿蜒阶段不存在。

- 解法A（倾向）: tangent 走链（L835-840 已有, 沿 downstream 走 tangentSteps 步找流向）端点高差 ÷ 欧氏距离 = 局部坡度; elevation[] 穿参进 shapeReaches（调用方 L685 在手）。山地原始面高差可靠; 平原噪声坡度远低于 x_low, 咬不到
- 解法B: reachSlope 前置——施工时读其签名, 若输入依赖 P0 profile 则死, 回 A

### 3.4 配置（自播种）

- river.meander_gate_enabled 默认 true
- river.meander_gate_slope_low 默认 0.002 / river.meander_gate_slope_high 默认 0.01（初猜保守, 部署校准轮收紧）
- river.meander_gate_flow_exp 默认 0.44
- 回退: enabled=false 或 low≥high → gate 恒 1 → 逐位等于现状; γ=0=纯坡度判据(门仍在, 大小河不分); low=0 在门内钳 1e-6(对数平滑需要正下界)

### 3.5 版本

ALGO 37→38, TileKey 入键（缓存自动重生成）, 230.1.9.0

## 4 标定与验收

- 部署第一轮: 测试图已知山地溪实测 S/A 分布 → 校准 x_low / x_high
- 探针: sinuosity 沿程量测, 对文献谱（山地 ~1.0-1.1, 平原 1.3+）
- 回归: 缓坡大河逐位不变（gate=1）
- max 游戏内过目: 山地直 / 平原不动 / 过渡带自然

## 5 风险

- 初值未标定: 保守初值只咬明显陡的河; 过咬/欠咬由校准轮回调
- 跨窗接缝: gate 随 S 沿链缓变, smoothAlongReach 4 遍平滑兜底
- 平原 DEM 噪声: 噪声坡度远低于 x_low 不咬; 极端单格抖动被沿程平滑吸收
- 陡坡大河不咬: 设计如此（辫状 Phase 1 同轴接棒）, 非缺陷

## 6 待批

1. 整体设计（§3）
2. 默认开关策略: 默认开+保守初值（押, 跟 v37 深度平滑先例一致） vs 默认关
3. 初猜数值授权: x_low=0.002 / x_high=0.01, 部署后校准轮收紧
