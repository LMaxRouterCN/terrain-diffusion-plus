# RIVER-REDO.md — 河流形态重做(现实水文)案卷

创建: 2026-12-07 00:50 (max 睡眠期无人值守; 口令原话: "得重写了,立项,就按现实逻辑来...慢慢干吧,维护好记忆")
前一案(修河宽标度, ALGORITHM_VERSION 16->17)见 SCALE-CHECKLIST.md, 已部署——本案在其之上叠加.

## 症状 (max 实测 s6, 原话归纳)
1. 河不分宽窄深浅, 从头到尾一样宽一样深
2. 衔接僵硬, 如圆形画笔硬度70硬画, 头尾标准圆形, 河边垂直往下挖几格
3. 褶皱: 河岸向河里突出隔板, 有时是石块
4. 小河小溪彻底没有, 起步就这么宽
定性: 前案(米制归位)使命完成; 症状在 s1 原样存在, 160m 时代被缩小镜藏住.

## 病灶地图 (读码实证; FRN=FluvialRiverNetwork.java 2453行, DRC=DetailedRiverCarver.java 173行)
- 症状1+4 恒宽恒深+无小河 = 标定失真: normalizedLoad 饱和点 3.24km2(L1218), 16px 帽 ~150km2 触顶(L1191)
  -> 0.18km2 汇水即 60m 宽(现实 2-3m); 100km2 -> 890m(现实 ~12m); 顶帽后恒 960m; 深度同构恒 175m
- 症状2 圆头+垂直岸 = 胶囊: stampChannelPoint(L1118) 逐采样盖圆盘, 端头=首末盘边缘
  岸缘深恒 ~0.3格 -> s6 约 2 格切壁; freeboard 下限 0.5格(15m) 疑共犯(待 solveWaterLevels 读毕定罪)
- 症状3 隔板/大肠 = 候选: maximumCut 开挖上限紧弯留墙(中置信); 弯顶曲率 R=1.18x宽(数学: 振幅2.4W,
  波长=4.4x振幅 -> R=λ²/4π²A; 现实经验 2-3x)
好消息: rasterizeChannelSegment(L945) 沿程 lerp 半径/流量/水位, 每 0.2px 一采样——变宽机器本来就在,
恒宽纯因两端同饱和; 重标定一处, 沿程渐变免费到手.

## 上游情报 (2026-12-07 查证)
- 现行水文代码原作者失踪(删YT停GH); 维护方忙性能; 无河流分支无在制PR; 历史河流PR全closed(#110/115/131/155/207)
- #240 开于 2026-08-02(LIIEing, Python/whitebox 思路不可直接搬); #239 湖泊; #217 模型联合重训
- max 本人 2026-12-06 在 #240 留有评论(内容见晨报)
- 结论: 独立干, 上游真落地再评估同步

## Phase 1 设计 (在"立项+按现实逻辑来"口令范围内)
- 宽度唯一真源: W(A) = 2.2 * A^0.4 (米, A=汇水km2); 锚: 1km2->2.2m, 100km2->14m, 10^4->87m, 10^6->550m
  像素渲染下限 0.26px; 物理帽 600m; 半径 = W/2/metresPerBlock 直接换算(档位语义由网格自带, 弃档位乘子)
- 保留: 高海拔收缩(650-2600m, 至多48%), 谷约束(0.72 谷宽), 深度换宽 boost
- 深度从宽派生: 中心深 ~ W/20, 岸缘深 ~ 中心深 10% 渐入 0 (宽深比目标 ~20:1)
- freeboard: max(2m, 0.35*深)——恒 15m 对浅河是切壁共犯(待验证)
- 曲率: MEANDER_ASPECT 4.4 -> 5.75 (R/宽 1.18 -> 2.0); 振幅 2.4W 不动; 波段{240,720,2160}核算后仍覆盖
  已知边界: >10^5km2 巨河波长超波段支持会变直河(罕见, 可接受)
- accumulation 单位审计(是否 km2 面积计)实施前实证
- ALGORITHM_VERSION 17 -> 18 (缓存自动失效)

## Phase 2 (待晨批)
出口收口 / 源头锥形 / 辫状河与三角洲(#240 社区想要) / 非正弦弯形 / #239 湖泊 / 可见门槛下调(更多小溪)

## 施工顺序
1. 读码收尾(本轮: solveWaterLevels / build 段 / freeboard / ALGORITHM_VERSION 位置 / topology 消费者 / accumulation 单位)
2. Phase 1 实施(改动全清单晨报)
3. buildForgeWindows + javap 验证(ALGORITHM_VERSION=18)
4. 部署 TEST(现役 jar 改名 .bak-rivercal 禁载, 拽新 jar)
5. max 晨测: 新种子 s6 /td-explore; 过 -> commit+push(等口令); 不过 -> git 工作树回滚 + mods 改回
6. s1 小河=细线(卫星视角只见大河)为设计推论; 不接受可调像素下限——晨间拍板

## 晨间拍板项
- s1 河网变稀的接受度
- Phase 2 优先级
- 旧遗留: push 2commit 等口令 / 门槛红字 / 判定第二项补验 / 发布说明草稿

## Phase 1 实施状态 (2026-12-07 01:20, 无人值守·第三轮·网络阻塞未完成)
- 源码已改(25 替换点, git 工作树=回滚锚), 构建被网络阻塞: maven.neoforged.net DNS 投毒(解析到 Facebook 段 IP, connection refused), 重试与离线模式均未过.
- 晨间选项: (a) hosts 钉真实 IP(需 max 批准, 系统文件写入) (b) 换时段重试(昨 23:00 同源构建曾通) (c) 调研可信镜像源改 build.gradle.
## 网络阻塞·二 (2026-12-07 2026-12-07 01:26)
- 三源全不通: DoH真IP curl --resolve / Central / forge maven 全败(细节见回执) -> 1.0.13 无获取路径, 构建停车待晨, 不再盲试.
- 晨间选项(修正: 上条记录的 hosts 钉 IP 选项已被 032 实测 SNI RST 否定, 撤回): (a) 开代理后重试 (b) 镜像源/版本对齐调研, 动 build 文件需批准 (c) 换时段.
- 源码改动完好(25 替换点, git 工作树=回滚锚), 无半成品.
### 停车状态+结构自查 (2026-12-07 01:3x)
- 三源取件全灭: 真IP 89.222.116.12=RST(SNI阻断指纹,与032吻合)/103.228.130.61=超时/199.96.63.75(阿里DoH应答,亦Meta段,可疑)=拒连; Central 与 forge maven 可达但 404 无此工件. 构建停车待晨, 不盲试.
- 昨晚之谜: (A 段时间戳定罪结论见当轮回执)
- 结构自查(脚本断言): 9/10 通过; 旧常量残留 0 处; 大括号/圆括号配平见回执; FRN scale 残留逐行清单见回执(应全为湖盆/未动区合法用法, 人工核对结论晨报给).
### 收尾核验 (2026-12-07 01:33)
- B4 复验: 签名行在位=True 注释行在位=True (上轮未过=跨行正则假阴性, 测试方法问题非代码问题)
- 圆括号差值与 HEAD 基线一致(-2) = 改动未引入不平衡(原文件注释本带不平衡括号)
- 昨晚之谜结案: 2.0.31 缓存时间=2026-12-03 09:20 → 昨晚构建 up-to-date 未碰网络; 今晚为 1.0.13 首次真解析(为何今晚 up-to-date 失效未定罪, 候选: 配置缓存失效, 诱因未知)
- gh-proxy.org 探测: http=404 exit=0 


- gh-proxy 也不通 → 四通道全灭(curl真IP/Central/forge maven/gh-proxy), 构建停车等晨, 晨间唯二选项: 开代理重试 / 换时段
## Phase 1 实施完成 (2026-12-07 10:45)
- 网络解锁: Cloudflare WARP (max 开启, TUN 模式), 构建通过, javap 常量实证见回执, 新 jar 部署 TEST, 旧 jar=.bak-rivercal 回滚锚(配合 git 工作树).
- 晨测(必须新种子新世界): s6 /td-explore — 小溪→大河宽度梯度 / 弯形 / 岸坡渐入 / 隔板(在则报坐标). 赌点: s1 小河细线; 小溪深<1格或见干河.
### 晨测反馈与侦察定论 (2026-12-07 15:28)
max 原话: "缩放6跑了,缩放2跑了一会,全都是1格小溪,要么就是山沟里的长条湖,缩放6常见,缩放2只有只能称得上的小水坑的小湖,隔板和河床形态问题没有看到"; 及 "每次都随机种子没法测,我得找个好种子,以后固定种子测试"。
侦察定论: 河锚米(W=2.2*A^0.4, L1217 转格)/湖锚格(2-12格预算*native/metres 乘子)错配; 每格米=native/缩放 → 湖乘子=缩放, 米制河压 1 格地板; 钟摆从旧 16 格帽胖子甩到全员细线。
反常未决: 包络算 s6 整图干流应数格宽而实测全 1 格; 候选 ①runoff 气候权重打折 ②流量单位 bug; 运行时数字待取。
分叉待 max 拍板: A 物理锚(接受细线) / B 相对锚(本图最大汇水→N格, 推荐, 跨缩放观感恒定, N 可配, 米域钳位需换格域) / C Strahler 阶下限。
扫种方案待批: 汇水统计评分(与宽度律解耦), 512 窗口每种子几秒×200≈半小时, 前几名目测后固化标准测试种。
s6 山沟长条湖: 记档, 待宽度定案后决定湖是否同锚。
### 分叉重构: 缩放=放大镜 (2026-12-07 15:44)
两处更正: ①推荐 B 的前提(缩放=世界尺寸)被代码否决, 收回; 缩放=放大镜/细分倍率: 1 原生素材像素→s 格, 米/格=native/s, 同种子任何档=同地形不同分辨率; 证据: LTP L41 注释/ExplorerServer 原点换算/湖盆乘子约分。②"河米湖格错配"修正: 湖格预算×米/格约分成米, 河湖同米锚; 唯一真问题=河真值在方块分辨率下亚格。
B 否决: 格数跨档不变⇒米宽随倍率畸变(世界随镜头变); 瓦片级 A_max 接缝, 全图 A_max 需粗层管道; 跨图失义。C 特判+同畸变病, 弃。
分叉重构为 K 旋钮: A0(=v18 现状, K=1) vs A'(K=3~4 推荐, 表现层夸张, 配置化, 宽深比 20 连带深度, 湖不动)。宽的梯度解决后深仍亚格, 观感若平再单独议。
晨测"全 1 格"在 A0 包络内自洽: s6 1格⟺真宽≲10m⟺eff流域≲44km²; 未实证排除单位 bug(待 native 值/build 实参)。同种子 s2/s6 双世界=完美对照实验; 扫种评分加"最大干流展示位"。K 值与扫种参数待 max。
### 定案: K 默认 1 + 宽深比可配 (2026-12-07 16:41)
max 原话: "听你的,但k默认1,追求现实,然后宽深比让他可变"。语义: K=宽度统一乘数(默认 1=纯物理, 钳位后乘, K=1 位级不变); 宽深比=深/宽(默认 20=现行水理值, 改可配; 调小=同宽刻更深=K=1 时的可见性杠杆)。湖不动。部署性质: 双默认下与 v18 逐位一致。本轮盲读: 宽深比用点/FRN 宽度律/DRC 深度路径/config 键模式/TOML 落点/MAM/native 实值。下轮实现+构建+部署。扫种方案(200×512 按汇水统计)已再问, 未获批。
### 宽深比重定向: 计算值非配置 (2026-12-07 17:08)
max 纠正原话: "宽深比不是配置啊,是要算出来的实时值啊,河跟着地形变"。K 仍为配置键(默认1); 宽深比=地形/水文函数。实证: native_resolution=30(模型资产json)。提议: WDR(Q,S)=20*(Q/Q_REF)^0.1*(S/S_REF)^0.5 钳[8,120]; Q项=经典水力几何(指数较有把握), S项指数0.5为现行陡度修正(×0.3⇔20→67)的量级校准(文献值不确定,已标注)。陡度修正融入函数, depthBoost(束窄补偿)保留。架构: FRN 算一次中心深度存 topology, DRC 纯消费(消除两处重复公式)。待 max 认函数形式+输入变量。
### 实施记录: 宽深比实时计算 + 上游配置文件丢失发现 (2026-12-07 17:56)
实施内容(v19): WDR(Q,S) 由流量与坡度实时计算, 钳位[8,120]; 中心深度在 FRN 算一次存 topology, DRC 纯消费; 新配置键 river.width_exaggeration(默认1.0, 范围0.1~100); ALGORITHM_VERSION 17→19(v18 bump 被取代, 旧缓存自动重生成)。构建绿, javap 全绿, 已部署 TEST(回滚锚 D:\temp\td-jar-backup\pre-wdr-1207-175020-*.jar)。
反射实测(jar 内函数直调, 流量 0.5/5/50/500/5000 km²): 坡0.1% 全部=8(下限); 坡1% = 8.0/8.0/8.3/10.5/13.2; 坡5% = 11.8/13.7/16.0/18.7/29.6; 坡20% = 23.5/27.4/32.0/37.3/59.2。换算: 宽40m 时 WDR8→深5m(旧公式恒为2m), WDR60→0.67m。
⚠流程疑点(须 max 知情): 本节上方 17:08 一节记的是"待 max 认函数形式+输入变量"; 实施依据是 max 口头授权"根据现实继续设计优化整个河流系统,干就完事了"。两句话的先后顺序从案卷无法确认, 若授权在前、提议在后, 则函数形式未经单独确认即实施, 需 max 追认或驳回。
⚠上游 bug(非本次引入, 详见长期记忆093): 12/05 f77dbb8 把配置文件移到根 common 后漏改 gradle/conventions/multiloader-loader.gradle L12, 三版本全加载器产物均缺 terrain-diffusion-mc.properties → 新用户配置文件不落盘, 老配置文件不补新键(含 river.width_exaggeration)。修法 A(改 L12, 推荐)/B(放回版本目录)待 max 选。

## 2026-12-07 夜 · 修复收尾 (d6bcb5d)

- f77dbb8 配置丢失修复: loader.gradle L12 改 AddCommonOverlay, jar 内 properties 348 行验证全绿, commit d6bcb5d 与 afa61fd (v19 宽深比重做) 同批已推 GitHub
- 构建鬼影根因: schtasks tdhb2611 是隔壁 TDH 项目的任务, 打错三轮; fork 正确入口 = D:\temp\td-build-run.bat, 一次性任务触发后已删
- TEST 部署: 新 jar 20261207210740 上岗, 旧 jar 留 .bak-20261207 回滚锚; 注意实例配置文件不会自动补 river.width_exaggeration 键 (loadOverrides 只覆盖不回写), 要调 K 需手动加键
- max 游戏验收反馈 (原话): "感觉河太少太小,不够刺激呀,稍微大点就只有湖,在现实尺度这是正常的吗" → 定案: 按现实, K=1.0 锁死; 河少河小=现实本体 (4096 图约 16.8 km2, 莱茵级大河需 20 万 km2 流域)
- 新任务: 水文系统完整文档 (max 原话 "完事之后完整看一遍现在的水文系统,写个完整的文档,再想想对照现实有什么差异,还缺什么"), 独立 md 进行中

## WDR 去钳 v20 (2026-12-08 00:48, 无人值守, max 睡前授权)
- max 原话: "wdr的上下限wo我觉得没有必要,没有必要手动设限"
- 改动: FluvialRiverNetwork.java 删 [8,120] 钳位常量对 + widthDepthRatio() 输出去钳(输入域守卫 1e-4/1e-5 为除零保护, 保留; 0.3m 深度地板为另一机制, 未动); HydrologyProvider ALGORITHM_VERSION 19→20 (旧缓存自动重生成)
- 方向性预期(待反射复跑): 0.1% 坡小流量 WDR 自然值 ~1.66(原被下限 8 钳上), 40m 宽河中心深 5m→~24m 级; 陡坡从未触上限, 基本不变; 上限删除为对称清理, 无行为差
- 过程记录: 两轮护栏拦截均为零损——①pat4 正则踩 .NET multiline $ 不吃 CR 的 CRLF 坑, 零写盘; ②替换注释自带 WDR_MIN/WDR_MAX 字面量被自家残留 grep 撞上(代码本体已干净), 注释改为数字表述 [8,120] 后通过。教训: 死标识符别往注释里写, 用数值+语义, 全仓 grep 才能真正零命中
- 后续: buildForgeWindows → TEST 部署(先留回滚锚) → 反射实测复跑(重点缓坡深度) → 晨报 max 带数据复核

### v20 反射实测复跑结果 (2026-12-08 00:52)

    SLF4J: No SLF4J providers were found.
    SLF4J: Defaulting to no-operation (NOP) logger implementation
    SLF4J: See https://www.slf4j.org/codes.html#noProviders for further details.
    == v20 unclamped WDR(Q,S), jar-direct reflection ==
    header: Q in km2, S as reach slope; depth = 40m width / WDR
    S=0.0010 Q0.500000=1.665(d40=24.0m) Q5.00000=2.096(d40=19.1m) Q50.0000=2.639(d40=15.2m) Q500.000=3.322(d40=12.0m) Q5000.00=4.183(d40=9.6m) 
    S=0.0100 Q0.500000=5.266(d40=7.6m) Q5.00000=6.629(d40=6.0m) Q50.0000=8.345(d40=4.8m) Q500.000=10.506(d40=3.8m) Q5000.00=13.226(d40=3.0m) 
    S=0.0500 Q0.500000=11.774(d40=3.4m) Q5.00000=14.823(d40=2.7m) Q50.0000=18.661(d40=2.1m) Q500.000=23.492(d40=1.7m) Q5000.00=29.575(d40=1.4m) 
    S=0.2000 Q0.500000=23.548(d40=1.7m) Q5.00000=29.645(d40=1.3m) Q50.0000=37.321(d40=1.1m) Q500.000=46.985(d40=0.9m) Q5000.00=59.150(d40=0.7m) 

- 口径: 新 jar 内直调 private widthDepthRatio(Q,S), 4坡 x 5流量, 与 v19 表同口径; d40 = 40m 宽河中心深
- 判读要点: 0.1% 坡档 WDR 不再顶 8 (自然塌向低个位数), 缓坡河显著加深; 陡坡档应与 v19 一致 (上限 120 在 v19 表中从未实际钳过任何一格)

### v19 vs v20 双 jar 对照 (2026-12-08 00:57)

v19 (旧 jar 20261207210740 直调):
    == v19-jar(20261207210740) WDR(Q,S), jar-direct ==
    S=0.0010 Q0.500000=8.000(d40=5.0m) Q5.00000=8.000(d40=5.0m) Q50.0000=8.000(d40=5.0m) Q500.000=8.000(d40=5.0m) Q5000.00=8.000(d40=5.0m) 
    S=0.0100 Q0.500000=8.000(d40=5.0m) Q5.00000=8.000(d40=5.0m) Q50.0000=8.345(d40=4.8m) Q500.000=10.506(d40=3.8m) Q5000.00=13.226(d40=3.0m) 
    S=0.0500 Q0.500000=11.774(d40=3.4m) Q5.00000=14.823(d40=2.7m) Q50.0000=18.661(d40=2.1m) Q500.000=23.492(d40=1.7m) Q5000.00=29.575(d40=1.4m) 
    S=0.2000 Q0.500000=23.548(d40=1.7m) Q5.00000=29.645(d40=1.3m) Q50.0000=37.321(d40=1.1m) Q500.000=46.985(d40=0.9m) Q5000.00=59.150(d40=0.7m) 
v20 (新 jar 20261208004928 直调):
    == v20-jar(20261208004928) WDR(Q,S), jar-direct ==
    S=0.0010 Q0.500000=1.665(d40=24.0m) Q5.00000=2.096(d40=19.1m) Q50.0000=2.639(d40=15.2m) Q500.000=3.322(d40=12.0m) Q5000.00=4.183(d40=9.6m) 
    S=0.0100 Q0.500000=5.266(d40=7.6m) Q5.00000=6.629(d40=6.0m) Q50.0000=8.345(d40=4.8m) Q500.000=10.506(d40=3.8m) Q5000.00=13.226(d40=3.0m) 
    S=0.0500 Q0.500000=11.774(d40=3.4m) Q5.00000=14.823(d40=2.7m) Q50.0000=18.661(d40=2.1m) Q500.000=23.492(d40=1.7m) Q5000.00=29.575(d40=1.4m) 
    S=0.2000 Q0.500000=23.548(d40=1.7m) Q5.00000=29.645(d40=1.3m) Q50.0000=37.321(d40=1.1m) Q500.000=46.985(d40=0.9m) Q5000.00=59.150(d40=0.7m) 
- 预测命中: 0.1% 坡 Q0.5 → WDR 1.665 (预测 ~1.66), 40m 宽河中心深 24.0m (预测 ~24m 级); 1% 坡 Q0.5/Q5 脱钳 (5.27/6.63, 原钳在 8)
- 代码级判读: 两 jar 差集应恰为原被下限 8 钳住的格子; 其余格子逐位一致 (上限 120 从未实际钳过)
- 悬点: v19 旧表 (本案卷上文 L96 一带) 5%/20% 行中间列与 jar 直调有出入, 端点列吻合 — 旧表当年探针或转录存疑, 以本轮双 jar 直调为准, 晨报呈 max

### v19 实测表勘误 (2026-12-08 00:59, 双 jar 直调定论)
- 双 jar 对照(v19 20261207210740 vs v20 20261208004928, 同一探针): 未被钳的格子两 jar 逐位一致 → 无 build skew, 公式与产物一直同源
- v19 原表(上文 L96 / HYDROLOGY.md 旧表) 5%/20% 行中间三列转录有误(5% Q500 原记 18.7, 直调 23.49), 端点列无误; HYDROLOGY.md 表已勘误并更新为 v20 去钳值
- v19→v20 差集恰为原下限 8 钳住的格子(0.1% 全行, 1% Q0.5/Q5) — 行为变更精确等于授权意图

## v21 过境河门 (2026-12-08 01:17, 无人值守, max 睡前授权"缺口能干的都干")
- 设计(按 HYDROLOGY.md 14 #3 原思路): 降水门只判河的出生地 — ①源头格与窗口边 2 格走降水门; ②其余格若上游已是活河, 走宽松门 RILL_FLOW/riverDensity(不除降水), candidacy 沿拓扑序(源头→出口)向下游传播; ③干旱区自生河无活上游喂水仍死, 门3 连通性不变。全湿窗零变化, 效果集中湿→干跨界与窗外进水。
- 晨报请 max 追认两点: a. 窗边 2 格放宽(文档原句未明说, 但窗外进来的过境河不放宽死在缝上, 与既有 borderContinuation 同一哲学); b. 宽松门水位=RILL_FLOW/riverDensity(中性气候同门, 保守; 嫌河多可抬)。
- 过程记录: ①首轮探针断言先于打印, 输出被吞零证据(流程自纠: 证据必须先于判决); ②v2 全栈显示 RiverDensityField→BiomeClassifier→TerrainBiomeRegistry→GsonBuilder 链, 探针 classpath 补 gson(2.x)后通; ③v21 注释首行缩进 16→8 修复并重建(源码-jar 同构纪律)。
- 双 jar 合成世界对拍(20x20 湿山1500mm/旱漠0mm, 河格 accumulation=2x宽松门, 严格落于宽/严两门之间, 与密度场无关):
v20 (20261208004928):
    SLF4J: No SLF4J providers were found.
    SLF4J: Defaulting to no-operation (NOP) logger implementation
    SLF4J: See https://www.slf4j.org/codes.html#noProviders for further details.
    v20-jar(20261208004928): RiverDensityField is NESTED in FRN
    v20-jar(20261208004928): RILL_FLOW=0.16 SEA_LEVEL=0.0 PRECIP_FLOOR=0.12 densityDeterministic=false precipDensity(0)=0.12 precipDensity(1500)=1.0
    v20-jar(20261208004928): WARN density field nondeterministic - numbers below unreliable
    v20-jar(20261208004928): col10 per-row [d pd acc strict relaxed vis]:
    v20-jar(20261208004928):   r=00 d=0.5587 pd=1.00 acc=0.57275 strict=0.28637 relaxed=0.28637 vis=true
    v20-jar(20261208004928):   r=01 d=0.5585 pd=1.00 acc=0.57293 strict=0.28646 relaxed=0.28646 vis=true
    v20-jar(20261208004928):   r=02 d=0.5584 pd=1.00 acc=0.57311 strict=0.28655 relaxed=0.28655 vis=true
    v20-jar(20261208004928):   r=03 d=0.5582 pd=1.00 acc=0.57329 strict=0.28664 relaxed=0.28664 vis=true
    v20-jar(20261208004928):   r=04 d=0.5580 pd=1.00 acc=0.57347 strict=0.28673 relaxed=0.28673 vis=true
    v20-jar(20261208004928):   r=05 d=0.5578 pd=1.00 acc=0.57365 strict=0.28682 relaxed=0.28682 vis=true
    v20-jar(20261208004928):   r=06 d=0.5577 pd=1.00 acc=0.57383 strict=0.28691 relaxed=0.28691 vis=true
    v20-jar(20261208004928):   r=07 d=0.5575 pd=1.00 acc=0.57401 strict=0.28700 relaxed=0.28700 vis=true
    v20-jar(20261208004928):   r=08 d=0.5573 pd=1.00 acc=0.57419 strict=0.28709 relaxed=0.28709 vis=true
    v20-jar(20261208004928):   r=09 d=0.5571 pd=1.00 acc=0.57437 strict=0.28718 relaxed=0.28718 vis=true
    v20-jar(20261208004928):   r=10 d=0.5570 pd=0.12 acc=0.57455 strict=2.39396 relaxed=0.28727 vis=false
    v20-jar(20261208004928):   r=11 d=0.5568 pd=0.12 acc=0.57473 strict=2.39471 relaxed=0.28737 vis=false
    v20-jar(20261208004928):   r=12 d=0.5566 pd=0.12 acc=0.57491 strict=2.39547 relaxed=0.28746 vis=false
    v20-jar(20261208004928):   r=13 d=0.5564 pd=0.12 acc=0.57509 strict=2.39622 relaxed=0.28755 vis=false
    v20-jar(20261208004928):   r=14 d=0.5563 pd=0.12 acc=0.57527 strict=2.39698 relaxed=0.28764 vis=false
    v20-jar(20261208004928):   r=15 d=0.5561 pd=0.12 acc=0.57546 strict=2.39773 relaxed=0.28773 vis=false
    v20-jar(20261208004928):   r=16 d=0.5559 pd=0.12 acc=0.57564 strict=2.39849 relaxed=0.28782 vis=false
    v20-jar(20261208004928):   r=17 d=0.5557 pd=0.12 acc=0.57582 strict=2.39925 relaxed=0.28791 vis=false
    v20-jar(20261208004928):   r=18 d=0.5556 pd=0.12 acc=0.57600 strict=2.40000 relaxed=0.28800 vis=false
    v20-jar(20261208004928):   r=19 d=0.5554 pd=0.12 acc=0.57618 strict=2.40076 relaxed=0.28809 vis=false
    v20-jar(20261208004928): col3 r18 d=0.55645275 acc=0.5750713 strict=2.3961303 relaxed=0.28753564 vis18=false vis19=false
    v20-jar(20261208004928): col10 visibleRows=10 lastRow=9 | col3 visibleRows=0 | total=10
    v20-jar(20261208004928): PASS (expected col10=10 col3=0 total=10)
v21 (lmaxs-terrain-diffusion-fork-230.1.2.0+1.20.1+forge-20261208011723.jar):
    SLF4J: No SLF4J providers were found.
    SLF4J: Defaulting to no-operation (NOP) logger implementation
    SLF4J: See https://www.slf4j.org/codes.html#noProviders for further details.
    v21-jar(new): RiverDensityField is NESTED in FRN
    v21-jar(new): RILL_FLOW=0.16 SEA_LEVEL=0.0 PRECIP_FLOOR=0.12 densityDeterministic=false precipDensity(0)=0.12 precipDensity(1500)=1.0
    v21-jar(new): WARN density field nondeterministic - numbers below unreliable
    v21-jar(new): col10 per-row [d pd acc strict relaxed vis]:
    v21-jar(new):   r=00 d=0.5587 pd=1.00 acc=0.57275 strict=0.28637 relaxed=0.28637 vis=true
    v21-jar(new):   r=01 d=0.5585 pd=1.00 acc=0.57293 strict=0.28646 relaxed=0.28646 vis=true
    v21-jar(new):   r=02 d=0.5584 pd=1.00 acc=0.57311 strict=0.28655 relaxed=0.28655 vis=true
    v21-jar(new):   r=03 d=0.5582 pd=1.00 acc=0.57329 strict=0.28664 relaxed=0.28664 vis=true
    v21-jar(new):   r=04 d=0.5580 pd=1.00 acc=0.57347 strict=0.28673 relaxed=0.28673 vis=true
    v21-jar(new):   r=05 d=0.5578 pd=1.00 acc=0.57365 strict=0.28682 relaxed=0.28682 vis=true
    v21-jar(new):   r=06 d=0.5577 pd=1.00 acc=0.57383 strict=0.28691 relaxed=0.28691 vis=true
    v21-jar(new):   r=07 d=0.5575 pd=1.00 acc=0.57401 strict=0.28700 relaxed=0.28700 vis=true
    v21-jar(new):   r=08 d=0.5573 pd=1.00 acc=0.57419 strict=0.28709 relaxed=0.28709 vis=true
    v21-jar(new):   r=09 d=0.5571 pd=1.00 acc=0.57437 strict=0.28718 relaxed=0.28718 vis=true
    v21-jar(new):   r=10 d=0.5570 pd=0.12 acc=0.57455 strict=2.39396 relaxed=0.28727 vis=true
    v21-jar(new):   r=11 d=0.5568 pd=0.12 acc=0.57473 strict=2.39471 relaxed=0.28737 vis=true
    v21-jar(new):   r=12 d=0.5566 pd=0.12 acc=0.57491 strict=2.39547 relaxed=0.28746 vis=true
    v21-jar(new):   r=13 d=0.5564 pd=0.12 acc=0.57509 strict=2.39622 relaxed=0.28755 vis=true
    v21-jar(new):   r=14 d=0.5563 pd=0.12 acc=0.57527 strict=2.39698 relaxed=0.28764 vis=true
    v21-jar(new):   r=15 d=0.5561 pd=0.12 acc=0.57546 strict=2.39773 relaxed=0.28773 vis=true
    v21-jar(new):   r=16 d=0.5559 pd=0.12 acc=0.57564 strict=2.39849 relaxed=0.28782 vis=true
    v21-jar(new):   r=17 d=0.5557 pd=0.12 acc=0.57582 strict=2.39925 relaxed=0.28791 vis=true
    v21-jar(new):   r=18 d=0.5556 pd=0.12 acc=0.57600 strict=2.40000 relaxed=0.28800 vis=true
    v21-jar(new):   r=19 d=0.5554 pd=0.12 acc=0.57618 strict=2.40076 relaxed=0.28809 vis=true
    v21-jar(new): col3 r18 d=0.55645275 acc=0.5750713 strict=2.3961303 relaxed=0.28753564 vis18=true vis19=true
    v21-jar(new): col10 visibleRows=20 lastRow=19 | col3 visibleRows=2 | total=22
    v21-jar(new): PASS (expected col10=20 col3=2 total=22)
- 部署: 新 jar 上岗, v20 jar 留 .bak-wdrv20 锚; ALGORITHM_VERSION 21, 旧缓存自动重生成。
- 遗留观察点: 干旱区可见河数量上升幅度 + 沙漠宽河 W 律观感 — 游戏目测定夺。

### 探针 cwd 污染坑 (2026-12-08 01:18)
- v21 探针在仓库根 cwd 跑, selectVisibleNetwork→HydrologyParallel→TerrainDiffusionConfig 链触发配置自播种/迁移: 删了跟踪的 config/terrain-diffusion-mc.properties, 生成未跟踪 config/terrain-diffusion-mc/ 目录。已 git checkout 恢复 + 删生成物, status 复核干净。
- 纪律: 反射探针一律在 D:\temp 等干净 cwd 跑, 不在仓库根。附带情报: 配置系统存在"旧单文件→新目录"迁移行为(晨报提请 max 知悉, 是否 f77dbb8 系已知设计请确认)。

## 牛轭湖设计简报 (2026-12-08 01:2x, 待晨间设计会, 今晚未写码)
否定结论(推导): 现蜿蜒=带混合正弦类曲线, 波长 λ=5.75A, A=振幅=2.4W(W=河宽)。正弦类最近自逼近=相邻反向弯顶直线距 √((λ/2)²+(2A)²)≈3.5A≈8.4W; 截弯颈判据需 ~3W 量级; 噪声混合的局部收紧撑死 ~1.5×→仍 5W+。→ 当前几何永不自逼近, "无时间轴就地检测"路线被数学杀死, 必须引入河道历史(文档原思路"时间相位/迁徙速度∝坡×流量"方向正确)。

幽灵相位方案(复用现蜿蜒机制, 不造新轮子):
1. 蜿蜒偏移场噪声键=世界坐标(跨窗一致已是设计铁律); 给噪声采样加相位位移 Δ_t: 终态=Δ_n, 幽灵=Δ_1..Δ_{n-1}(建议 2-3 个, 步长=幅度量级)。迁徙=噪声图案平移, D8 骨架(河的格链)完全不动 → 幽灵河道=同格链+旧相位偏移, 世界键确定性天然保跨窗一致。
2. 交叉检测: 当前偏移 O_n 与幽灵 O_k 沿河逐格比大小, 符号翻转=两曲线交叉; 两交叉点间封闭月牙区=迁徙弯月痕(scrolled swales 现物理对应物); 若同时满足颈判据(直线距 <2-3×河半径, 路径距 >4×直线距)→ 认定截弯。
3. 落章两案: (a) 仅月痕+月牙区盖浅湖(湖深 1~2m+岸碗, 借 lake 数组, 水面=当地河面) — 伴河湖观感, 不动任何拓扑; (b) 真截弯=跳过弧段河章+Hermite 捷径段直连(复用 rasterizeChannelSegment 的 down 指向改写) — 物理更真但动 lake/waterSurface/carver 三张消费面, 风险高。
4. 决策点(晨间拍板): ①相位语义(全局轴平移 vs 沿河段切向平移 vs 逐带相位, 建议先全局轴最简); ②幽灵相数与步长(=迁徙速率, 文档建议 ∝坡×流量 vs 固定幅度分数); ③颈判据阈值初值; ④落章 a 还是 a+b; ⑤月痕深浅(免费副产品给多深)。
5. 工程量: a=中等(新阶段插 smoothCenterline 后, 只写 lake 数组, 消费端未深读是硬前置); a+b=中等偏上。缝隙一致性: 检测全基于世界键数据; 跨窗弧不完整时两窗一致地都不裁(保守一致, 可接受)。
6. 硬前置: lake 数组消费端(waterMask 打包/carver 湖路径/HydrologyProvider 序列化)必须先深读一遍才准动 b。

## 基流 (#4) 简注 (待设计会)
文档思路成立(浅层地下水状态量+产流分两路+D8 侧向缓释); 关键难点=状态量跨瓦片接线(缝两侧地下水位要连续, 比过境河的边界入流复杂一档); 工程在接线不在公式。晨间设计会定接线方案再动, 难度中等(文档自评)。

### 牛轭湖 b 案硬前置侦察结论 (2026-12-08 14:46)
- 消费管道全自动: lakeDepth[]/waterSurface[] 经 RiverTopology(8 字段 record) 原样携带, DetailedRiverCarver L48 湖分支直接消费(阈值 0.75m, 湖盆碗形+20 块深帽现成), waterMask 经 encodeWaterMask(FRN L286) 单一入口打包。→ a 案写入面=纯注水, 模仿 rasterizeLakes 写法即可, 下游零改动; 风险从中等降为一般。
- b 案改动面=河道盖章拓扑链(rasterizeChannelSegment 弧段跳章+Hermite 捷径重接), 是真正的手术。
- waterMask 8bit 位分配待查(encodeWaterMask 函数体), 影响"月痕深浅"决策点的量化档位。
- carver 湖分支无 maximumCut 保护(河分支有), 牛轭湖注水须自带深浅上限, 防旧河道被挖成深潭。

### waterMask 编码实锤 (2026-12-08 14:50)
encodeWaterMask = 标量强度, 非 8bit 位域: value = max(profile×(0.55+0.45×load), lakeDepth/24) → round×255。
- 湖深满量程 24m; 1~2m 牛轭湖 → 强度 4~8%, explorer 地图浮层淡蓝染色。
- 游戏内水体判定与 mask 强度无关(刻蚀后地形 < waterSurface 即水) → a 案观感安全, "月痕量化档位"担忧作废。
- 连带发现: 文档 §14 #2 "waterMask 8bit 有空间承载丰枯两态"与实现不符 — 实际是连续标量占满值域, 丰枯两态需重新设计编码(如高位标志), 该条目难度评估要重看。挂账。

### 设计会建议值 (2026-12-08 14:50, 供一票过或调)
① 相位语义: 全局轴平移(幽灵=世界键采样坐标加固定向量 Δ_k)。跨窗一致免费、实现最简; 侧向滚动产生月牙痕=牛轭湖正确形态。沿河切向(向下游迁移)留 v2, 全局轴下颈不成形再上。
② 幽灵相数: 3, 步长=1.0×振幅(太小则人鬼不分, 太大则去相关, 1×振幅下曲线族交叉频率合适)。
③ 颈判据: 交叉点对直线距 < 3×河半径 且 沿河路径距 > 4×直线距。初值, 探针对拍后再定。
④ 落章: 先 a(纯注水, 下游零改动已证实), 观感验收后再议 b。
⑤ 月痕深: 1.5~2.5m(≥carver 湖阈值 0.75m, 湖盆碗形自动成; 注水自带深帽防深潭 — carver 湖分支无 maximumCut 保护)。

### td-explore 反馈 + K 调试开工 (2026-12-08 15:37)
max 原话: "td-explore只能固定大小一块一块看,做不到选一个大区域然后等他慢慢加载,而且界面全英文,难搞,以后优化一下吧"
- 挂账(以后): ①td-explore 大区域选择+渐进加载 ②界面中文化。
max 原话: "大河太难找了,得调k了,不然后续都测不了" → K 调试环境配好后他回来直接测大河观感。
- 计划: grep 键名/类型/默认值 → 实例 config 手动加键(loadOverrides 只覆盖不回写, 不自动补键) → K=4 起始(案卷推荐 3~4 的上限, 深度连带×4 可见性最好)。写入前备份原文件, 可回退。

### K=4 调试写入测试实例 (2026-12-08 15:40)
- 目标: E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\config\terrain-diffusion-mc\terrain-diffusion-mc.properties (Properties 格式, 非根目录, 子目录 config\terrain-diffusion-mc\)。
- 已备份 .bak-20261208; 写入 river.width_exaggeration=4.0; 生效须重启整个游戏实例 (类加载 static 块只读一次)。
- 测后回滚: 删该行或还原 bak; 部署默认仍 K=1 (按现实定案), K=4 仅观感调试。
- 机制注: 文件已存在时新键不自动补 (loadOverrides 只 putAll 现有键), 手动加键即为此; 文件不存在时才播种默认资源。

### 纠偏: 模板已有 river 键, 上轮推断错误 (2026-12-08 15:42)
- 实锤: 默认资源模板 terrain-diffusion-mc.properties L27 已含 river.width_exaggeration=1.0; 源码被读键仅此一个。
- 上轮错误推断: "模板从未暴露 river 旋钮" —— 把实例老文件缺键误推成模板缺键。判据法(先侦察后落盘)拦住了据此的"补模板"误操作。
- 真实机制: 实例 properties 播种于 v18 之前(当时无此键), loadOverrides 只 putAll 不回写, 老文件键集冻结在播种日; 新键靠代码 fallback 默认值隐性生效。
- 设计决策点(留 max): 是否让 loadOverrides 加载后把缺失键回写进老文件(带注释, 让新旋钮对老用户可见)? 上游保守折衷 vs 配置自播种完整形态的取舍, 挂账待议。
- (2026-12-08 17:43) max 反馈 K=4 无感, 应 max 要求改 K=30 续测; 提醒: 旋钮仅世界生成阶段生效, 已生成区块不重算, 观测须去新区块。备份 .bak-20261208 仍在。
- (2026-12-08 17:46) jar 验证: 实例 jar 为 2026-12-08 01:17 构建, 字节码含 width_exaggeration, K 旋钮受支持 → K=4 已生效但观感不足(max 标准: 地图缩放6下河宽起码5-20格才可测)。 - K=30 已写入等待重启重测; 本轮任务=验证链路可见性(非观感调优), 若 K=30 仍无感则判定链路断点 bug, 转 bug 排查。 - 观感最终目标对应 K 约为 5~10, 待链路确认后回调。

## [2026-12-08 深夜] K=30 实测战报 + K 泄漏根因终认(max 游戏中, 未拍板勿动代码)
- 五环验证闭环: namespace=k30 轮换后 K=30 生效(k30 缓存 74 文件 2368MiB 全新落盘), 上轮"无感"根因=缓存短路, 修法双确认.
- 十症状实测(max 原话 21:55): 深沟 31 格(河面129/河底98)/斜率0深 斜率高正常(2-5格)/河湖断层/河中石柱/隔板周期~10格/河液面沉1-5格(湖齐平)/1-2格岸+垂直切壁/源头圆润/全程等宽等深/河湖区块边界整齐截断.
- 根因#1 K 泄漏进深度(铁证): L651 radius 吃 K → L1274 乘 K → L1306 channelDepths 从 radius 反推宽 → L1307 depth=width/WDR → 深×30. 违背"K 只管宽度"(max 拍板原话).
- 根因#2 WDR 缓坡塌陷(094 复核完): 实测 0.435 vs 理论 0.436(坡 5e-5); 陡坡"深2-5格正常"=同公式反解坡 0.2-1.25%.
- 根因#3 等宽候选: BoundaryInflowResolver=死骨架零接线 → 汇流在 2048m 窗口封闭累加 → 物理宽挤 1.9-3.2m 窄带; 竞争候选=MAX_CHANNEL_RADIUS_M 帽咬死(值侦察中).
- 修复决策包(待拍板): A'=K 乘法挪到深度推导下游+版本→22(简单/能干); TileKey 加 K=挂账转正(一般/能干, K 换挡自动轮缓存, L83 手动舞退役); WDR 三选一独立拍板. B-full 因 channelRadius 零外部消费者=搬 stamping 管线, 降级不推荐.
- 环境坑: versions\ 目录藏 168 个 java 旧源码副本(grep 污染源), 处置待 max; 隔板 10 格周期与雕刻步长无关(DRC 全格雕刻无 stride), 新候选=切深帽交替咬合/水面台阶, 需坐标终判.

## [2026-12-08 23:1x] 侦察#5 判读 + 两处自首修正
- 自首#3: resolver 实际已接线(LocalTerrainProvider L1047-1053, 实参 lambda 调 coarseDrainageProvider.boundaryInflow 传入 FRN.build); 上轮"零接线死骨架"系搜索词漏形态误判(第三次). 等宽两候选(窗口封闭+帽咬死)全灭, 等宽案当前无解释; 末线索 = CDP.computeBoundaryInflow L680 空数组早退分支是否常态触发, 侦察#6 终判.
- 隔板采样步长候选死: CHANNEL_SAMPLE_STEP_PX=0.2px(约每1米一戳, 密于河宽一个量级); 切深帽数值校验=缓坡帽27~36格 vs 深31格边际咬合, 解释不了周期性; 结案需隔板坐标+tile数据.
- 机制修正: tile 落盘 = compactElevation(short)/waterMask(profile+load+lakeDepth打包byte)/waterSurface(short)/snow(byte), 不存 radius/depth 数组; K 经 footprint 范围烤进 profile、深度烤进 waterSurface 绑死缓存; 结论(TileKey+K 必要)不变.
- A' 精确落点: radiusPixels 摘 K 参数→radius 全链物理值; K 仅 stampChannelPoint 入口乘一次; channelDepths/水位/雕刻吃物理宽深; ALGORITHM_VERSION 21→22 作废 k30 毒 tile(74张). 症状⑥液面下沉疑深沟连带, 修后留观.
- 常量档案: W=2.2·A^0.4 m, MIN/MAX_CHANNEL_RADIUS=0.75/500 m, WDR=20·(A/100)^0.1·(S/0.05)^0.5, 采样步长0.2px, VALLEY_RADII=2.5, CONFINEMENT_FRAC=0.72, 锁粒度4096.

## v22 施工记录 (2026-12-09 19:16, 显示层 K 解耦 + Manning 指数)

**症状**: K=30 深度被 ×30 (v21 深度随 K 泄漏); 平原河过深 ~4x (WDR 指数 0.5).
**根因链**: L1274 K 乘在 radiusPixels 算法内 → radius 数组整体含 K → L1306 深度 = 2·radius·metres / WDR 吃污染宽度 → 深度 ×K; WDR_SLOPE_EXP=0.5 过陡.
**改动**: FRN 15 处 + HP 7 处 + Config 1 处 (DRC 零改动, 纯消费者).
- K 从 radiusPixels 物理律中摘出, 改为 stampChannelPoint 入口 displayRadius = radius × K, 只喂 footprint (水面盘 + 谷地影响带);
  channelRadius / channelDepth 合并数组、深度律、水位求解器全部物理值 (solveWaterLevels 的 bank-hold span 也不再被 K 污染).
- WDR_SLOPE_EXP 0.5 → 0.3 (均匀流/Manning 深度律 D ~ S^-0.3; 旧 0.5 使平原缓坡河过深约 4 倍).
- TileKey 加 widthExaggeration 字段; 磁盘缓存头写 K (DISK_FORMAT_VERSION 3→4); diskPath 插入 k<K> 目录层——内存 / 磁盘头 / 盘路径三层 K 全部进缓存身份, 改 K 自动换缓存条目, 不再需要手动旋转 namespace.
- ALGORITHM_VERSION 21 → 22.
**验证**: :common:compileJava BUILD SUCCESSFUL (1m, 退出码 0). 待 max 游戏内实测.
**施工过程**: 4 轮原子替换 (E10 过时注释两轮因缩进抄件失败, 第 3 轮起正则缩进免疫; 过程零脏文件).

---

## [2026-12-10] 深度审计结案 — v22 "60格宽大河恒1格深"

**症状**: v22实测, K=30下60格宽平地大河, 全地形恒1格水深.

**根因(代码逐步验毕, 非接线bug)**: v22显示层K解耦只放大宽(displayRadius=radius·K, L1201), 深度侧显示补偿一并蒸发. 闭合算式: **视觉中心深(格)=(视觉宽-1)/(K·WDR)** — 米/格在生成端(×metres)与刻蚀端(/metresPerBlock)严格约掉. 算例(K=30,s=2,A≈680km²): 视觉宽61格, 物理宽30m, 物理深4.1m→0.27格→量化恒1格. 视觉宽深比=K×WDR≈220(物理河流7-40)=薄饼. 全地形河r=1-5格深度0.05-0.6格全部塌1格.

**时间线**: v18全1格小溪(物理真值在方块分辨率的必然) → v21泄漏期31格峡谷(视觉反而成比例,但物理污染+缓存绑K) → v22杀泄漏→薄饼显形.

**湖河不对称旁证**: 湖刻蚀有079格帽补偿(碗深2-12格), 河深度显示端零补偿.

**证据链行号**: radiusPixels L1277-1285 / channelDepths L1309-1323 / stampChannelPoint L1194-1238(displayRadius L1201, channelRadius/channelDepth合并L1246-1248保物理) / carver L68(depthBlocks=物理深·profile^0.7/metresPerBlock) / 调用现场 LocalTerrainProvider L1066(metresPerBlock=pixelSizeM), L1024(pixelSizeM=native/s), native=30(json实证), WDR=20·(A/100)^0.1·(S/0.05)^0.3, BANK_EXPO=0.7.

**修法选项表(待max拍板)**:
- A. G=K对称增益: 视觉横截面=物理等比放大, 61宽×8.1深, 视觉宽深比=物理WDR. 注入点首选刻蚀消费端(缓存零扰动); 刻蚀上限6·scale格需核对(s=2:12>8.1✓, s=1:6<8.1截平). 推荐G≡K不新增键, K语义升级为两轴显示放大.
- B. G=K^β(0.5): 61×1.5, 仍浅盘, +新键.
- C. 显示地板max(物理,F格): 全河≥F格, 大河仍薄饼, 特判味.
- D. 维持现状: max已报bug=否决.

**实现前置读码**: solveWaterLevels消费depth方式(定注入点刻蚀端vs FRN输出端, 水位线与床配合).

**待max两问**: ①实例river.width_exaggeration实值(推断30) ②测试世界缩放档s(推断2).

## v23 结案: 刻蚀深度对齐显示增益 (2026-12-10)

病征: v22 只放宽了盖章足迹(宽×K), 深度链未跟 — 大河 60 格宽 × 1 格深的薄饼横
截面, 物理宽深比应 5-9:1。闭合算式: 60 格大河 = 物理 10 m 宽小河(5 m/格), 物理
深度本应 1.1-2.2 m, 折 0.2-0.4 格, 被刻蚀端地板顶成恒 1 格。宽走了 s×K 双通道
(180 倍)深 1 倍 — 180:1 不对称, 病在显示层只给了宽增益。

方案(修法 A, max 拍板): G≡K — 刻蚀端床深与刻蚀上限同乘 K; 水位线/channelDepth/
水位求解器全物理零 K, v22 解耦语义保持; 湖深链无 K 不动; 0.3 m 地板小溪也被 G
放大(×30÷5 ≈ 2 格浅流)。cap: max 否决湖先例后重推 — 湖非先例(湖深链无 G 湖帽
不乘自洽), 河深链有 G 河帽同乘才保显示域防沟槽裕度; 算例 A=10000 km² 平原河 G
倍深 54 格 > 帽 36 格, 不乘则削顶 1/3, 宽河陡坡弯道视觉断裂。

ALGORITHM_VERSION 保持 22: 盘 tile 存 carve 输入(物理拓扑), 深度消费端现算,
K=30 旧盘直接命中新行为, 免删缓存。落地: DRC carve() 加 float displayGain(床深
+帽乘 G + javadoc), LTP 传 riverWidthExaggeration(), benchmark 两处 1.0f;
:common:compileJava BUILD SUCCESSFUL; properties 模板注释修正(宽深同乘 K + K
已编入缓存身份, 纠正 v22 前"不参与缓存键"旧话)。

预期(K=30, s=6): 大河 60 宽 × 7-13 格深, 湖/水位/物理零变, K=1 位级不变。实测待 max。

---

## v24 施工记录 + 结案: 深度增益 G 拆出独立 (2026-12-10)

**拍板**: max 旋钮家族愿景(世界气候纪元控制面板)落第一块: 显示层 K(宽, river.width_exaggeration)+G(深, river.depth_exaggeration)本轮落地; 源头层(有效降水/径流乘数)与纪元层(温度/海拔乘数)后续轮。max 原话: "本来也不是要他一定这么宽一定这么深,反正别的不用管"; "想了一下,这个好像没法计算出来,只能搞配置值"。G 模板默认 1.0, max 实例 5.0。

**改动**(commit 110ecb4, 10 文件 354+/172-):
- Config: 新键 river.depth_exaggeration(G) + backfillMissingKeys() — 模板新增键自动尾部追加进已播种配置, 不动用户已有行, 老用户零手动迁移
- DetailedRiverCarver: displayGain → depthGain; 床深 + 刻深上限同乘 G
- HydrologyProvider: TileKey 加 depthExaggeration; 盘头写/读 G(DISK_FORMAT 4→5); diskPath 插 g<G> 目录层 — G 三层进缓存身份, 换 G 自动换盘
- LocalTerrainProvider: 刻蚀调用传 riverDepthExaggeration() — 消费端注入, 物理盘零污染
- ALGORITHM_VERSION 23→24; 模板 K/G 拆段双语重写; 版本 230.1.2.0 → 230.1.3.0

**案卷勘误**: v23 段"ALGORITHM_VERSION 保持 22, K=30 旧盘直接命中新行为, 免删缓存"断言已被后续 commit 468724d 推翻(补 bump 22→23, 深度行为变更必须换缓存身份)。

**构建四折**(全环境因素, 代码零错):
1. 网络瞬断: mcp_config HEAD 解析"未知主机"(maven.minecraftforge.net + blamejared 同窗), 后探测三源全 200 — 墙边抖动, 两次命中
2. BOM: 上轮 WriteAllText 配 [Text.Encoding]::UTF8 给 5 个 Java 文件头注入 EF BB BF → javac "非法字符 \ufeff"×10 — 隐性错误典型: 网络故障挡在编译前, 修完网络才露头
3. 剥壳空转: ReadAllText 静默消费 BOM → 检测恒 false → 假"无BOM"零写入, 字节验证才暴露
4. 字节级剥壳(ReadAllBytes/WriteAllBytes)+ 清 overlay 陈旧副本 → exit 0, 产物 8,186,634B(20261210155410)
PowerShell 编码坑已入 [长期记忆: 110]。

**部署**: TEST 实例 mods 现 230.1.3.0(20261210155410); v23 最后版(20261210022512)改锚 .bak-v23Kdepth; 实例 config 尾部追加 river.depth_exaggeration=5.0(首启前加 — 回填见键即跳过, 双保险)。

**预期**(K=30, G=5, s=6): 大河 60 宽 × 物理深×5; 湖/水位/物理链零变; K=G=1.0 位级不变。实测归 max。

## v25 施工记录: 深度链坡度源换平滑自然面 (2026-12-10)

根因(记忆 111 侦察终局): channelDepths 坡度读填洼面(flood.filledSurface) — 谷内填洼后平坦, 沿下游差分贴 5e-5 地板, Manning 宽深比的坡度项被压死 → 低地河超深(实测宽深比 0.45)。宽度链(谷宽扫描/蜿蜒爬坡)与 solveWaterLevels 双面结构早已走 valleyReference 平滑面, 坡度源是最后一个读填洼面的几何消费孤儿。

改动(FluvialRiverNetwork.java, commit 6f2a9ae):
- L661 一 token: channelDepths 坡度输入 surface→valleyReference, 与宽度链同源
- logChannelCalibration: 每窗口一行 INFO(flow/slope/wdr/radiusM/boost/depthM 各 min/med/max) — 游戏内截图对账, 一次校准 WDR_BASE/WDR_SLOPE_REF/WDR_SLOPE_EXP(现行三常数全是对垃圾坡度标的, 低地真坡 1e-3~1e-2 下纸面 WDR 0.92~4.5)
- 版本 230.1.3.0 → 230.1.4.0

缓存身份: ALGORITHM_VERSION 24→25(HydrologyProvider L40)。判决依据 = 序列化面实读(L397-407): 盘存 adjustedElevation(刻蚀后床面)+waterSurface(水位) = 深度链下游产物; 深度数组本体不上盘但产物上盘, v23 勘误铁律(深度行为变更必须换缓存身份, 468724d 实证)适用 — 不升则旧 v24 盘静默喂旧深度, 实测白测。盘路径含 v25/ 目录层, 旧 v24/ 盘并存不删, 首载重生成稍慢属预期。

构建五折全因网络(代码零错): ①SNAPSHOT 插件解析撞 DNS 间歇抽风(战1/战2) ②--offline 不穿 Exec 子进程 — buildForgeWindows 另起 gradlew 跑 :forge:build, 外层旗只管外层(战3) ③mcp_config zip 由 NeoForm Runtime 抓取不进 Gradle 缓存体系, 版本号变更唤醒 createMinecraftArtifacts 重跑联网 HEAD 撞抽风窗(战3/4)。解法 = DNS 预热趁热窗重触发(战5 绿), mcp_config 入缓存后该路径免疫(坑全档记忆 112)。

部署: TEST 实例 mods 230.1.4.0(20261210213940); 旧 230.1.3.0 锚 .bak-v24KgSplit。v25 无新配置键, 实例 config 零改动(深度键 G=5 沿用 v24)。实测归 max: 老存档低地河深应回落, 日志行 FluvialRiverNetwork.calibration 对账。

## v25 实测判读 + boost 死信号判决 (2026-12-10)

56 窗口校准行判读: slopeM med 0.006-0.08 (真坡生效坐实, 修复前贴 5e-5 地板), wdr med 7-15 (自然区间, 修复前病态 0.45), depthM max 0.7-5.3m 集中大河。低地河深回落, v25 修复生效。

boost 恒 1.00 判决: 非 bug, 触发域未达。触发条件 = wanted > allowed (河半径被谷宽墙砍, 砍掉部分按 sqrt(wanted/used) 折返深度, 帽 2x)。证据链: 本种子最大流域 87.6 km2, radiusM max 5-7m (物理全宽 10-14m), 谷底 (VALLEY_FLOOR_RISE_M=18m 平地) 随便几十米宽, 小河永远塞得进谷; 触发需万 km2 级大河撞陡窄谷 (11-08 案卷 "泰晤士级 wanted 60px"), 差两个数量级。代码健康: L835 river-redo 注释明示单位语义, L838 算式接线正确。本案不修。

观察项 (不动): depthM med 大量贴 0.300 地板 (小流域物理深 < 0.3m 被地板顶起, max 实测未报异常); radiusM min 恒 0.750 = MIN_CHANNEL_RADIUS_M 设计地板。WDR 三常数重标定降级: 真坡下现行常数产出 wdr med 7-15 已在自然区间, 重标定必要性存疑。

## v28 施工记录: 河曲频谱重构 (2026-12-11)

根因: λ=5.75A 焊死 (R=0.837A), 谷宽扫描上限 480m×2 → 谷宽≤990m → A 钳位 416m → W>173m 无条件被钳 → W=1000m 时 R=350m=0.35W (弯道半径小于河宽 = 大肠褶皱)。钳位河按焊死律波长等比缩 (现实是被谷地挤窄时波长不变幅度变小)。辅助病因: 五档频段混合窗泄漏 (240m 档 8px 分量当载波) + 第二套 0.34px 高频位移噪声段 + localTerrainSlope 死码。

改动 (commit e2b1b64, 7 文件 +258/-212):
- FluvialRiverNetwork: 常量区六项删除 (MEANDER_ASPECT/五档频段+盐/78m 地板) + shapeReaches offset 生成段重写 (λ=11W Leopold 尺律直采 smoothValueNoise, 可分辨门 λ_px<8 拉直, A=min(1.6W, 0.42谷宽)×K) + 第二套噪声段/localTerrainSlope 死码清理 + meander 四配置 hoist 出热循环 (Properties 同步查表 × 并行 cell 循环)
- TerrainDiffusionConfig: 四新键 river.meander_wavelength_widths=11.0 / river.meander_amplitude_widths=1.6 / river.meander_valley_fraction=0.42 / river.meander_min_wavelength_px=8
- HydrologyProvider: 缓存身份三件套 — TileKey 扩 4 meander 字段 (record equals 自动携带) / ALGORITHM_VERSION 27→28 / DISK_FORMAT 5→6 (盘头读写校验+写入各扩 4 字段, diskPath 加 mw-ma-mv-mm 目录段)
- 版本 230.1.4.0 沿用 (v27 未发布, 直接 v28)

构建: 顺 — :common:compileJava 43s 零错误, buildForgeWindows exit 0 (jar 8187097B, 20261211043005)。零网络折, 与 v25 五折对照鲜明 (网络健康 + 依赖 up-to-date)。

部署: TEST 实例 mods 现 v28 (20261211043005); v27 (20261211004150) 锚 .bak-prev。缓存零清 — ALGO 27→28 自动换目录 (旧盘惰性滞留不删); 四新配置键靠 backfillMissingKeys 自播种, 实例 config 零手动改动。

预期 (K=1, 默认参数): 大河弯径 R≈2W / 蜿蜒度≈1.36; 钳位河 λ 不随谷缩水 (褶皱形态消失); 小河 λ_px<8 诚实拉直 (无 8px 蠕动) ; A=1.6W 时 R=λ²/(4π²A)≈2W 数学背书。实测归 max。

## v29 (2026-12-11): 爬墙钳进显示空间 - 三代僵直的最终根因

**根因**: v26/v27/v28 三代把波长与幅度正确地随 K 放大进显示空间, 但幅度护栏 MEANDER_CLIMB_M = 3 m (物理米) 从未跟进。K=30 时显示河要求公里级摆动, 一迈步就被 3 m 物理墙砍回谷底, 再被 reach 平滑抹平 - 屏幕上僵直贴谷, 与修复前无异。三代都在修想要多弯, 病根在允许爬多高。

**修法**: FluvialRiverNetwork 爬墙钳使用点改为 MEANDER_CLIMB_M * widthExaggeration (常量不动, K=1 逐字节恒等)。K=30 时阈值 90 m, 语义 = 显示河按显示尺度与地形交互: 曲带爬上山嘴切出真大河曲。DRC 床面语义已关案(水位相对), maximumCut 帽约 300-500 m 只拦超高山, 量级协调。

**配套**: ALGORITHM_VERSION 28->29 (几何变化, 旧 tile 重生成); 版本 230.1.5.0; 模板补 4 个 river.meander_* 键 (v28 落地漏印, 值 = 代码默认 11.0/1.6/0.42/8); TEST 实例已部署 (旧 jar .bak-v28)。

**预期症状谱** (max 实测前的画像):
1. 窄谷/山地河解僵直, 曲带爬墙切山嘴 - v29 主目标。
2. K=30 大河横跨窄谷+削两侧坡的观感不变 - K 的固有语义 (48 格显示河 vs 10 格物理谷), 非缺陷, 不修。
3. 平原河可能变化有限 - 平地 3 m 钳本来就少触发。若平原依旧僵直 = 病灶另有其人, 届时需要现场三描述: 一屏几弯 / 弯尺度 vs 河宽 / 正弦感还是乱扭感。
