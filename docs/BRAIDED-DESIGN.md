# 辫状河设计稿 (BRAIDED-DESIGN.md)

2026-12-22, max 拍板"可以,都听你的"+本文档后按稿施工。
分支文档: RIVER-PHYSICS.md(物理评估) / HYDROLOGY.md §14(缺口清单) / RIVER-REDO.md(既往战史)。

## 0. 物理依据

河型判别(Leopold & Wolman 1957): 给定流量, 坡度超过某阈值→辫状(braided), 以下→曲流
(meandering)。判别线形式 S > C·Q^(-γ), 文献 γ≈0.44 附近。**精确常数我记忆不可靠,
一律以 Phase 0 探针对本生成器盘面标定为准**, 文献值只给量级先验。

三条理由本引擎特别适合:
1. 判别器是一行公式, 输入 A(accumulation 流量)与 S(reachSlope 坡度)全部现成;
2. 几何管线已"偏移作为输入"参数化——多线程=偏移场多份相位错开, stamp/updateChannelCell
   对中心线条数无感知(盘重叠 max 合并现成);
3. 本引擎哲学 = 形状律+统计放置(Leopold 学派), 辫状恰好可用同一哲学做: 判别器定域,
   噪声织辫, 不模拟过程。

明确不做: 输沙过程。辫状只做形状律, 与现有一致。

## 1. 三期切分

### Phase 0 — 探针(先行, 本稿附属): lab45-braided-gate.py

盘侧重建每河格 A/S, 判别线扫描, 触发域地图。**出口判据: 触发段全在无人区 → 降级停工
呈报; 触发段在玩家常走的流域(投诉河/B河一带) → 进 Phase 1。**

实现要点(全部已在脚本内):
- 盘 = 刻蚀后成品(elev=床面, ws=水位, mask≥140 河芯);
- 路由重建: D8 最陡下降(河槽内床面单调), 平地同高→大索引(与游戏 tie-break 同向),
  湖内成直线带 = 与游戏一致已知伪影;
- A = 格数×格面积×径流系数(默认 0.37, 附 0.18/0.56 敏感性), 对 B 河校准行 57.8km² 互检;
- S = 下游 10 步落差/弧长(近似 reachSlope 基线);
- 判别线: C 扫描(数量级跨三档), 每档报触发格数/百分比 + 缩图;
- 已知保真度缺口(脚本头注释列全): 湖段走湖底/盘边截断/径流系数均一。

### Phase 1 — 状态律(零几何, 正确性修复)

触发域内三件事:
1. **蜿蜒幅度→0**: 山地河本就不该按 λ=11W 蜿蜒, 现行律给所有河全幅蜿蜒 = 错。
   判别门 braidGate = smoothstep((S - C·A^-γ)/过渡宽) ∈ [0,1];
   shapeReaches 内 physicalAmpM *= (1-braidGate), 第二频段同乘;
2. **WDR 进辫状域**: 现行律陡坡端 S=0.19 时 WDR≈30, 辫状目标 40+。实现: WDR_BASE
   乘 (1 + braidWdrBoost·braidGate);
3. **深度相应变浅** = 2 的自动后果(深=W/WDR), 宽度律不动(辫状河更宽这条留 Phase 2 评估)。

新 config 键(全套进 TileKey 缓存身份, v31 八键先例):
- river.braided_slope_ref (C, 默认待探针标定)
- river.braided_flow_exp (γ, 默认 0.44)
- river.braided_transition (过渡带宽, S 相对量)
- river.braided_wdr_boost (WDR 增益, 默认待标定)
0 关闭路径: C=0 → braidGate 恒 0 → 逐位回退(与 ccs/ts 同款逃生门)。
ALGORITHM_VERSION 37→38。

### Phase 2 — 多线程织辫(几何手术, 独立评估后再批)

- 线程 k 中心线 = D8 链 + 垂直偏移 × sin(世界位置噪声 + k·2π/N), N=线程数;
- 盖章循环 N 次, 间距随 K 缩放(标定轴+1);
- 风险: 两平滑器(三通核/v34样条)的锚点机制按单偏移场设计, 线程"汇合点"非 D8 汇流,
  锚点可能误判 = 最大技术风险(扇形案五代战史的主战场就是这两个平滑器);
- config: river.braided_threads 默认 0 = 关(逐位回退)。

## 2. 风险清单(口头三盆冷水存档)

1. 收益子集限定: 辫状只在陡谷/冰水扇出现, 触发域可能全在无人区(Phase 0 出口判据);
2. 平滑器旧伤: Phase 2 的锚点/位移钳按单场设计;
3. K30 显示放大与线程间距打架: 间距不随 K 缩放则三辫并一胖河。

## 3. 施工顺序

Phase 0(探针) → 看图定夺 → Phase 1(状态律, ALGO38 一代) → 部署 TEST → max 游戏过目
→ Phase 2 独立设计稿再呈。Java 冻结纪律沿用: 每期动 Java 前本稿补实现细节终版。
## 拍板记录 (2026-12-22 23:45)
max原话1: "所以问题就一个按当初的计划这个辫状河如果太稀有,做了见不到就不做或推迟,现在就是a照做,b稀有度调高点,c细分,辫状河还是不做,别的做"
max原话2(更正): "不管稀有度,继续做,山地河去蜿蜒先做, c有没有现实依据?"

判决(以原话2为准): 辫状河不搁置, 继续做; 顺序 = 山地河去蜿蜒(正确性修复)先行 → 辫状河 Phase 1/2 随后。
去蜿蜒独立设计稿另立(STEEP-MEANDER-FIX.md), 批前 Java 冻结。
c 的现实依据已答 max: ①Montgomery & Buffington 山地河段分类(陡坡=cascade/step-pool/plane-bed, 顺直或微弯; 具体年份/拼写待核实) ②坡度-弯曲度经验反比(文献记不准, 不报数字) ③自洽论证: 陡坡河落辫状或顺直分支都不是单股蜿蜒 → 去蜿蜒独立于辫状成立。
边界: 基岩下切蜿蜒属继承/构造, 引擎无继承机制不构成反例; 幅度随坡度衰减的函数形式文献无定律, 方向有据数值自标定。
设计取向: 去蜿蜒门与辫状判别器共用同一轴(S·A^-γ), 辫状复活时同门加 boost。

## Phase 0 现实标定结论 (2026-12-23)

### 文献换算

van den Berg 1995 特定水流功率判别式, 换算到引擎坐标系 (C 的单位 = 游戏流量坐标):

- 满岸流量 Q ≈ 0.3·A^0.8 (温带气候径流系数 c = 0.3)
- 参考河宽 w_ref = 4.7·Q^0.5 (沙质河床系数)
- 蜿蜒上限 C ≈ 0.048; 砾石辫状下限 C ≈ 0.096
- 参数空间 0.06-0.14: 三轴不确定性相乘 (c ×2, 河宽系数 ×1.57, 阈值 ×3)

### 锚盘判决 (seed 1126494689799406009, v37 盘, ω 单位 W/m²)

- 投诉大河 ω=25-30: 深蜿蜒, 现貌即现实, 全标定安全
- B 河 ω=42-47: 过渡带下沿, 中心值单股, 湿端 0.068 辫其陡段
- 东南大河 ω=31-58: 蜿蜒
- 山溪峡谷 ω≈220: 砾石辫状下限的 2 倍, 全参数空间稳定辫状

山溪是全图唯一现实强制辫状域, 与 v38 去蜿蜒门叠加自洽: 直 + 宽浅 + 辫纹理。

### C=0.09 的性质: 占位

0.09 中心值 = "砾石床 + 温带气候"的世界观假设, 效果 = 山溪辫 + B 河单股。
争议点: B 河恰骑在过渡带下沿, 0.09 (单股) 与 0.068 (陡段入辫) 在文献数据集里
都合法——原始数据集里同一河流跨线存在 (Leopold & Wolman 1957 的 Chippewa 河),
Eaton-Church-Millar 一系把辫状定性为"本质不稳定的形态", 蜿蜒↔辫状之间是真实
过渡带, 带内同一条河可以在两态间翻转。判别线本身也是对现实动力学终态的事后
拟合, 不是物理定律。

### 为什么只能占位: 上游系统缺三个自由度

现实判别式是四自由度系统: 气候径流系数 c / 床沙粒径 D50 / 河岸强度 / 输沙历史。
本引擎只有 坡度 × 流量 一根轴:

- c (气候): 无气候层。现成代理 = biome 湿度分组, 从未接入
- D50 (床沙): 无地质层, 且循环依赖——床沙是辫状的"结果", 判别式却要它做"输入"。
  代理 = biome + 坡度先验, 需建地质层
- 河岸强度: 无对应系统。现成代理 = 方块硬度 / biome 植被, 从未接入
- 输沙历史: 本设计哲学明确不做输沙过程 (§0), 永久缺位

0.06-0.14 的宽度就是被丢掉的三个自由度在引擎坐标里的投影。

### 要往下做, 前置是什么

给生成器补气候/地质上游层, 让四自由度至少三维有代理:

1. biome 湿度 → c
2. 地质层 → D50 先验
3. 植被/方块硬度 → 河岸强度
4. 判别器从单参数静态判 → 多参数 (或动态收敛)

做完这些, C 才能从假设值变成可测参数; 做不完, 0.09 就是这个无雨世界的气候
国籍声明。注意: 若 c 接 biome 成真参数, 它按物理应该进宽度/深度律 (同样面积
湿润区产水多, 河该更宽更深), 那是把眼标几何连根拔起重新锚定, 全部标定验收
重开——所以这是 Phase 1 之上的又一层工程, 不是改一个常数的事。

## Phase 1 实装设计（终版呈批, 2026-12-23）

max 立项原话"辫状河还没干呢当然干辫状河", 推翻上文"Phase 1/2 搁置等上游系统"的判断
（搁置前提是 C 无法脱离上游系统成为真参数, 但 C=0.09 占位 + WDR 状态律本身不依赖上游
系统, 单独成立——上游系统只影响 C 的取值精度, 不影响门的接线）。

### 1. 地基现状：v38 已铺完的东西

v38 去河曲门（9139271, STEEP-MEANDER-FIX.md）的施工恰好是辫状门的全部前置：

- 判别轴值计算：S·A^-γ（γ=flow_exp, 默认 0.44）——辫状门同一根轴, commit 原话
  "留给未来辫状河判别器同轴 S·A^-γ 接棒";
- 走链 slope 采集：tangent 走链 240m 端点高差÷欧氏累计步长（FRN L829-887）,
  绕开 shape→P0→reachSlope 单向链死结——辫状门直接复用;
- 配置键骨架：river.meander_gate_* 四键进 Config + TileKey 缓存身份的通道;
- 缓存身份升级链路：ALGO 37→38 / FORMAT 12→13 的施工模板（HP 七落点）。

Phase 1 新增量 = FRN 一处 gate 计算（v38 gate 旁）+ WDR 函数一处乘 + Config 2-3 键
+ 缓存身份 + properties 激活预留键。比 v38 小（v38 要新建走链采集, 本次全复用）。

### 2. 门形态：log 比值空间 smoothstep

辫状判别线 S = C·A^-γ（van den Berg 换算, Phase 0 标定 C=0.09 占位）。
定义无量纲轴值 ratio = S·A^γ / C, ratio ≥ 1 即入辫状域。

gate 形态（log 比值空间, 与 v38 门同在 log 空间但阈值结构不同）：

    braidedGate = smoothstep( (log(ratio) - 0) / log(transition) )

- v38 门阈值是 log 空间常数（slope_low/high 固定）;
- 辫状门阈值随 A 变（C·A^-γ）, 所以不能照抄 v38 结构, 用 log(ratio) 对 0 的
  偏离除以 log(transition) 带宽;
- transition 是比值带宽（如 1.5 = 阈值 ±50% 过渡带）, 锚盘轴值跨数量级
  （C_needed 0.027~0.15）, log 空间平滑数值稳定。

0 关闭路径：boost=0 → gate 计算短路或 gate×0 → 逐位 v38 回退。C 键已在
properties 模板注释块占位（river.braided_slope_ref=0.09）, 实装激活成真键。

### 3. 范围决策 A：幅度项归 v38, Phase 1 只做 WDR boost

原文 Phase 1 三件事（幅度→0 / WDR boost / 深度浅）。v38 落地后幅度项职责已被
v38 门承担（山溪超 meander slope_high 已走直）。两扇门再相乘 ×(1-meanderGate)
×(1-braidedGate) 是两门干一件事, 冗余且调试时效果不可分。

本稿收窄：Phase 1 实装 = WDR boost 单项。深度变浅是 WDR boost 的自动后果
（深 = W/WDR）, 不是独立施工项。幅度压制完全归 v38 门, 辫状门不碰 shapeReaches。

物理后果：过渡带河（B 河陡段湿端, 判别轴恰骑线）保持 v38 幅度 × WDR boost =
宽浅蜿蜒河, 现实过渡带存在此形态（辫状前体）。若 max 要按原文三项做, 幅度项
一行待命（×(1-braidedGate), 接线点 v38 双频段同乘处旁）。

### 4. 配置键决策 B：γ 共享 v38 键

braided_flow_exp 与 meander_gate_flow_exp 语义完全相同（同一根判别轴的指数）。
两个不同 γ = 特判来源（同一条河两扇门用不同的轴, 轴值对不上）。

本稿：共享 river.meander_gate_flow_exp（改名或保留原名, 施工时定）,
braided 不另设 γ 键。键清单：

- river.braided_slope_ref（C, 默认 0.09, 激活现有预留键）
- river.braided_transition（比值带宽, 默认 1.5, 待施工标定）
- river.braided_wdr_boost（WDR 增益, 默认待施工标定, 目标辫状域 WDR 40+）
- （γ 共享 meander_gate_flow_exp, 不新增）

三键全进 TileKey 缓存身份（v38 四键先例）。

### 5. WDR boost 乘序决策 C：律后地板前

现行 WDR 律（轮 387-394 读码）：20×(A/100)^0.1×(S/0.05)^0.3, v36 套
Math.max(8, WDR) 地板（bank stability 下限）。

乘序两案：
- 甲（本稿押）：WDR_final = max(8, WDR_law × (1 + boost·gate))——律值先乘
  boost 再过地板。辫状域 WDR 40+ 远超地板不受钳, 地板继续兜底非辫状段。
- 乙：WDR_final = max(8, WDR_law) × (1 + boost·gate)——地板后乘, 辫状域
  WDR 封顶 8×(1+boost), 到 40+ 需 boost=4, 非辫状段也被 boost 拉高（gate=0
  时无害但语义错）。

物理语义：辫状判据抬高的是 WDR 期望值本身（律的输入端）, 地板是岸坡稳定
兜底（律的输出端钳位）, boost 属于输入端 → 甲。施工时读码钉死调用处后按甲
实施, 若调用处结构与预期不符回呈。

### 6. 缓存身份与版本

- ALGORITHM_VERSION 38 → 39
- FORMAT_VERSION 13 → 14
- TileKey 新增字段：braided_slope_ref / braided_transition / braided_wdr_boost
  （三字段; γ 共享不新增）
- HP 七落点施工模板照 v38（TileKey+pb+drs+校验写入路径）

### 7. 部署验收协议

锚盘判决下 C=0.09 的预期分布（Phase 0 标定结论）：

- 锚河（投诉大河, C_needed=0.027）: gate=0, 逐位 v38 不变——五案验收河安全;
- B 河（0.027-0.047）: gate=0, 单股不动;
- 东南大河（0.06-0.085）: gate=0~边缘, 基本不动;
- 山溪峡谷（0.05-0.15+, ω≈220）: 部分段 gate>0, WDR 拉高变浅——唯一可见变化。

验收 = ①锚河逐位不变（盘侧 v38 vs v39 差分） ②山溪段深度变浅+宽度不变
（WDR 不碰宽度律） ③max 游戏内过目（山溪直+宽浅= v38+Phase1 合成观感）。

遥测校准挂账沿用 Phase 0 结论：探针床面 D8 坡 vs 游戏中心线 reach 坡差
1.5-1.7x, 部署时用门遥测校绝对 C 值（校准行日志 grep braidedGate 分布）。

### 8. 待钉点（施工前读码, 不猜）

- widthDepthRatio 调用处确切形态（逐 reach 函数调用 vs 瓦片聚合; boost 接线
  点与 gate 传参路径）——轮 387 读过签名 depth=max(0.3, W/WDR(A,S)),
  施工时钉调用处;
- braidedGate 计算点与 v38 gate 的相对位置（同函数旁 vs 独立 pass）;
- γ 键改名与否（共享键名语义对玩家是否清晰, 受众意识: properties 面向玩家）。

### 9. 风险

- 深度地板 0.3m 托底: 辫状域 WDR 40+ 时大河深=0.3m 贴地板, ×G15=0.9 显示格
  （非大河, 山溪 W 小, W/40 更小）→ 辫状纹理主要靠 K30 宽度放大体现, 深度
  浅是物理特征不是 bug; 部署后观感由 max 裁决;
- boost 与 v36 地板交互已证无冲突（§5 甲案）;
- 湖链无交互已证（WDR boost 只碰 dc 律, 湖深链 G-free, 轮 397/402）;
- 遥测绝对值差 1.5-1.7x 挂账, 部署时校。

### 10. 施工顺序

本稿批 → 待钉三处读码 → FRN+Config+HP 施工 → compileJava → 部署 TEST
→ 盘侧差分验收（锚河逐位不变） → max 游戏过目 → commit。

当前状态
Phase 1 完成 (v39, 2026-12-23 施工): 判别门已接入 WDR 深度律。Config 三键
激活 (braided_slope_ref=0.09 / braided_transition=1.5 / braided_wdr_boost=1.2,
γ 共享 river.meander_gate_flow_exp), 缓存身份 ALGO 38→39 / FORMAT 13→14,
版本 230.1.10.0, 构建绿, 已部署 TEST 实例。构造性逐位不变: 锚河 gate=0 为
IEEE 恒等 (×1.0f); 山溪律深 0.05-0.15m 多贴 0.3m 地板, boost 后仍贴地板 →
max 判决 "不可见那就是不用验收, 该咋干咋干", 本种子差分/游戏过目豁免。
逃生门: braided_wdr_boost=0 或 braided_slope_ref=0 = 逐位 v38。Phase 2 (织辫:
多股分流/心滩) 未动, 等 max 发令。遥测校准挂账: 部署后游戏日志 grep 校准行
gate 分布, 校 C 绝对值 (探针 D8 坡域 vs reachSlope 域差 1.5-1.7x)。
Phase 1 施工记录 (v39, 2026-12-23)
max 判词链: 立项 "辫状河还没干呢当然干辫状河" (推翻 Phase 1/2 搁置判断,
依据=门+WDR 状态律不依赖上游系统, 上游只影响 C 的取值精度); 批设计稿
"行,听你的"; 0.3m 地板问题呈报后 "不可见那就是不用验收,该咋干咋干"。
施工偏离设计稿两处 (均已呈报定案):
braidedWdrBoost 默认 1.2 (设计稿标 "待施工标定", 定案依据=辫状域主导
的小陡溪律 WDR≈18, 18×2.2≈40 达标);
widthDepthRatio 纯函数化 (签名加 braidedGate+braidedWdrBoost 两参,
弃设计稿 "静态 hoist 字段" 备选=HydrologyParallel 并行深度道的线程
可见性风险)。
落盘五文件: Config 三键常量+getter; FRN 四处 (widthDepthRatio 纯函数 /
braidedGate 静态函数 / channelDepths 逐格门 / 校准 log 同门一致性);
HP 六处 (ALGO 39 / FORMAT 14 / TileKey 三浮点 / 读写盘各三浮点);
properties 三键激活 (预留块注释改实装说明, 双语); gradle 版本号。
两门 slope 域定案: v38 门=tangent 走链 (shapeReaches 阶段 P0 未存),
辫状门=reachSlope (channelDepths 阶段, C=0.09 标定域); 同一物理判据两个
测量域, 各域标定不冲突。
构建: :forge:build 8m47s 绿 (裸 build 触发 fabric loom 下载, 带 loader
前缀只配 forge); 部署 TEST mods, v38 jar 转 .bak-v39。


## Phase 2 — 多股织辫·实现细节终版 (v40 施工稿, 2026-12-24, 同日几何修正 + 动态股数判决)

> 上方 L57-61 骨架保留为历史; 本节为终版, Java 冻结纪律: 施工以本节为准.
> 修正记录 1: 首版遏制律 A_max = r(1−N^-0.4) 把股带锁进主章足迹, 复查发现与可见辫形互斥 — 诚实股宽 (母×(1/N)^0.4 ≈ 0.64r, N=3) 在足迹 (±r) 内的最大分离 (~0.53r) 永远小于 2·R_t (~1.29r), 股永重叠 → 心滩永不干露, 织辫退化成宽浅带. 修正: 谷底预算遏制, 股带可越过主章足迹到 2-3× 河宽.
> 修正记录 2 (max 判决 2026-12-24, 原话: "所以说他应该由条件决定而不是填多少就是多少"): 股数由容纳量条件实时导出, 定数否决. 连续 N + 逐股 smoothstep 淡入取代整数股数; braided_threads 语义改为上限.
> 修正记录 3 (施工同步 2026-12-24, 施工后回写): 施工落地与稿三处出入, 以代码事实为准回写本节: ① 预算 pass 不进 shapeReaches — 门校准域 reachSlope 定义在 P0 剖面, P0 又依赖 shapeReaches 输出, shapeReaches 执行时门还没算出来 (鸡生蛋死锁), 落在 channelDepths 后独立 pass braidedBudgets (channelDepths 把门持久化到 gateOut, pass 读门现算左右预算); ② 恒等路径 = weaveChannelSample 入口 g ≤ 0 早退直调母章 stamp (分支即出口, 参数表与 v39 采样调用逐项一致), 乘法链恒等式降为第二道防线, "全程无分支" 表述作废; ③ 穿参形态 = record BraidedField 单参 (gate / leftPx / rightPx / threads / amplitude / wavelength / minWavelengthPx), pixelSizeM 同行随参, 非散场闭包.

### 架构判决: 盖层织辫 (stamp-layer weaving)

管线 (v39 + v40 织辫插入): shapeReaches [v40: floorPx 随记录新增带出 — 计算本就有, 只多带一列] → channelDepths [辫状门在此; v40: gateOut 持久化] → P1 水位 → 三通核 → v34 样条 → 支流整形 → 逐河格 rasterizeChannelSegment [v40: braided != null 走 weaveChannelSample, null 走 v39 原路] → stampChannelPoint. 织辫预算 pass braidedBudgets = 独立一步, 不嵌入任何既有阶段: 位置在 channelDepths 之后 (要 gateOut) / rasterizeChannelSegment 之前 (要喂 BraidedField).

织辫插入点 = rasterizeChannelSegment 的 Hermite 采样循环: 每采样点调 weaveChannelSample, 织辫章内部按活跃股逐股调 stampChannelPoint (主股 + 侧股), 各带垂直偏移与份额缩放的 radius/depth. stampChannelPoint 签名零改动; 新持久场打包为 record BraidedField (gate / leftPx / rightPx / threads / amplitudeWidths / wavelengthWidths / minWavelengthPx) 单参穿给 rasterizeChannelSegment (pixelSizeM 同行, 股半径地板要米制), 织辫章内部展开; channelRadius 预拷的 belt-and-suspenders 先例保留 — 门 > 0 格跳过预拷 (见预拷门控).

两平滑器 (三通核 / v34 样条) 零改动: 它们见的仍是单中心线 (样条之后才织辫), 汇流锚点照常钉主线. 股"汇合点"只存在于盖章足迹交叠 — max-merge 单调性 (FRN L1904-08: profile/load/valley 只增) 天然吸收, 零新合并逻辑. 设计骨架的几何层方案否决 (N 倍平滑 + 锚点误判风险, 扇形案五代战史主战场).

### 股模型 (动态股数, 流量守恒的等比缩影)

- 容纳量公式: N = clamp(1 + g·(B/W − 1) / s, 1, braided_threads).
  B = braidLeftPx + braidRightPx (谷底预算和, K 缩放格 px); W = 2 × displayRadius (显示河宽, 同域) → B/W 无量纲, K 在分子分母约分, 放大镜下 N 不变; s ≈ 1.5 内部常数 (一股约占 1.5W 带位, 对应真实辫带 ~65% 湿地率; 不提键, 避免键爆炸).
  边界行为: B/W ≤ 1 (窄峡, 谷底刚容河或更紧) → N = 1 单股, 与预算钳位移双保险同判; B/W = 4 → N = 3; B/W = 7 → N = 5 (cap=3 时钳 3, 宽谷尾要 5+ 股调 braided_threads).
- 侧股份额: f_k = (g/N) · smoothstep(clamp01(N − k)), k = 1..braided_threads−1; 主股 f_0 = 1 − Σ f_k.
  f_k 沿 N 连续淡入淡出 (N 过 k 那道坎时 smoothstep 抹平), 无整数跳变. floor(N) 取整版否决: 谷宽微变 → 股数闪烁, 扇形案病灶类.
  主股下界: Σ f_k ≤ g·(cap−1)/N ≤ (cap−1)/N, cap=3 时 f_0 ≥ 1/3 > 0 — 主股不灭, 中心线连续.
- 相位槽固定 k/braided_threads: 股淡入淡出不重排其他股相位, 跨 tile 确定性 (cap 来自配置, 恒定).
- 逐采样点 N 平滑性: N 依赖 B (预算场 smoothAlongReach×4) / g (log-smoothstep 门) / W (宽度律 + 样条) 三个全连续场 → N 沿采样链连续.
- 跳过判据: 股半径 = 母 × f^0.4 < MIN_CHANNEL_RADIUS_M 地板 → 该股跳过 (radiusPixels 地板同源, f=0 → 半径 0 必跳).
- 缩放幂: 宽度律 W ∝ Q^0.4 且 D = W/WDR → 股 = 母截面的等比缩影: 股半径 = 母 × f^0.4, 股深度 = 母 × f^0.4 (W/D 保持; 辫状域 WDR boost 由 v39 已抬, 股继承).
- 湿面积检查: 活跃股合计湿面积 ≈ Σf^0.4 · 母面积, N=3 满份额时 ~1.25× — 同流量下流速 ~0.8×, 砾石床摩阻上升, 物理方向正确.
- 股的 flow 参数传母流量: stampChannelPoint 内 flow 只喂 normalizedLoad (遮罩/群系通道), 几何全在 radius/depth 参数 → 遮罩/群系层零扰动, Phase 2 纯几何手术.
- 逃生门 (构造性逐位回退, 施工落地两级): 配置级 — braided_threads ≤ 1 → braided = null → 主循环走 v39 原路分支 (stampChannelPoint 直调, 逐位 v39); 门级 — threads > 1 但此处 g = 0 → weaveChannelSample 入口 g ≤ 0 早退, 直调 stampChannelPoint, 参数表与 v39 采样调用逐项一致, 分支即出口. 早退内的乘法链 (g = 0 → N = 1; f_k = 0 × smoothstep = +0.0f; f_0 = 1 − Σ(+0.0f) = 1.0f IEEE; 股半径 ×pow(1.0f, 0.4) = ×1.0f; Δ = g × … = ×0.0f → 主章位置 = 中心 + perp×0.0f) 保留为第二道防线, 非依赖路径 — 早退方案同样逐位 (两条路径执行同一 stamp 调用) 且更省 (跳过整段 sin/pow), "全程无分支" 原表述作废.

### 股几何与谷底预算

- 位移 (全股参与编织, 无特权主股): Δ_k = g · s · sin(2π(φ + k/cap)), k = 0..cap−1; φ = smoothValueNoise(辫专用种子, i0 + 采样行, j0 + 采样列, λ_px) — v31 岸调制同款世界坐标采样, 跨窗确定.
- 逐侧钳位: s = clamp(min(振幅需求, 该侧预算 − R_t), ≥0); Δ>0 用右预算, Δ<0 用左预算; R_t = 该股显示半径. 股缘 (|Δ|+R_t) 恰好贴预算界.
- 振幅需求 = river.braided_thread_amplitude_widths × W显示; λ_px = river.braided_thread_wavelength_widths × W显示 (W显示 = 2 × radius × K, 格 px, 与 v28 蜿蜒波长同约定); λ_px < river.meander_min_wavelength_px → 振幅归零 (网格不可解像, 小河诚实降级).
- 谷底预算 (独立 pass braidedBudgets — channelDepths 之后读 gateOut 现算, rasterizeChannelSegment 之前喂入; 仅门 > 0 格计算, 域稀有, 成本可忽略; 单位与 v28/v29 蜿蜒偏移场同约定, K 缩放格 px. 施工判决: 不能进 shapeReaches — 门校准域 reachSlope 定义在 P0 剖面上, P0 又依赖 shapeReaches 输出, shapeReaches 执行时门还没算出来, 鸡生蛋死锁, 故 channelDepths 算完门持久化, 预算事后独立算):
  rawLeft/Right = min(beltFrac(g) × floorPx × K, scanValleySide(±perp, MEANDER_CLIMB_M × K 的爬升界)) − |该格实际蜿蜒偏移|;
  beltFrac(g) = lerp(river.braided_belt_fraction_min, 1.0, g) — g 加权动态分数 (max 拍板 2026-12-24, 原话: 这个braided_belt_fraction不应该动态吗,现实是什么样的 / 行,干吧). 现实主控 = 谷宽约束 / 推移质供给 / 流量变率, 均非固定谷底占比; 引擎代理 = g (坡度流量功率, 深辫段 = 高能 = 铺满). 文献: 辫状河占满自身辫带 >50%, 单股 ~1%; 静态 0.42 系河曲带启发式借值, 无辫状河文献依据, 弃.
  再 smoothAlongReach 4 遍去毛刺 → braidLeftPx / braidRightPx.
  预算共享语义 (v32 第二频带先例): 去蜿蜒门与辫状门共轴, 辫状域方向上蜿蜒被压 → 预算富余; 过渡带按实扣 |蜿蜒偏移|, 两门阈值是否精确对齐都不影响正确性.
- 涌现行为 (零特判): 宽砾石谷 → beltFrac(g)·floorPx 大 → B/W 大 → N 高 + 相邻股分离 > 2·R_t → 干心滩露头; 窄峡 → B/W ≤ 1 → N = 1 且预算钳死位移 → 单股贴中线 — 基岩峡不容辫, 物理上真. (阈值随 g 滑动: 静态 0.42 时代的 5r/2.8r 示意数字作废; 同一条谷, 深辫段比边缘段铺得开.)
- K 自洽: 预算/振幅/波长/股半径全部在同一 K 缩放格 px 约定下, B/W 无量纲 → 放大镜下辫形比例与 N 都不变 (骨架风险 3 "K30 打架" 关闭).
- 切线/岸调制: 股共享母切线; v31 岸噪声按各股章心独立采样 (涌现).

### 心滩 (构造性论证)

章只增不减 → 无章格 = 谷底原面; 股沟被章刻蚀低于水面 depth → 心滩 = 股间无章格自动高出沟底. 链格本身可以是滩 (股摆开时中心线无章). 零心滩专用逻辑.

### 预拷门控 (FRN L744-746)

门 > 0 的河格跳过 channelRadius/channelDepth 预拷, 让盖章 max-merge 写股值; 否则 D8 链线格保留母深度, 织辫后旧中心线位置留深槽. 门 = 0 格照旧预拷 (逐位不变). 滩格无人盖章 → channelDepth 保持 0 → 刻蚀器跳过 → 干滩 (消费语义已闭环: profile=0 → 刻蚀 0 且不挂水, 见验证计划).

### 配置 + 缓存身份

- 新键: river.braided_threads (int, 默认 3 = 上限, 0/1 = 关, 上限 8; 物理容纳量在域内通常 ≤3, 宽谷尾要 5+ 股才需上调), river.braided_thread_amplitude_widths (float, 默认 1.0), river.braided_thread_wavelength_widths (float, 默认 6.0), river.braided_belt_fraction_min (float, 默认 0.25, g 加权动态分数的下限; 上限物理即 1.0, 不给键). 落盘 common/src/main/resources/terrain-diffusion-mc.properties (v39 键同文件, 双语注释惯例).
- 复用 v39 的 C / transition / boost / γ — 股只在门 > 0 处活动, 判别域不变.
- HydrologyProvider: ALGORITHM_VERSION 39→40, DISK_FORMAT_VERSION 14→15 (identity 块 +1 int +3 float), TileKey 四新字段 + 读写盘对应扩, 版本 230.1.10.0 → 230.1.11.0 (仅 versions/1.20.1/gradle.properties; 1.21.x 树 2.3.0 不动).

### 性能

章调用按 cap 顶格循环, 实际写入按活跃股 (份额地板跳过) — 窄谷只有 1-2 股活动, cap 调高不增加窄谷成本. 满份额股足迹合计 ≈ N^0.2 × 单章 (~1.25×, N=3, 谷影响带同扩); 辫状域 = 陡山溪 (稀有) → 全局影响微小. 既有条带锁吸收纯增量; max-merge 交换律保线程调度确定性. 增量归属 (施工后): shapeReaches = 零 (floorPx 计算本就有, 记录只多带一列); braidedBudgets pass = 门 > 0 格两次 scanValleySide + 两场 smoothAlongReach (沿河位置链 pass 内自建, 构法同 shapeReaches); weaveChannelSample = 活跃股次 stamp 调用.

### 施工警示

- 位移方向与左右预算的正负映射 (施工已对齐): braidedBudgets 与 weaveChannelSample 同用 perp = (−tC, tR), 正 Δ = 正 perp 方向 = 右侧预算 — 预算扫描与股位移同一法向, 自洽; 母章 stamp 内部侧判 n = (tR, −tC) 不动, 织辫不依赖它. (原警示保留: 若两 pass 法向接反, 非对称谷会钳错侧, 游戏过目可见.)
- 施工改判: 恒等路径 = weaveChannelSample 入口 g ≤ 0 早退直调母章 stamp (与 v39 采样调用逐参数一致) — 分支即出口; 早退内的乘法链恒等式 (×1.0f / +perp×0.0f / f_k = 0×smoothstep) 保留为第二道防线. 原稿 "恒等必须走乘法" 表述作废, 以本条为准 — 两者都逐位, 早退更干净更省.
- N 每采样点现算, 依赖预算/门/宽三场连续性 — 三场平滑已在前置 pass 保证, 织辫循环内禁止对 N 取整或钳到离散档 (跳变源).
- 钳位下限 0: 预算 < R_t 时该侧振幅归零 (股退回中线的宽浅带).

### 验证计划

构建绿 → TEST 实例换 jar → max 短飞门 > 0 域 (山溪峡谷 + 宽砾石谷两档, C 域 0.05-0.15) 过目: 看 N 沿谷宽变化 / 股分离 / 干心滩 / 窄峡退化四档. 盘差分: 非辫状 tile 逐位 v39 (g=0 构造性). 开放验证点已闭环 (2026-12-24 侦察): 刻蚀器 depthBlocks = centreDepth × G × profile^0.7 - 滩格 profile=0 → 0 → 不刻蚀; 湿遮罩/水位平滑同以 profile 门控 → 滩格不挂水 (干滩成立). 股深被刻蚀器 0.3m 地板 (DetailedRiverCarver L85) 托住, 股沟与母等深分离无碍.

### 评级

中等 / 麻烦点干. 改动面 = v39 同款四件套 (FRN / Config / HP / properties) + 版本号; 新增三持久场 + 预算扫描 + 动态 N 公式, 无新子系统.

### max 决策点

1. [已拍 2026-12-24] 股数由条件决定 (max 原话: "所以说他应该由条件决定而不是填多少就是多少") → 动态 N 进稿, braided_threads 变上限语义.
2. [已拍 2026-12-24] 独立键 + 动态分数 (max 原话: 这个braided_belt_fraction不应该动态吗,现实是什么样的 → 行,干吧): 键 = braided_belt_fraction_min (默认 0.25), 分数 = lerp(min, 1.0, g); 独立于 meander_valley_fraction, 辫带/河曲带两系统解耦.
3. [已拍 2026-12-24 开工] max 原话: 行,干吧. 按本节施工, 施工中若发现与本节冲突的代码事实, 停下来改稿再动.


### 施工状态 (2026-12-24)

v40 已按本节施工完成: commit 54aba1a (FRN / HydrologyProvider / Config / properties + gradle 230.1.11.0, +327/−22); 构建绿 4m25s (构建机 DNS 抖动, --offline 走本地缓存兜底); TEST 实例已换 jar (v39 转 .bak-v40 备份). 修正记录 3 的三处出入已回写本节. 待办: max 游戏内过目 — 门 > 0 域两档 (山溪峡谷: 退化单股贴中线 / 宽砾石谷: 2-3 股 + 干心滩), C 域 0.05-0.15.

---

## Phase 2.5 容量方程重构 (2026-12-24, max 判决)

max 否决 v40 股数律, 原话: "一个正常的系统要靠上限才能正常运行吗,这是算法有问题,上限和下限的意义是超出这个范围会出错"。

v40 的 N = clamp(1 + g*(B/W - 1)/1.5, 1, cap) 是无界经验式, 全靠 braided_threads 钳位收尾 - 钳位在替公式背锅。一个靠上限维持体面的算法本身就是缺陷算法: 上限只应在"超出即出错"的病态场景存在, 正常地形永不触碰。

### 股数方程 (替换经验式+钳位)

N 由容量约束解出, 不再钳位:

- 需求 (display px): demand = W + g*(B - W), W = 母河显示宽 (2*displayRadius), B = 谷底预算 (leftPx+rightPx)。能量加权: g -> 0 时 demand -> W -> N -> 1 连续退化 (修掉 v40 小 g 细纱股失控); g = 1 用满谷。
- 占用 (display px): LHS(N) = W*[f0^0.4 + sum_k fk^0.4] + b*sum_k fade_k
  - f_k = (g/N)*smoothstep(clamp01(N-k)), v40 份额律不动 (侧股随 N 连续淡入)
  - f_0 = 1 - sum f_k (流量份额守恒; 半径解不出的股跳过, 份额回主股)
  - b = BRAIDED_BAR_MIN_PX = 1.0 px: 每个活跃侧股一条最小干滩。这是辫状河的定义性约束 (股间露干滩才算辫状), v40 完全缺失。
  - 跳过判据与盖章循环同一条 (scale*sectionRadius < 最小河渠半径地板)。方程 (braidLoad) 在连续域解 N, 不判地板; 盖章侧按地板跳过不可画的股, 份额退回主股 — 低分辨率/小河下两者活跃集可以不一致 (探针 675 样本 29.5% 有股被跳), 这是预期行为: 方程说 "想要几股", 地板说 "画得出几股", 画不出就诚实退单股 (欠填方向优雅降级)。把地板塞进方程已验证否决: LHS 失去单调性 (老股跌破地板被踢出, 负载阶跃下降), 二分根基不存; 全股不可画时 load ≡ W 成平台, 保险丝分支会把 1.5px 小河解成 N=fuse。
- LHS 单调递增 (宽度项非减 + 滩项严格增) -> demand > W 时二分 16 次, 唯一根, 天然有界, 无人拍数字。
- braided_threads 降级为保险丝: LHS(cap) < demand 时 N = cap, 谷要的比保险丝多, 欠填 = 滩自动比 b 宽 (优雅降级)。默认 24, 钳 0..64, 正常地形碰不到。

### 槽位几何 (替换 v40 sin 相位槽)

v40 股位 = sin(2*pi*(phase + k/cap)) 有两个病: 相位均匀时 sin 值域往两端聚堆 (反正弦分布), N 大时两侧堆股中间空; cap >> N 时活跃股相位挤在窄带 (v40 潜伏缺陷, cap=3 时未显)。

- 主股槽 0 = 中心线; 侧股 k 奇数右 / 偶数左, 交替向外铺槽。
- 槽位 (股中心距中心线, display px): slot_k = R_main + b + R_k + sum(同侧更内股 j: 2*R_j + b)。
- 侧压缩: c_side = min(1, budget_side / D_side), 整侧等比。demand <= B 保证对称谷零压缩; 不对称谷的约束侧股合并成带 - 谷壁挤压的物理表现。
- 摆动: delta_k = slot_k + sway_k*sin(theta_k), sway_k = sway_fraction * d_k (d_k = 与同侧邻股的槽距); theta_k = 2*pi*(noise + 0.5*(sideIndex mod 2)) - 同侧相邻反相, 周期性合流 (滩淹成深水道) 与展开 (滩加宽), 编织动力学涌现, 零特判。
- 摆动钳制 <= budget_side - slot_k - R_k (沿 v40 预算边界纪律, 负值钳 0 = 该股不摆)。
- 主股摆动乘 smoothstep(clamp01(N-1)) 再乘辫存在门 (活跃侧股数 > 0 ? 1 : 0): N=1 时摆 0, 与 v39 逐位一致 (构造性恒等); 半径地板把侧股全部跳过时 (低分辨率/小母河: 方程 N > 1 而盖章只剩主股) 摆同样归 0 — 摆动是股间相互作用, 无侧股就无辫, 无辫不摆 (2026-12-24 max 拍板 A案)。门与盖章跳过判据读同一个活跃集 (侧股循环盖章计数); g→0 恒等路径两项同为 0, 构造性恒等不变; 摆动块随之移到侧股循环之后 (活跃数此刻才存在), 循环不触碰其任何输入, 常规路径数值与原位计算逐位相同。
- 编织波长 < meander_min_wavelength_px 时摆 0 (v40 解像度纪律沿用, 小河诚实单股)。

### 键语义变更

| 键 | v40 | Phase 2.5 |
|---|---|---|
| river.braided_threads | 形态上限, 默认 3, 钳 0..8 | 保险丝, 默认 24, 钳 0..64; 0/1 = 织辫关 (逐位 v39) |
| river.braided_thread_amplitude_widths | 摆动幅度 (显示河宽倍数), 默认 1.0 | 退役 |
| river.braided_thread_sway_fraction | - | 摆动幅度 = 槽距分数, 默认 0.35, 钳 0..0.5 (0.5 = 相邻股可摆到重叠, 合流带上限) |
| river.braided_thread_wavelength_widths | 编织波长 (显示河宽倍数) | 不动 |
| river.braided_belt_fraction_min | 辫带占比下限 | 不动 |

### 缓存身份与版本

ALGORITHM_VERSION 40 -> 41 (股数/槽位几何全变, 老盘重生成); DISK_FORMAT 15 不动 (布局同: 1 int + 3 float, 振幅槽位的语义改为 sway 分数, 重生成由 ALGO 版本管)。mod 版本 230.1.12.0 (仅 1.20.1 树)。

### 恒等回退链

braided_threads <= 1 -> braided = null -> v39 原路 (v40 语义不动); 门 g = 0 -> weaveChannelSample 入口早退直调母章 stamp (v40 不动); N = 1 (demand <= W) -> 主股 scale=1 槽 0 摆 0 = v39 逐位。

### 施工标定点 (授权内定, 报告明示)

b = 1.0 px (一格最小干滩, 渲染后可校); sway 默认 0.35 (槽距的三分之一强, 编织可见不糊); threads 默认 24 (远超任何真实谷的需求, 纯保险丝位)。
