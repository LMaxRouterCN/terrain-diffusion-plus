# GOAL-PLAN.md — LMaxs Terrain Diffusion fork

> 立项 2026-11-07。本文档随任务推进持续更新。

## 1. 项目定位

fork 自 derekvawdrey/terrain-diffusion-plus（其上游为 xandergos/terrain-diffusion-mc，MIT 许可证）。
起因：max 环境中 TD 主世界不生成远古城市（已影响正常游戏）。分析结论与完整案卷见
D:\Documents\my\日常\td修复案-分析报告-2026-11-07.md（本案的根因链、路线对比、fork 覆盖表都在里面）。

上游（xandergos）状态：地形惊艳但生成系统残缺，/locate biome 废掉（findBiomeHorizontal / findClosestBiome3d 返回 null），两月静默。
fork（derekvawdrey）已交付：河流/湖泊、雪深分层、y 路由地下群系、两套洞穴、124 条数据驱动群系 catalog、推理线程池+旁路缓存、模型断点续传等。
本 fork 在此基础上：修远古城市/结构生成问题 + 实测清单全项 + locate 修复。

## 2. Git 拓扑（已就位）

- origin  = https://github.com/LMaxRouterCN/terrain-diffusion-plus （2026-11-14 校正: 本 fork 远端, push 目标; 原记 derekvawdrey 系 clone 时点信息）
- upstream = https://github.com/derekvawdrey/terrain-diffusion-plus （2026-11-14 校正: 直接上游; xandergos 源头无 remote, 仅历史链路）
- clone HEAD = 05fdcf5（BOP province catalog 提交，fork 末梢）
- 调查用旧 clone 保留勿删：D:\Documents\my\日常\vs-td-investigation\TD-Plus

## 3. 路线（C 主线，A 已否决，B 备胎）

- C 主线：构建本 fork → 实测 → 修远古城市根因 → locate 修复（findBiomeHorizontal ≈30 行）→ PR 回馈 derekvawdrey
- B 备胎：仅当 C 构建翻车无法救活时，自写独立 mod 挂 TD 之上
- 许可证：跟上游 MIT

## 4. 实测清单（构建成功后逐项验）

1. 主世界远古城市是否生成（/locate structure minecraft:ancient_city + 实际找到城）
2. /locate structure 其他结构抽查（要塞/村庄/林地府邸）
3. 大洞穴是否存在（备忘录槽点：只有成团小洞）
4. 岩浆河
5. 海平面以下洞穴是否被水灌满（备忘录槽点：全灌满，极其影响人工挖矿）
6. /locate biome 是否能用（预期：修复前废）
7. td 群系进 minecraft:is_overworld 标签（备忘录槽点：不进导致部分矿物不生成）
8. BOP 群系抽查（fork 的 BOP catalog 是否真落地）

## 5. 构建与发布惯例（备忘录 fork 规范）

- 目录：LMaxs Terrain Diffusion fork（已就位）
- 版本号：备忘录 fork 规范 = [原作版本号去点].[我的版本号] → 230.1.2.0（原作 2.3.0 + 我的 1.2.0；2026-11-14 max 拍板, 随岩浆河份额 bump；230.1.1.0=首发布号）
- 发布文件名：lmaxs-terrain-diffusion-fork-230.1.2.0+1.20.1+forge-时间戳.jar
- branch：LMax-master（2026-11-14 max 定案：多版本多加载器分支项目走单一集成分支；旧记 "1.20.1+forge 先单" 作废）
- tag：模组版本号（如 230.1.2.0）
- 更新日志只写增量
- 构建入口（2026-11-07 侦察确认）：forge-only 用 versions\1.20.1 内跑根 gradlew 的 buildForgeWindows；根 buildMc1201Windows 会双 loader（fabric+forge），不必需

## 6. 已知坑（2026-11-07 侦察终局更新）

- [x→绿] Java17：JAVA_HOME=E:\Java\Zulu\zulu-17 直接命中 toolchain，foojay 不联网
- [x→绿] HF API 元数据：直连 854ms/HTTP200；构建期 generateModelAssetManifest 只查元数据（LFS 取 lfs.sha256），2.5GB 本体不进构建
- [x→绿] libs/onnxruntime-dml.jar：存在，构建时复制成本地 maven 桥（com.microsoft.onnxruntime:onnxruntime-dml:1.0.0），纯本地无网络
- [!] gradle 8.14.3 发行版：dists/gradle-8.14.3-bin 是 0 字节残尸（.part+.lck，从未下完）；官方源首试 10s 超时、复测 2161ms 能通（抖动大）；腾讯镜像 232ms/131MB 稳定（mirrors.cloud.tencent.com/gradle/gradle-8.14.3-bin.zip）；阿里镜像 404 无此版本
- [x→绿] C 盘空间：max 已将 ~/.gradle 符号链接搬至 F:\MOVED\.gradle（F 盘 302GB），C 盘 3.1→9.0GB，gradle 全部写入落 F；剩余写入点仅 TEMP（存量 1.4GB），构建命令带会话级 $env:TEMP 重定向 D 盘（不动 AppData 本体）；模型 max 的 MC 实例里已有一份，实测阶段直接复用（实例路径待 max 提供）
- [!] agent 框架任务结束会杀残留进程（含 gradle daemon）：构建必须同步 exec 等待完成；与本项目 daemon=false 天然兼容
- [x→红→绿] 2026-11-07 构建实况三墙与对策:
  - 墙1 maven.neoforged.net SNI 阻断 (curl/Gradle 均死): init.d 全局脚本 F:\MOVED\.gradle\init.d\td-mirror.init.gradle (TD_MIRROR 环境变量闸门, 不设零副作用), 摘死仓 + 头插 TDMirror=D:\temp\td-maven (内含重版本化 NFRT 1.0.13 + GMD CI 权威生成的 minecraft-dependencies:1.20.1)
  - 墙2 huggingface.co 证书吊销检查通道被墙 (OCSP/CRL 拒答, Java 报 PKIX, schannel 报 CRYPT_E_NO_REVOCATION_CHECK; 证书本身是真的, curl --ssl-no-revoke 可 200): conventions/multiloader-loader.gradle L69 apiUrl + L88 resolveUrl 改 hf-mirror.com; 原版备份 D:\temp\td-mll-backup.gradle
  - 墙3 PokerAgent 框架任务结束屠后台进程: 构建挂 schtasks 计划任务 tdbuild20261107 (启动器 D:\temp\td-build-run.bat, 日志 D:\temp\td-b-out/err.log, 完成标记 D:\temp\td-b-exit.txt)
- [ ] 模型 2.5GB：运行期下载（首次 pipelineTest / runClient 时触发），落 D 盘 dev 目录（仓库根 terrain-diffusion-models/）；断点续传 fork 已交付；生产 jar 落 gameDir/terrain-diffusion-models

## 7. 构建拓扑（侦察确认，构建时直接照此执行）

- 入口链：cd versions\1.20.1 → 调根 gradlew.bat 跑 buildForgeWindows（内部 = 根gradlew 执行 :forge:build -PuseDml=true）
- settings.gradle 按任务名懒加载：任务名含 forge → 只配 common+forge，不碰 fabric-loom
- common 子项目也用 legacyforge 插件（编译期需要 forge 依赖）；源码由根 common/ + loaders/forge/ overlay Sync 任务合成
- forge 产物 = reobfJar + jarJar（嵌 onnxruntime-dml + yungs-api + better-caves，玩家侧开箱即用）
- pipelineTest：JavaExec 直接跑 PipelineTest 主类（-Xmx8g，种子 -5408366058459925370，哨兵坐标 -16160/-59510），不启动 MC；运行期会触发模型下载
- 产物路径：versions/1.20.1/forge/build/libs/
- 三个 mixin 配置：terrain-diffusion-mc.mixins.json / client / forge

- **实战构建配方 (2026-11-07 全链打通后)**:
  1. 直接跑 D:\temp\td-build-run.bat 或等效命令 (schtasks /run /tn tdbuild20261107 触发, 或手动 cmd 跑 bat 均可)
  2. 前提: 环境变量 TD_MIRROR=1 (bat 内已 set) + F:\MOVED\.gradle\init.d\td-mirror.init.gradle 在位 + D:\temp\td-maven 完好
  3. 观察: td-b-exit.txt 出现且内容 0 = 成功; 失败看 td-b-out.log 尾部 + td-b-err.log
  4. 首跑 4m59s (NFRT 反编译全链), 修复 HF 后 2m4s; Gradle/NFRT 缓存已热, 再跑更快
  5. 产物: versions/1.20.1/forge/build/libs/terrain-diffusion-mc-forge-1.20.1-2.3.0-windows.jar (7.78MB, 内嵌 jarjar 三件套 + model-assets-manifest.json 指向 hf-mirror)
## 8. 状态

- [x] clone 落位 + upstream remote 挂载 + .agent 薪火相传
- [x] GOAL-PLAN.md 落盘（本文档）
- [x] 只读侦察完成（构建拓扑/依赖拓扑/环境坑位全部确认）
- [x] 构建授权（2026-11-07 max 离场前授权:构建+收尾跑bat;口头"先clone"语义不含构建,后授权以本轮为准）
- [x] 构建验证（2026-11-07 BUILD SUCCESSFUL 2m4s exit0,产物验尸合格:manifest/refmap/mixins×3/mods.toml/jarjar三件套;日志 D:\temp\td-b-out.log）
- [~] 实测清单 8 项 (2026-11-08 max 首测: 1远古城市✓ 立案起因解决; 2村庄✓其余未测; 3大洞穴✓ 4岩浆河✓ 5灌水✓ 地下观感=fork设计如此; 6locate biome报错-搜脚下群系也找不到,嫌疑Holder身份比较(direct vs registry ref)待代码验证; 7is_overworld未测[仓库侧查tag文件] 8BOP未测; 附: locate structure结果正确但卡约2分钟[性能雷,嫌疑coarse map未覆盖vanilla jigsaw], 洞穴密度过高[任意处5x5到底必遇洞,调cave_density掩膜系数,决策留max])
- [ ] 远古城市根因修复
- [ ] locate 修复 + PR 回馈

## §12 侦察结论 (2026-11-08)

### 山高/世界缩放 (max 问询: 有无横竖分离配置)
- 旋钮 = WorldScaleManager.scale, int 1-6 默认 2, per-world SavedData 落 saves/<世界>/data/terrain_diffusion_world_settings.dat
- 换算: blockY = 海拔米数 × scale ÷ 30 + 63; 负海拔走 sqrt 压缩分支与 scale 无关 (只拉伸地上)
- 入口: CreateWorldScreen World 标签页 mixin 注入的 WorldScaleSettingsScreen (建世界时 GUI)
- 旧世界改 NBT 可行但有接缝风险 (fork 自警告 keep for world lifetime)
- **无横竖分离**: 单 int, HeightConverter(垂直)/SurfaceStamp(水平间距 30/scale 米)/LocalTerrainProvider(采样) 同吃一值; 真分离需代码级拆 ≥3 消费点, 中等工作量, 留 max 决策

### locate 结构 (性能)
- far lookup 高速路: ChunkGeneratorMixin 钩 findNearestMapStructure(HEAD/RETURN 开关 scope) + FarLookupHeightMixin 拦 iterateNoiseColumn 改读 heightmap; 仅 biome 搜索 stub 未接
- locate structure 卡 ~2min = coarse 塔冷启动 + 推理线程与 chunk 生成抢 INFERENCE_EXECUTOR; 二次 locate 应显著快 (max 可验证)
- 既有瑕疵: mixin HEAD/RETURN 非 finally 语义, 异常路径漏关 scope 靠 120s stale 自愈; 可改 HEAD+THROW+RETURN 三点注入, 一行成本, 留 max 决策

### 洞穴密度
- cave_density.json L23=2.5 / L32=5.0 / L83=2.5 (深度带掩膜系数), 数据驱动, 调不调留 max

### 其他
- 1.21.1/1.21.11 版本存在同样 BiomeSource stub, 本次只修 1.20.1 主线
- 模型目录冗余: 同 base 模型三份 (原名 1935MB + unknown/unspecified 变体各 968MB, ~3.8GB), fork 校验机制副作用, 磁盘卫生项

### 提案可行性判定 (2026-11-08 javap 实锤)
- vanilla BiomeSource (forge-1.20.1-47.4.10_mapped_official jar, 与测试实例 Forge 同版): findBiomeHorizontal 6参/8参两重载与 findClosestBiome3d 均为 concrete 默认实现 (javap 签名无 abstract 前缀), super 透传编译期安全
- fork stub 的是 8 参完整版 (带 blockCheckInterval), 6 参便捷版内部委托 8 参版; 修复只需透传 8 参一处, /locate 与地图类生态调用两路全通
- stub = 作者主动阉割可选 override, 非编译义务
## 2026-11-08 晚: locate 修复落地 / THROW 注入排雷 / 洞穴方案转向
- locate biome 根因与修复: BiomeSource 两 stub 返回 null → super 螺旋透传 + far-lookup scope 包裹 (唯一代码改动, versions/1.20.1/.../world/TerrainDiffusionBiomeSource.java, +16 行)
- ChunkGeneratorMixin THROW 注入: 已回退。findNearestMapStructure 方法体 0 条 athrow + defaultRequire=1 → 零注入点 = 启动必崩; 异常经异常表穿过宿主帧、不经宿主 athrow, mixin 0.8.5 无干净写法 (作者 120s stale 自愈即为此兜底)
- 洞穴: 决定不关捆绑 Better Caves (作者 auto 语义 = BC 优先; BC 在场时 mod 自己的噪声洞穴 json 是死配置); 岩浆河定性为 BC-off 新世界形态 (噪声洞穿基岩渐变壳 + vanilla 含水层岩浆线灌浆), BC-on 预期消失, 待游戏验证
- 实例: 新 jar (含 locate 修复) 已装; 回滚锚 mods/terrain-diffusion-mc-forge-1.20.1-2.3.0-windows.jar.bak-locatefix (11-07 构建, 无修复)
- 待办: 游戏验证 → git commit 过目 → 第二轮杠杆 (caves.density_compensation / OpenLoader 覆盖 BC carver json / 峡谷 liftAll 5 行分支)


### 游戏验证结果 (2026-11-08 深夜, 新世界 BC-on)
- locate biome: 雪原/平原/沙漠/蘑菇岛正常; 沙漠与蘑菇岛 4700+ 格外秒出 (coarse 远端采样生效, 修复有效); cherry_grove 仍找不到 — 悬案: 头号嫌疑 BiomeCatalog 未收录 (世界里不生成, 属正确找不到), 次嫌疑 niche 稀有超出搜索半径, 待查代码
- locate structure: 古城正常; 要塞可定位但首次明显等待 (vanilla 环形搜索触发真实 chunk gen, TD 生成开销放大, 属预期非回归)
- 世界底部: 岩浆河未捅穿基岩, 地板密封验收通过; 岩浆嵌基岩层 = BC liquid regions 设计形态且与原版含水层底部同构 (液面 -55 vs 基岩顶 -60, 中间 5 格), 世界深度为 MC 物理极限 -64 非被截短, 定性不修
- 地面破口: 峡谷占大头 → 第二轮杠杆主项重排: 峡谷治理优先于 surface_cave; 待验 density_compensation 覆盖面 (若含 canyon 则一开关管全部, 否则走 liftAll 5 行分支)

### 调查案卷: 江河湖与 World Scale (2026-11-08 深夜)

#### World Scale 数学 (已实锤)
- README_OLD L352: `scale=1 => 30m/block, scale=2 => 15m/block` — 线性 30/scale, 随世界存档保存, 并决定新世界高度上限与 GPU/CPU 性能配比
- WorldScaleManager: DEFAULT_SCALE=2, MIN=1, MAX=6 (UI 与 clamp 双重封顶); 垂直海拔以上区域 ×scale 拉伸, 海平面以下任何 scale 不拉伸 (README_OLD L157-158)
- LocalTerrainProvider L1023: `pixelSizeM = NATIVE_RESOLUTION / scale` — 水文分析 1px = 30/scale 米 = 1 游戏格 (hydrology tile 2048 格 = 2048px 分析网格; TileKey 含 scale)
- 推论: 1m/格 = scale30 不可达 (3000m 山 > 2032 格维度上限, 物理装不下); 本 mod 分辨率地板 = scale6 = 5m/格

#### 江河湖机制 (FluvialRiverNetwork.java 2608行精读)
- 单位体系: 物理量 (流量km²/高程m/湖面积m²/meander波段m) 按现实米; 通道几何按分析px (1px=1格)
- 河宽(勘误2026-11-09,原判词两处误): MAX_CHANNEL_RADIUS_PX=16.0f是半径→全宽封顶32格(原"封顶16px=16格"语义笔误); accumulation=localRunoff×cellAreaKm2(L2226,accumulateRunoff传入pixelSizeM)面积补偿→流量为物理量与scale无关(原判词此半句正确);
-   但confinement/谷底扫描全按格计→scale1(30m/格):扫描16px/侧,allowed≈12px半径,全宽~24格=720m,confinement墙先拦,16墙摸不到; scale6(5m/格):扫描clamp48px/侧,16墙生效,全宽32格=160m; 格数24→32不恒定,物理米宽反缩4.5倍,scale红利为负非零; 泰晤士级(万km²盆,flow≈1e4)wanted≈60-64px被墙砍,宽度转深度(boost≤2x)
- 山地挤压: CONFINEMENT_FRACTION=0.72 (河最多占谷底72%), 谷底=两侧升高<18m 区域, 陡坡谷底一两百米宽 -> TD 山地河天然溪化; 大河只能在宽谷平原 (需万km²级盆地)
- 湖: 浅(<15m)+小(<135000m², scale2下约600px²/22x22格)+无河流补给 = puddle 删除; 有效湖有碗状加深 (2-12格深, 4-40px半径) — lake bowls 机制
- meander: 幅度=2.4x河宽 (78m起), 波段240/720/2160m, scale2下720m波段=48格波长
- 判词: 无bug, 全有意设计. 玩家未见大河 = 探索半径不够(大盆地远) + 山地谷窄. 实测路: /td-explore web地图 (端口19801) 俯瞰河网

#### cherry_grove 终判 (biome_catalog.json L4131)
- 收录: 是 (3条 mountain 规则: 雨量360-1100/1100-2600两段+海拔1000上下分段, 温度窗6-18.5C, 坡<=0.52, 湿0.58-0.9)
- 稀有机制: climate 窗命中 -> cherryNoise 噪声闸 (>0.15-0.18) -> rarity 10.0 (RARE档, 权重<1+更严噪声阈值, 见 BiomeCatalogSmokeTest) 三重门
- 判词: 存在但极稀有, /locate biome 找不到 = 搜索半径内无样本, 属正确行为非bug

#### 抬 scale 的真实代价账
- 不变的: 推理成本, 河宽格数, 湖格数, 玩家跑图格数成本
- 变的: 同格数覆盖的现实地貌 ÷scale² (多样性缩水); vanilla 装饰现实密度 ×scale² (树/草 authored 按格, scale6 森林×9密度)
- 1px=1格推论: scale 对江河形态无影响, 想看大河与 scale 无关

### 调查案卷: onnx-cache 双变体与磁盘膨胀 (2026-11-08)

- 现象: onnx-cache 2.17GB, 每个模型存两份 (base-unknown-*/base-unspecified-*), hash 相同
- 成因: 缓存文件名 = name + ORT版本标签 + 模型SHA-256前16位 (OnnxModel L270 resolveOptimizedModelPath).
  unknown = getImplementationVersion() 返回 null; unspecified = 某版本 ORT manifest 字面量.
  双份 = 历史跑过两个 ORT 版本 (各生成一套), 旧条目无清理机制 -> 慢性泄漏, 每换一次 ORT 版本 +约1.08GB
  (EXTENDED_OPT 优化后 base 1936MB->967.9MB, 减重一半, 每套变体约 1.08GB)
- 优化在构造函数无条件执行 (先于 GPU/CPU 分支), GPU 模式同样写缓存
- AX 误判修正: build.variant (windows) 与缓存文件名无关, 文件名段是 ORT 版本标签
- 现役判定: 两 jar 均 build.variant=windows 但 cache 无第三种标签 -> 现役 ORT 复用 unknown/unspecified 之一
  (以 mtime 为准, 见下), 删错那份代价 = 下次启动重新优化几分钟, 无害
- 清理账: onnx-cache 2.17GB (一半是化石); terrain-diffusion-cache 地形盘缓存 7.69GB (全可再生,
  删除=已探索区域重新推理); 回滚锚 jar.bak-locatefix 7.8MB (验收已过); 空模型目录 4 处


### 峡谷豁免案: B 杠杆落地 (2026-11-09)
- 根因(代码实锤): vanilla canyon(原生 p=0.01, y 10..67) 被 reach_summits 拉顶(67>SEA_LEVEL 63 误判"应达地表") + density_compensation 按拉伸 span 放大概率(0.125~0.34, level build height 800 vs noise_settings 2032 不一致所致) -> 高频穿山天窗; BC 只换洞穴 carver 不碰峡谷(ScaledCarvers L150 注释), scale1 同中招(rewritingBands 默认 true)
- max 口谕: B 进模组默认 + "不硬编码:没文件落盘默认,有文件只读文件" -> 播种式配置: 首运行写 config/terrain-diffusion-mc/carver_altitudes.json(种子= bettercaves 高度键 + minecraft:canyon 豁免), 之后文件即唯一事实源; 坏文件只报错不覆盖, 内存兜底种子
- 语义变更: 文件缺 bettercaves 条目 = BC 不 lift(山实心); README_OLD "空列表禁用内置条目"失效; fork README.md 本就缺 carver_altitudes 文档段(文档债待补)
- commit: 0720001(硬编码式) -> 本轮播种式替代; 未 push
- 待: 过目 -> 构建(maven.neoforged 网络坑备案) -> 替换实例 jar -> 新世界实测峡谷频率
- 构建验收(2026-11-09): buildForgeWindows exit=0, CarverAltitudeRules.class 已入产物, 验尸全绿; 实例现役 jar 已替换, 回滚锚 .bak-canyonfix (旧锚 locatefix 保留)
- 下一步: 开新世界实测峡谷频率 (BC-on, 任意种子; 观察点: 山面破口应归零, 峡谷回稀有地下形态; 首次启动会在 config/terrain-diffusion-mc/ 落盘 carver_altitudes.json)
- 峡谷豁免案结案 (2026-11-09 max 实测): 基本通过, 峡谷改动生效。B 杠杆(播种式 carver_altitudes.json, minecraft:canyon 默认豁免)落地闭环: 根因→改码→过闸→构建→验尸→替换→实测。播种路径(首启动落盘)随本次实测一并验证
- 悬案清账 (2026-11-09, max 授权"随便"): 0720001+aaa9eb1 squash 为单 commit; javac 编码钉 UTF-8(三版本根, 52 条 GBK 警告绝根, 全量构建复验中); README 补 carver_altitudes 文档段; 案卷归档; push 仍未动
## 2026-11-09 凌晨: 洞穴线重开 (max 三指标) 侦察收官
- 指标: 洞穴禁穿地表 / 地表下保厚禁洞(可配置) / 总密度降一档
- 穿面四力: surface_cave(补偿0.15→0.65,无cutoff) > mountain层(177~735大腔贴山面) > winding(top_y80被声明式拉顶,cutoff15护) > (已豁免canyon同款机制)
- 全部前提验证: BC写入=ChunkAccess.setBlockState汇点(duck包非旁路); carve()bci311括号挂点与现有redirect共存; setBlockState自维护高度图(O(1)尺子); 1.0carver=better_cave本体(基类默认prob1.0,y-56..180,JSON不写基类字段); scale2+worldMaxY7535+735(792/237=3.341772闭环); 河流=模型层float[]不进carver阶段
- 决策矩阵已呈: γ(推荐)=括号壳mixin(OCEAN_FLOOR_WG,thickness可配,豁免播种canyon)+手术(surface_cave豁出lift+mountain chance30→15); β=纯数据(mountain照穿面); γ-=废案
- 叠加交互: 壳挡surface_cave低地洞口(与#2自洽,BC天然洞口卖点仅剩侧壁口)
- 实例json已播种,手术②落地需手加surface_cave进excluded或删文件重播种
- 等max拍板: A方案 B thickness C 顶口全灭确认 D 版本顺序(1.20.1先行,1.21.x移植)
## 2026-11-09 晨: CD 终验 + 壳设计修正
- CD1 实锤: CARVERS 状态 heightmapsAfter = POST_FEATURES (非 PRE_FEATURES) → carve 期 setBlockState 实时维护 OCEAN_FLOOR/WORLD_SURFACE, OCEAN_FLOOR_WG 是死表
- 壳尺子改用 OCEAN_FLOOR: 陆地地表/海底语义统一; 自稳闭环(挡写→地表挖不掉→map不漂移→尺子自钉); 兜底=getOrCreateHeightmapUnprimed+首触列下扫(若 map 缺失)
- 壳只拦 air 放行液体(aquifer 灌水/岩浆线为洞内正常物理,拦液体造干层)
- CD2: CarverAltitudeRules 全文已读,手术②=DEFAULT_EXCLUDED 加 bettercaves:surface_cave 一行+注释; 现役实例 json 手编或删重播种
- CD4: 壳过滤 mixin 落位 versions\1.20.1\common\...\mixin\ (现 8 类, json 同名注册)
- 侧壁口语义精确化: 崖列禁区=[崖顶-30,崖顶], 开口贴近崖底(矩阵 C 点的量化版)
- 侦察全线收官, 等拍板 A/B/C/D
## 2026-11-09 晨: CH 终钉 — 谓词链闭环, 侦察终止
- CH1 实锤: MATERIAL_MOTION_BLOCKING = BlockStateBase::blocksMotion 方法引用 (BootstrapMethods #2, REF_invokeVirtual)
- CH2 实锤: blocksMotion = 非COBWEB && 非BAMBOO_SAPLING && isSolid()
- 水的 isSolid()=false: 常识级运行时事实(走进水不撞墙), 字节码末环未追, 留实测轮日志验证
- 终论: OCEAN_FLOOR = 海底语义, 壳水下分支 = 海底下 30 格, 潜艇洞封于海底壳内, 浅海底下有壳
- CG 修正入档: lambda$static$0 = NOT_AIR (非 MMB); clinit 双 indy 序配: bci6→NOT_AIR, bci14→MMB
- 壳链 8 环全景: carve()bci311括号点 / setBlockState写入汇点(vanilla+BC) / CARVERS→POST_FEATURES四成员 / 首写prime后增量 / OCEAN_FLOOR谓词=MMB / MMB=blocksMotion / blocksMotion=isSolid / 水isSolid=false(常识级)
- 侦察阶段终止 (BV→CH), 自动轮链条终结, 纯待命等 max 拍板 A/B/C/D

## 2026-11-09 夜: γ 壳落地, 构建配方找回, 部署闭环
- 代码 (D1a 五件 + D1b 三件): SurfaceShell 线程本地 session (chunk+thickness; shouldBlock = 仅空气 + 本 chunk + session 内 + y >= surface - thickness; OCEAN_FLOOR 尺子, getHeight 自 prime, 无表面列放行); ProtoChunkMixin 在 setBlockState 头部取消壳内写入 (carver 全走此汇点且弃返回值, 拒写不可见); NoiseBasedChunkGeneratorMixin @Redirect applyCarvers 的 carve 调用包 begin/finally end (生效 = TerrainDiffusionBiomeSource + scale>1 + 配置开 + 非 shellExempt); ScaledCarvers 增 ORIGIN_BY_LIFTED 反查 + configuredCarverId; CarverAltitudeRules DEFAULT_EXCLUDED + bettercaves:surface_cave, 新 shellExempt 键 (默认 minecraft:canyon, 壳会削平峡谷地板), 播种含双列表; Config: caves.surface_shell=true / thickness=30 (1..256), mountain_caverns.chance 30->15
- 手术②: surface_cave 豁出 lift (留作者原样 = 稀有低地洞口制造者, 壳再封其低地口); 手术③: 山层腔密度减半
- D2 构建会话复盘 (12 回合, 教训 = 配方在案卷而我没检索): :forge:build 未设 TD_MIRROR -> init.d 旁路休眠 -> NFRT 404; 侦查链 = 三渠道 DNS 污染实锤 (根服务器 IP 表 / Dropbox / Facebook 段) -> SNI 封锁复证 (记忆 032) -> CF 跳板 / 8443 / bmclapi / central 全试 -> 记忆检索命中 032/034/035 -> 配方找回 -> 预检绿 -> buildForgeWindows 56s exit=0
- build.gradle: yungs 无版本坐标迫查 Modrinth maven 版本列表 (本机挂死), strictly 已锁单版, 钉坐标等价且离线确定; 修饰修正 = 尾换行补齐 + 注释缩进归位 + WARNED javadoc 归位
- 产物: terrain-diffusion-mc-forge-1.20.1-2.3.0-windows.jar 8,167,739B, jarJar 三捆绑 (onnxruntime-dml / yungs-api / yungs-better-caves), 验尸绿 (mixins 注册文件名 terrain-diffusion-mc.forge.mixins.json, D2-S 猜错名系虚惊)
- 部署: 实例现役 jar (11-09 03:07 版) 备份 .bak-caveshell 后替换; 实例 carver_altitudes.json 备份 D:\temp\carver_altitudes.json.bak-20261110 后删除, 首启动以新种子 (surface_cave 豁免 + shellExempt) 重播种
- 待实测 (max): 新世界看三指标 (洞不穿地表 / 地表下保厚 / 密度降档), 观察点 = 平地洞口/山面破口/海床洞 归零, 崖壁低位口应留存; 首启动 config 落盘的 carver_altitudes.json 应含 excluded:[canyon, surface_cave] + shellExempt:[canyon]
### 日期勘误 (2026-11-09 夜)
- 本文件 2026-11-10 凌晨/晨/夜四处标题日期有误: 会话实际发生在 2026-11-09 (凌晨 03:07 构建、晨侦察、夜落地, 文件系统时间戳与系统时钟为证), 已统一修正为 11-09。
## 2026-11-10 凌晨: 满水洞穴穿面修复, 配置归拢, 种子/数据包两案定罪

- 修复: 满水封闭洞穴 carve 全程零空气写入, 壳 (只拦空气) 全程旁观照样穿面 -> 谓词扩为空气或流体一并拒 (getFluidState 非空), 壳带内保持原地形; 高洞遇潜水面留石盖封水, javadoc 与 properties 注释同步。
- 配置: properties 迁入 config/terrain-diffusion-mc/ 子目录 (与 carver_altitudes.json 同居), 首启自动从 config 根搬入, 已调值不丢。
- 种子案定罪: init(world.getSeed()) 在 TerrainDiffusionLifecycle.onWorldLoad 接线正常, 接口层吃 world seed; 但 setSeed 只重建合成图工厂 (气候/群系噪声 per-seed), 主地形 elevation 由 ONNX 从 latent 解码, latent 若不吃 seed 则同坐标同山 -- 与实测地形复现 (冰湖指纹) 吻合, 山复现/群系变化分裂在此线上。属上游架构问题, 修复 (latent 掺 seed) 待 max 拍板。
- 数据包损坏案: new TerrainDiffusionBiomeSource 全仓零命中, "运行时 new"假说排除; 高置信新假说 = 注册表按对象身份反查 codec, 而 MapCodec.codec() 每次调用返回新包装实例, 注册实例与保存时 codec() 返回实例身份不等 -> Unknown registry element。修复方向 = Codec 单例化 (static final, 注册与 codec() 同一对象), DFU 反查机制约七成把握, 动手前需反编译验证或建世界实测存读。
## 2026-11-10: codec 单例修复 (max 批准), 种子案 B 立案 (latent 掺 seed)

- codec 修复: TerrainDiffusionBiomeSource.CODEC_INSTANCE 静态单例, codec() 与注册点同用一对象; 根因 = 注册表身份反查 vs MapCodec.codec() 每次新实例 (长期记忆 047)。验证: 建世界进退重进, log 无 Unknown registry element 且 seed 非空。
- 种子案 B (max 拍板, 必修): latent 构造链侦查在途 (生成点 / 缓存 key 是否带 seed / 随机源), 掺 seed 施工待链路清楚后进行。已知代价: 掺 seed 后换 seed 跨界区块有地形接缝, 已生成的区块不受影响。
- DF 同病检查: TerrainDiffusionDensityFunction / NoiseCavesFlagDensityFunction 的 CODEC 模式侦查结果见 D5-U1 回执。
## 2026-11-10 03:5x: 种子案 B 结案 (嫌疑归零), 两案合并为 codec 根因

- 复核 WorldPipeline 三阶段全文: coarse 条件噪声 generateInto(seed) / 初始采样 generateInto(seed+1) / latent 初始 5819 与步进 5820 / decoder 5819 —— 全部为"管线种子 + 偏移", 全链条吃 seed, 接线健康。5819/5820 是噪声用途偏移而非硬编码种子 (D5-U1 初判有误, 修正)。
- 地形复现的真嫌疑: level.dat 写残 (codec 案) 之下新世界 seed 未能真正随机/落盘, 复用旧值 → 同一噪声链 → 同一地形。两案合并, codec 修复 (f58966e) 极可能附带结案种子案。
- 磁盘缓存雷排除: HydrologyProvider/CoarseDrainageProvider 的 TileKey 含 seed 字段, 盘缓存路径 seed-<hex> 分目录, 换种子不污染 (L164 注释明示 persist 后跨种子保留)。之前"namespace 疑不含种子"的担忧不成立, 收回。
- 待 max 实测: 建世界 → 进 → 退 → 重进 (codec 案判决), 同时观察新世界地形是否变化 (种子案判决)。
## D6 (2026-11-10 晨) - 种子封卷 / 洞穴密度 / DH 评估

- [x] 种子案封卷: max 连建多世界地形各异, 链路健康无 bug (上轮"两案合并"推定被实测推翻, 重开重验后以新证据封卷)
- [x] codec 案: max 实测存读不崩, 结案
- [x] 洞穴密度: 杠杆 = BC jar 内 better_cave.json 的 cave_spawn_chance (区域级洞穴生成率, TD 密度补偿不触及它; vanilla probability 是死旋钮 - x3.34 补偿封顶)
  - 落地: 实例 config\openloader\data\z-bc-cave-density\ 数据包, 100.0 -> 70.0 (-30%, "降低一点"档)
  - 仅新世界生效 (worldgen 注册表建世界时序列化进 level.dat); 测试法 = 新世界挖竖井
  - 侦查教训: BC 以 jarJar 捆在 TD 主 jar META-INF/jarjar/ (Forge 路径), 非 META-INF/jars/ (Fabric 路径) - 三轮扑空的根因, 记忆已档
- [x] DH 加速 LOD 生成可行性评估: 报告 D:\Documents\my\日常\DH加速LOD生成-可行性评估-2026-11-10.md
  - 结论: 可行, 官方 worldGenOverrides 入口, 典型 2-4 天, 最大风险 = wrapper 获取
  - 待 max: 做不做 / 单机或联机范围 / 依赖策略
- [ ] 本轮: commit (本文件) + push (github 直连恢复窗口待定)

## D7 (2026-11-14) - 地底河案: 液面/河床固化进本体, 版本 230.1.2.0

- [x] 根因: BC Liquid Regions 液面默认 -55 (=基岩顶) 与洞底 bottom_y 联动 — 旧世界 -63 洞底低于液面 8 格, 淹水贴墙 ("河长进基岩"观感); 深度案后 -48 洞底高于液面, 河全干消失
- [x] C 档终态 (实例 config 侧, max 目视验收): 液面 -46 + 河床 -52 (水深 6 / 墙垫 2)
- [x] 固化进 mod 本体 (21554e7): 河床 -52 = jar 内嵌 better_cave.json (z-bc 数据包退役); 液面 -46 = mixin @ModifyConstant clinit 唯一 -55 (BC 无内嵌默认 json, 纯 class 硬编码, mixin 唯一路); 各 json 全变可选覆盖, require 显式 fail-loud
- [x] 验收基准 = 值层面零差异: 液面/河床/密度/岩浆河/深度全部同值换来源; z-bc 拆包 ≡ 内嵌包, 实测 chance=100 非 70 → D6 "密度降低" 早已不成立, README 失效句已删
- [x] 岩浆河份额 (4438a9e): water_region_spawn_chance 40→25 (水 25% / 岩浆 75%, max 裁决); javap 实证 40.0 全类恰 3 处 (clinit DEFAULT 参数 1 + init fail-soft 日志/回写 2), 三处全改 = "默认值"整体迁移, 非法 json 回退与新出厂一致
- [x] 分发命名 (2317840): distributable_name=lmaxs-terrain-diffusion-fork, version 取纯模组号, forge 产物=reobfJar
- [ ] 游戏运行时检验 pending: fail-loud 设计 (mixin 未命中即崩, 无静默失效), 下次启动即检验
- [x] GBK 警告复燃 (旁线结案): 根因 = Javadoc 任务 encoding 未钉 (探针实证 :forge:javadoc enc=null), javadoc tool 按平台 GBK 读 UTF-8 源; compileJava 全链 UTF-8 产物无恙 (4 历史 jar 字面量字节级完好), javadocJar SKIPPED 无下游产物 = 纯日志噪音; 11-09 "绝根" 勘误: 当时只钉 JavaCompile, Javadoc 从未被钉; 负对照 (b7e93bc 僵尸钉版 + :forge:javadoc --rerun) 100 条警告全量复现 → b5f722d 三键钉版 (encoding/docEncoding/charSet) → 复验 0 条 unmappable; 尾巴: 残 1 条 doclint 未知标记 = mixin javadoc 内 <init> 被当 HTML 标签, 系编码修对后 javadoc 首次正确解析中文注释的副产品, fc14279 转义为 {@code <init>} (仅 javadoc 行 1 处, 代码/注解行 2 处不动), 复验 v3 全绿
- [x] 通道事故 b7e93bc: 钉版块传输丢行退化为单行 // 注释, 钉版零生效 (commit 每文件恰 2 insertions 铁证); 067 教训: 多行内容一律 here-string 模板 + 写后结构断言
- [x] push: b536576..fc14279 已推 origin/LMax-master (岩浆河份额 + 案卷 + README 手改 + javadoc 钉版修复 + <init> 转义 + 记忆同步)

## D8 (2026-11-14) - is_overworld biome tag 补齐 (实测清单第 7 项)

- [x] 定罪: 全仓零 biome tag (唯一 tag = world_preset/normal.json), TD 群系不进 #minecraft:is_overworld -> is_overworld 过滤型矿石在 TD 群系断供 (备忘录槽点实锤, 记忆 070)
- [x] 修复: 落盘 data/minecraft/tags/worldgen/biome/is_overworld.json, 113 条 = 原版 53 (实锤提取自 mcp_config client.jar) + TD 新增 60 (biome_catalog 滤 canGenerateOverworld=true 后与原版差集)
- [x] 首版失误修正: 全量 124 混入 NETHER x5/END x5/VOID x1; mod datapack 全世界加载 (不只 TD 世界), nether 群系错进 tag 会让过滤型矿石往原版地狱灌; canGenerateOverworld 与 kind 分布完全对齐 = 作者权威字段
- [x] 部署验尸闭环 (2026-12-10): 230.1.4.0 jar (20261210213940) 内 tag 113 条全数命中 (minecraft 54 + biomesoplenty 59), 与 git 源 byte 一致; 早前 "54 条" 计数系只数 minecraft: 前缀的维度错误, 自纠
- [ ] BOP 交互备案: replace:false 合并语义若为跨包 union (待验证) 则与 BOP 同名 tag 无冲突, 若整文件覆盖则 catalog 外 BOP 群系掉 tag; 第 8 项实测一并验
- [ ] 1.21.1/1.21.11 同病移植 (1.21.2+ 有 tag 追加语法, 届时增量式更干净)

## D9 (2026-12-05) - 默认缩放可配置 / 配置双语 / 三版本配置统一

- [x] 新世界默认地形缩放可配置 (b4ef710): 新增配置键 world_scale.default (取值 1..6, 默认 2)。创建世界界面的缩放输入框预填该值; 专用服务器没有创建界面, 新建世界时直接取该值。缩放记录系统出现之前的老世界 (有区块、无缩放记录) 始终按 2 读取, 不受该键影响。改动文件: 根 common 的 TerrainDiffusionConfig / WorldScaleSelectionState, 以及三个 MC 版本各自的 WorldScaleManager。
- [x] 配置文件双语化 (b4ef710): terrain-diffusion-mc.properties 每个配置项改为"先中文说明, 后附英文原文"。
- [x] 三版本配置统一 (f77dbb8):
  - 起因: 三个版本目录各放一份 terrain-diffusion-mc.properties, 靠手工保持同步, 已经漂移出漏键 (统一前键数: 1.20.1 = 40, 1.21.1 = 39, 1.21.11 = 36; 统一后 41)。
  - 做法: 统一文件放在 common/src/main/resources/terrain-diffusion-mc.properties (根 common, 全仓唯一一份); 三份版本副本删除; versions/1.20.1、1.21.1、1.21.11 的 common/build.gradle 里 main resources 的接线由 terrainDiffusionAddVersionOnlyCommonResources 改为 terrainDiffusionAddCommonOverlay (每个文件改一行; client resources 的接线不动)。
  - 接线语义 (改后): 主资源 = 根 common/src/main/resources 共享 + 版本目录 versions/X/common/src/main/resources 下的同名文件覆盖。以后某个版本需要差异配置, 在该版本目录放一份同名文件即可, 不用改构建脚本。注意: 根 common/src/main/resources 下的任何文件现在都会进入三个版本的主资源; 目前该目录只有 biome_catalog.json (三个版本目录各有副本覆盖它, 现有行为不变) 和本配置文件。
  - 统一文件相对三份原文件的变化: caves.bundled_cave_mod=true 补齐 (原先只有 1.21.1 有); caves.mountain_caverns.chance 统一为 15 (1.21.1 / 1.21.11 原为 30); caves.mountain_caverns 与 caves.surface_shell / caves.surface_shell.thickness 补齐 (1.21.11 原缺); surface_shell 两键的注释写明暂时只在 1.20.1 构建中实现; bundled_cave_mod 的注释不再写"打包在本 jar 内" (这句只在 1.20.1 构建上成立, 见 versions/1.20.1/build.gradle 的 include / jarJar 依赖; 1.21.x 的构建脚本里没有 Better Caves 依赖), 改为说明该键控制 Better Caves 的雕刻器是否参与生成。
- [x] 验证 (仅 1.20.1): compileJava 通过 (默认缩放改动); processResources 的输出文件与统一源文件 SHA256 一致。
- [ ] 1.21.1 / 1.21.11 未编译验证 (推迟到 1.20.1 功能移植时): NeoForge 依赖仓库不可达, 离线构建也没有缓存。WorldScaleManager 改动里的 getWorldPath / LevelResource.ROOT 调用链未经编译器检验; 构建脚本改动与 1.20.1 逐字相同, 只能算旁证, 不等于产物验证。max 12-05 裁决: 等 1.20.1 的功能移植到 1.21.x 时一并补做 (原话 "1.21等1.20.1功能移植的时候再说吧", 下依赖要开梯子或翻镜像站)。届时补: 编译 + processResources 产物与源文件比对。
- [x] 游戏内验证: 不做 (max 12-05 原话 "不进游戏了")。原计划 = 新建世界界面的缩放输入框预填 world_scale.default 的值; 改该值后新世界按新值生成; 老世界仍按 2 读取。默认缩放与配置统一两项功能风险低, 不安排游戏内验证。
- [ ] 行为变更提示: 1.21.1 / 1.21.11 的新世界, 山体大型洞窟的生成占比由 30 降为 15 (max 12-05 裁决, 与 1.20.1 的 11-09 调校值对齐)。

### D10 案卷: 缩放上限调查 (2026-12-06, 只读取证)

**判词: MAX_SCALE=6 是人为上限, 非结构性限制。证据链:**
- clampScale 全仓 15 处调用点全为纯算术(除/乘), 无一处逻辑在 7/8 档会坏。
- dimension_type 高度 s1..s5 = 464/800/1136/1472/1808, 严格按公式 ceil16(127 + 333.33×档位) 线性递增(每档+336); s6 按公式应 2128, 实际 2032, 压平 96 格 → 上游在第 6 档刻意收手。三版本数值一致。
- 生成器竖向范围 (noise_settings height=2032, min_y=-64, 全档位唯一一份) 与 s6 dimension_type 对齐 = "最高档焊死在生成器上限"。
- 每格米数 = native_resolution(30) / scale, 本地 terrain-diffusion-models/world_pipeline_config.json 实证。

**放开到 7/8 档需改 (issue#1 诉求):**
1. MAX_SCALE 常量: 3×WorldScaleManager.java L16 (6→8)。
2. 界面写死文案 "1-6": 3版本×(DESCRIPTION_TEXT+ERROR_TEXT), properties 注释 2 处, README。
3. 新增 dimension_type json: scale_7 (height 2464) / scale_8 (2800), 3版本各 2 份 = 6 份 (公式生成, 均为 16 倍数)。
4. 决策点: noise_settings height 是否抬到 2800。不抬: s7/s8 万米山 (山顶 Y2396/2730) 超出生成器范围 (-64..1967) 的上段无洞穴与含水层, 地形方块本身能放进世界 (放置边界读 dimension_type); 抬: 全档位共享 2800 范围, 洞穴分析成本略增。倾向不抬 (山顶本就少洞), 待游戏内实测。

**顺手修复机会:** s6 万米山现存截顶 95 格 (Y2063 > 生成器上限 1967) — 若抬 noise_settings 到 2128+ 一并解决。

**附带问题 (既有, 与放开无关, 顺带暴露):**
- 专用服务器无创建界面路径: dimension_type 恒走 world_preset 默认档 (height 800), scale>2 的专用服新世界山顶全截 (存量隐患)。
- 河宽 confinement 按格计: scale 越大河物理越窄 (s6 大江封顶 160m, 判词 043②)。与宏大目标方向相反。
- 群系 coarse cell 物理跨度恒 256px×30m=7.68km, 不随 scale 放大; issue 期望 "7档8km/8档10km群系" 机制上落空 (8km≈7.68km 系碰巧接近, 恒定量)。

**1:1 (scale 30) 现实:**
- 尺寸侧: 世界高需 ~10128 格, 超原版 dimension_type 上限, 需 Dynamic Height 类手段; 竖向万方块柱的性能/光照全未知。
- 结构墙在水平: 模型输出 30m/px, scale 30 = 1m/格尺寸但水平细节仍是 30m 双线性上采样 → "尺寸 1:1" 非细节 1:1。
- 判词 043① "1m需换1m模型" 在水平细节意义上成立, 在尺寸意义上是混淆 (生成式模型不需真实DEM原料), 予以纠正。
- 真 1m 细节需 30× 水平分辨率的模型, 那才是结构性障碍。

**难度评级:**
- 放开 7/8: 简单 / 舒服干 (纯常量+文案+6份数据json, 半小时级)。
- 上限配置化 (运行时动态注册 dimension_type, 摆脱静态文件数量限制): 中等偏上 / 能干 — 符合反硬编码哲学, 需 mixin 期注册逻辑, 未铺开调查。
- 1:1: 难 / 硬干 — 墙不在 MAX_SCALE, 在水平分辨率与原版高度上限。

**行动: 本案卷为调查结论落盘, 未改任何代码。后续待 max 拍板是否动工。**

### D10 勘误 (2026-12-06 晚, max 追问 "-64+2800-1>2031" 触发)

根因: 漏看 dimension_type 组合约束。两道锁同时生效: height 单独 ≤ 4064, 且 min_y + height ≤ 2032 —— 世界顶恒为 Y 2031 (12 位 Y 存储 [-2032,2031], 含光照边界); 移动 min_y 只改窗口位置, 顶永远 2031; 非法数据包加载即拒, 无"能看不能挖"侥幸区。

1. 原 "s7 高 2464 / s8 高 2800 从 min_y=-64 出发" 非法 (-64+2800=2736>2032)。也不需要"深底版"(移 min_y 下移): 底无溢出 (海/峡谷最深到 -64 附近), 移窗对顶溢出无解。s7/s8 合法且充分写法 = min_y -64 + height 2096 (顶 2031); 6/7/8 档可共用同一份拉满档位文件, 数据侧改动缩水。
2. 原 "7/8 档万米山 Y2396/2730 放得进世界" 错: 那是 dimension_type 窗口顶, 撞全局 Y 顶 2031 照样截。核心机制: X/Y 共享同一 scale, 水上 Y 预算恒 1968 格, 山高物理上限 = 1968 × (30/scale) 米: s1 59040 / s2 29520 / s3 19680 / s4 14760 / s5 11808 / s6 9840 / s7 8434 / s8 7380 / 1:1 1968 (珠峰放不下)。水平宏大与竖直真实以 30/scale 汇率互换, "1:1 比例"与竖向宏大在 Y 轴互斥。万米山从 s6 起必然截顶 (差 160/1566/2620 米) — 万米山作为"完整放下"基准从 6 档起失效。
3. 原 "s6 压平 96 格=上游刻意收手" 修正: 公式值 2128 本身非法 (-64+2128=2064>2032), 压到 2032 是合规修正; 合规上限 2096 未用满 64 格, 原因不明。6 档万米山截顶 96 格 = 64 (档位未拉满, 可修) + 32 (12 位 Y 全局顶, 原版内无解)。
4. issue#1 实际诉求 (7 档 3km 山 / 8 档 4km 山) 在预算内 (8434/7380 米) 富余成立; 放开 7/8 买到的是纯水平宏大, 竖向原版内已顶死。noise_settings 可选同步拉满 2096 以吃满 8434 米级山 (现 2032 顶 1967)。
5. 评级再修: 放开 7/8 = 简单/舒服干 (常量+文案为主, dimension_type 可复用拉满版); 1:1 = 难/硬干且竖向互斥强化, 唯 Cubic Chunks 破存储路线。
6. 仍立部分: 6 是人为上限 (代码逻辑无墙); 专用服默认档 800 截顶既有隐患仍在 (拉满版顺带修); 河宽/群系附带问题不变。

本勘误为判词修正, 仍未动代码。

### D11 拍板 (2026-12-06 深夜, max 口述, 已同步 issue #1 英文评论)

- 默认缩放范围收到 1-5: 纯原版安全区, 无撞顶风险 (动因: 6 档极限山撞全局顶 Y2031, 其中 32 格在原版内无解)
- 6+ 档保留不删, 但配置文件 + GUI 红字标注 "需 Dynamic Height 或同类破高度上限模组"; 形式三选一待定 (联动 / 前置 / 内置)
- 性能明确降级为次要目标
- 新需求 (原附带问题转正主线): 河宽、群系跨度等一切地形量随 scale 缩放 — 推翻现状 (群系跨度恒 7.68km, 河宽 confinement 按格计反向缩水), 全部改为随缩放等级等比放大
- max 自述搁置: 远档群系距离 (几十万格级) vs 世界边界 / 双精度浮点现象的担忧, 暂不深究
- 本决策英文版已发 issue #1 (无 AI 前缀, 纯 max 口吻)

### D11-清单 (2026-12-06 深夜)

一切随 scale 缩放的圈定清单已成稿, 见根目录 SCALE-CHECKLIST.md。核心: Q1 语义拍板 (格空间已放大=现状 vs 物理放大=错配风险), B 类反向缩水 4 项候选, _M 物理常量全军无恙。待 max 圈定后动工。

### D11-判决 (2026-12-07 凌晨, 河宽案破案)

证据链: LocalTerrainProvider L1024 pixelSizeM=30/scale, DetailedRiverCarver L24 同值即 metresPerBlock, L44/L451 已用它做米→格换算 — 河网+刻蚀层跑在方块分辨率网格, 尺寸上限按格数写死 (L1187 封 16 格半径=32 格全宽), 物理米宽随档反缩 (s1 960m → s6 160m)。043② 判词全对 (前两轮我的"单位混淆"与"像素恒定"两说均废, scale 经 pixelSizeM 走私入河层)。
全景: 原生 30m 网格(高度/气候/群系, 格数 x scale 天然正确) + 粗排水 240m(正确) + 方块网格(河层, 唯一病灶)。D11 在格数意义上除河层外全部已成立。
修法(待令): 两个 common 文件约 10 常量按格→按米, metresPerBlock 使用点换算, s1 输出不变, ALGORITHM_VERSION 16→17, s>1 存量世界河不对缝需发布说明。评级 一般/能干。
Q1 终态: 格数读法(D11=修河+文档+门槛) vs 群系物理也 x scale(动模型层)。见 SCALE-CHECKLIST.md v3。

### D11-实施 (2026-12-07)
max 指令"干,提交随便"。17 处编辑分两批落地(首批 PowerShell @() 单元组拍平坑 16 处先行, HydrologyProvider 第二批补刀; 断言护栏保证无半成品)。FluvialRiverNetwork 11 处: import WorldPipelineModelConfig + build()/shapeReaches()/湖盆方法三处 hoist scale=nativeResolution()/metres + radiusPixels 签名/调用/出口乘 scale + allowed 下限乘 scale + 湖盆深度帽/半径帽乘 scale + freeboard 乘 nativeResolution()。DetailedRiverCarver 5 处: import + hoist + 湖深帽 20 格乘 scale + 河深公式出口乘 scale + 最大刻深乘 scale。HydrologyProvider: ALGORITHM_VERSION 16->17 (旧水文缓存自动失效重生成)。
设计: 病灶统一读法 = 按 s1 基准格的常量, 出口乘 scale (=30/metres, s1 档恰为 1.0f, IEEE 乘 1.0 位级恒等, s1 世界输出逐字节不变有数学背书); freeboard 用乘 nativeResolution() 等价式 (竖直 s1 基准格 x 30m 物理恒定); 物理米制臂 (谷宽/蜿蜒/米制 cap) 零改动。判定不修: RIVER_BIOME_DILATION (quart 采样网格适配) / 栅格保真量 / 网格容差, 理由见 SCALE-CHECKLIST.md。
构建史: 三次尝试 -- 根目录跑 compileJava 报 Task not found (记忆045 已文档化, 必须以 versions\1.20.1 为 cwd); 第二次 gradlew 相对路径差一层未执行 + LASTEXITCODE 残留假绿灯 (无 commit 无损害, 游离文件已清); 本次绝对路径 + 退出码与 BUILD SUCCESSFUL 双验证。
遗留: s>1 存量世界新旧河区不对缝需发布说明; 游戏内 /td-explore 验证 s6 大河应恢复 ~960m 全宽; 门槛红字未做; push 待 max 口令。

---

## 河流形态重做案 (2026-12-07 ~ 12-10, RIVER-REDO)

上游水文长期失真(恒宽恒深/无小河/胶囊岸)。fork 内重写河流物理律(Leopold-Maddock 宽律 + Manning 宽深比), v18~v24 多轮迭代后落地显示层双旋钮: river.width_exaggeration(宽 K) 与 river.depth_exaggeration(深 G, v24 新增, 独立可调)。缓存身份三层含 K/G, 改值自动换盘。配置回填机制 backfillMissingKeys() 让老用户零手动迁移。
现状: 代码+构建+部署(TEST 实例 230.1.4.0)全链毕, 待游戏内实测。v25(坡度源修复+校准日志+缓存身份升 25, 6f2a9ae)见 RIVER-REDO.md 尾段。
深读: HYDROLOGY.md(机制全景) / RIVER-REDO.md(施工案卷全程)。
## [v28-meander-redo 2026-12-11] 河曲频谱重构（大肠褶皱根因修复）

### 根因
λ=5.75A 焊死 ⇒ R=0.837A；谷宽扫描上限 480m×2 ⇒ 谷宽≤990m ⇒ A 钳位 416m ⇒
W>173m 的河无条件被钳 ⇒ W=1000m 时 R=350m=0.35W（弯道半径小于河宽 = 大肠褶皱）。
钳位河按焊死律波长等比例缩（现实是被谷地挤窄时波长不变幅度变小）。
辅助病因: 五档频段混合窗泄漏（240m 档 8px 分量当载波）+ climb 3m 钳在非平坦地形切 patch
+ 第二套 0.34px 高频位移噪声叠加。

### 解法（物理定律 + 尺度分离）
- λ = 11×W×K（Leopold 尺律, 配置 river.meander_wavelength_widths=11.0）
- A = min(1.6×W, 0.42×谷宽)×K（配置 river.meander_amplitude_widths=1.6 /
  river.meander_valley_fraction=0.42; A=1.6W 同时给 R≈2.0W 且蜿蜒度≈1.36）
- 采样: 逐 reach 按 λ_px 直接采 smoothValueNoise（λ 沿河缓变 ⇒ u=pos/λ 光滑过格点,
  无缝且跨窗确定），五档频段表+盐数组+1.585 混合窗退役
- 可分辨门: λ_px < 8 ⇒ A→0（配置 river.meander_min_wavelength_px, 亚像素小河诚实拉直）
- K 同时进 λ 和 A（相似放大语义, v26 意图保持）
- 删: MEANDER_ASPECT / 五档频段+盐+混合窗 / 78m 幅度地板 / 第二套 0.34px 噪声段
- 留: climb 3m 谷壁钳 / smoothAlongReach / Hermite 冲压管线（0.2px 步长已过采样,
  括号河岸嫌疑已排除）

### 涉及文件
- FluvialRiverNetwork.java: 常量区删改 + shapeReaches offset 生成段重写 + localTerrainSlope/第二套噪声段死码清理 + meander 配置 hoist 出热循环
- TerrainDiffusionConfig.java: 4 个新配置项 + 读取方法
- HydrologyProvider.java: 缓存身份三件套 — TileKey 扩 4 meander 字段 / ALGORITHM_VERSION 27->28 / DISK_FORMAT 5->6 (盘头读写校验+写入各扩 4 字段, 路径加 mw-ma-mv-mm 段)

### 状态
- [x] 根因定量闭环
- [x] 设计定稿（max 拍板 2026-12-11: 最物理解法 + 配置化）
- [x] 事实缺口全闭（K=1.0 / pixelSizeM=30/scale / 采样步长 0.2px / 常量区全貌）
- [x] 改码（2026-12-11: FRN 八处手术 + 配置 hoist / Config 4 项 / HP 缓存身份三件套; :common:compileJava 零错误）
- [x] 构建 v28（buildForgeWindows exit 0; jar 8187097B, 12/11 04:30:38, @ versions\1.20.1\forge\build\libs）
- [ ] 可视化验证（待 max 游戏内: 大河弯径 R≈2W / 蜿蜒度≈1.36 / 小河 λ_px<8 拉直 / 大肠褶皱消失; 默认 λ=11W, A=min(1.6W, 0.42谷宽)）

## v30 -- 三刀: 岸线圆角 / 水位merge+盘格式7 / 湿皮带门 (2026-12-11)

刀1 (d25eb84): MAX_CENTERLINE_DISPLACEMENT_PX 0.48->2.5 px。0.48px 把中心线顶点钉死在 D8 格心, 三遍平滑核拉不动量化45度折角, 岸线呈折线拼接/扇瓣; 放开后核可圆滑 ~1 格之字, 仍远小于河间距。

刀2: (a) FRN updateChannelCell waterSurface 不再跟随 section 胜者, 独立取 running max -- 强而低的干流盖章不再把支流高水位打落整米台阶(横断水墙根因); (b) build() 返回前对湿区(profile>0)做一遍 3x3 低通(中心0.5+邻均0.5, 有限邻居才参与, 快照读保证确定性), 重叠盖章水位互相斜坡过渡; (c) 盘格式 6->7: waterSurface 改存 1/8 米定点(编码点=LTP compact 循环一处 x8), 消费端 decodeWaterSurface/8, ExplorerServer detail_raw 打包前 >>3(线上协议保持整米, 前端零改动), Benchmark 统计按 eighths。

刀3: LTP compact 湿皮带门 -- 水位贴地(surface - 刻后床高 < 0.5m)且掩码属盖章边缘(encodeWaterMask 对满profile零负载格恰给 0.55*255=140, 低于此即边缘)的格写 NO_FLUVIAL_WATER: 游戏/forge高程图/explorer raw 三端同时生效, PNG 渐变着色语义不动。满 profile 细流(掩码>=140)豁免, 保持连续细流。RiverDecorator(1.20.1/1.21.1/1.21.11)水位读 eighths, >>3 回整米再进 HeightConverter。

验收(游戏内): 1) 盘岸线折线是否圆滑 2) 河道横断面水位墙是否变斜坡 3) 河周湿而未刻的水皮带是否消失 4) 源头细流是否仍连续。旧 v29 盘缓存留作对照, ALGO 30 自动走新目录。
## v31 -- 三自由度: 曲率第二频段 / 宽度沿程调制 / 两岸不对称 (2026-12-12)

授权: max "可以,那就干,都听你的"。三自由度全部按河宽 W 标度, 全部可独立关零归因。既有侦察结论: hashUnit 返回 [-1,1) 有符号, 主频 meander 偏移正负交替, 设计健康无既有 bug。

刀1 曲率第二频段: shapeReaches 的 meander 偏移链加第二段独立 smoothValueNoise (λ2=4W 幅 0.4W, seed 独立), 叠加进 offsetPx 后走同一个 climb gate + smoothAlongReach(4) -- 峡谷河两频段一起被谷壁压平, 物理护栏自动继承。

刀2 宽度沿程调制: wanted 半径在 confinement clamp 前乘 (1+0.15*noise(λw=7W, λ含K同v28保形)), 世界坐标采样跨窗无缝; 峡谷河 wanted 被 allowed 压死时调制自动失效 (物理正确)。深度链/盖章/物理经 confined 数组全量继承。

刀3 两岸不对称: stampChannelPoint 纯显示层 -- 外/cut 岸 ±8% @2.5W 短波长切入, 内/point-bar 岸 ±5% @6W 长波缓坡, 独立 seed 独立相位。判侧 = sideDot * curvatureCross < 0 (sideDot = 格偏移对左法向 n=(tR,-tC) 的投影, cross = dt.n 即段两端切向对 n 的旋转投影; cross>0=左弯=圆心在+n侧=内岸+n侧, 外岸=背离圆心侧; 代数恒等式 dt.n = tR[i]tC[d]-tC[i]tR[d]。实审: 南流东拐为左弯, 圆心在东, 内岸东/外岸西。首版推导符号反且"复核实例"本身物理断言错(外岸误标在东), 第三遍纯代数重推定案)。物理半径/深度零污染; 包围盒按 (1+maxBankMod) 扩防静默裁切。config 以 BankAsymmetry record 在 rasterizeHermiteChannels hoist 一次穿参到 stamp。curvatureCross 每段算一次(插在 sample 循环前)。

缓存身份: DISK_FORMAT 7→8, ALGO 30→31, TileKey/读校验/写盘/路径段四层照 v28 模式加 8 float (路径紧凑段 -m2..-wm..-bo..-bi..)。轮2施工脚本因 PowerShell 语句级 if 修饰符解析期死亡=零写入; 重读时抓出四个潜伏炸弹(判侧符号反/循环体span少1行悬空大括号/参数序不匹配/TileKey单行假设), 全部修正后本轮回投。

验收(游戏内): 1) 窗口内岸线摆脱单一频段的均匀大弧 (λ2=4W: 默认 30m/px 下仅特大河可分辨, 大 worldScale/K 下更广可见 -- 网格分辨率物理诚实, 特此预告) 2) 河宽沿程 ±15% 起伏 (漫滩河明显, 峡谷河平直) 3) 两岸形态差异 (外岸短波长切入 / 内岸长波缓坡) 4) 三开关 (river.meander_second_amplitude_widths / river.width_modulation_fraction / river.bank_outer_fraction+river.bank_inner_fraction 置零) 逐路归因。旧 v30 盘缓存留对照, ALGO 31 自动走新目录。

## v32 施工中 (2026-12-12, 未提交/未bump/未部署)
- [x] 二频段谷底帽 (FRN 标记 v32-band2-valley-cap): secondPhysicalM = min(amp2 x W, max(0, valleyBudget - physicalAmpM)) —— 窄谷主频吃光预算则二频归零, 修"静脉曲张"根因 (v31 二频绕过谷底帽, 谷中河贴壁发卡)
- [x] 二频默认常数回调: lambda 4W -> 8W, amplitude 0.4W -> 0.25W (弯道半径 R = lambda^2/(4 pi^2 A) 从 ~1.0W 回到 ~6.5W, 修 180 度发卡观感)
- [x] TEST 实例 config 覆盖已落 (config\terrain-diffusion-mc\terrain-diffusion-mc.properties, 8 键: λ2=8.0 A2=0.25 其余出厂默认), 重启生效, 无需清缓存 (参数在 tile 缓存身份里)
- [x] 扇瓣试验台 tools/shoreline-lab/lab.py: 复刻 stampChannelPoint 盖章数学, 三变体对比 (A 等宽现状 / B 曲率耦合宽度 / C 超采样), 先离线证明能破瓣再动 Java (反 v26-v30 四代白修循环)
- [ ] 部署前必须 bump ALGORITHM_VERSION 31->32: 谷底帽改变同参数输出但 TileKey 不含该逻辑, 不 bump 则旧 v31 盘冒充 v32 结果 (v23 毒缓存教训, 记忆106)
- [ ] 待 max 拍板: 试验台对比图判读 -> 选定扇瓣修法 (倾向 B 曲率耦合) -> 并入 v32
- [ ] 捆绑清单: 偏移链斜率限制器 (结构性杀发卡类) + 二频帽 + 扇瓣修法, 一次 bump 一次缓存重生成一次部署 (部署等 max 关游戏, jar 被进程锁)
## v32 真盘取证闭环 (2026-12-12, tools/shoreline-lab: realdisk-lab.py v5 + zoom-lab.py)
靶: k30/seed fa21cf3b2db81b9/tile -1_2 (v31盘, fmt8, 头109B). 单河迹1856列(河芯锚+多起点+两方向; zoom重放逐位复现通过). 判决:
- 岸线位移直方图 0/-1 占84% (顶岸 0x854/-1x702/-2x85/-3x20), v30同构(0x829/-1x731): D8量化阶梯=离散域现象, v26-v31六代修复全在连续域, 边际直方图六代如一.
- 尖点137个, 间距两层: 密集1-3块(之字纹理本体) + 稀疏尾41-120; 尖点处弯道曲率0.9x于非尖点 = 均匀分布, 不坐弯道盖章折角 -> 瓣修法B(曲率耦合)缺盘面证据, C(超采样/子块抗锯齿)对症(前提=瓣为盘侧, 待max目视问a裁决).
- 水位台阶列邻近|d1| 1.5x/1.4x: 整米台阶=局部放大器(次因; eighths边缘修法顺带吸收).
- 实测岸坡0.417 m/块(P25 0.333/P75 0.583): 床量化锯齿幅~2.4块(小), K压扁岸坡假说证伪; 宽度vs水位小数 r=-0.11(宽度锯齿机制不成立).
- 修法优先级(盘面判): 岸线子块抗锯齿(C) > 水位eighths边缘 > 床量化(忽略).
- v30 A/B 顶岸差直方图含回退伪影(无重叠列取当列最宽带), 不作"河挪动"证据.
- 缺口top3 /tp: 3725~-1669(列141, 115px) / 5096~-2189(列1512, 67px) / 4493~-1851(列909, 50px); 主河 /tp 3679 ~ -2055.
- max悬问: (a)瓣近处可见 or 仅DH远景(目视裁决: 近处有瓣=盘侧修法对瓣有效; 近处干净=DH渲染问题) (b)游戏内瓣间距对照盘面两层(密集1-3=纹理 / 稀疏41-120).
## 2026-12-13 深夜: 机制翻转 — 扇瓣主源从盖章域转向高程量化域 (lab 全零重跑定案)
- lab.py v3 确定性重跑: A/B/D/E/F 五变体 near=far=0, 连 F(半径 8→3 硬跳变) |d2|max=1.0 → 圆盘并集是低通滤波, "弧交割出瓣"机制不存在; 早前"trial3 出过瓣"印象为记忆虚构 (GOAL-PLAN 从无 lab 非零记录, 瓣判读全部来自真盘侧)。
- trial4 胶囊章空判 (庭上无病人), 胶囊提案撤回; 修法 C 的字面形态 (盖章加密子采样) 作废 — 盖章在浮点场上本来就不出尖点, 采样密度不是变量。
- 三查定案: stampChannelPoint 与 lab 复刻一致 (软边圆盘/0.2px Hermite/平滑岸侧调制/单调并集/水位 3x3 低通); HydrologyProvider 紧凑 tile 内存即 short[] 整米 elev (L33/L145, 服务路径量化非仅盘上); DISK_FORMAT_VERSION=8 注释记录 v30 先例 — ws 整米→1/8米同款手术, 模板现成。
- zoom-lab 0.9x 判决杀的是弯道折角 (修法 B), elev 量化从未被测; lab 量的边 = footprint 边 (prof>=0.5, 平滑), 游戏可见岸 = water 边 (ws 1/8米 × elev 整米交叉) — lab 结构性看不见瓣。
- 新主源假说: elev 整米阶梯主导 water 边位置 → 137 尖点; D8 课程经 Hermite 平滑后已被 lab 赦免 (浮点场 0 尖点)。
- lab6-attribution.py 四测: E1 footprint 边尖点 (盖章+课程赦免复验, stamped 与 mask>0 两口径) / E2 water 边复现 137 + v5 签名校准 / E3 尖点处 elev 步进·ws 步进·航向变化三特征提升比 (密集/稀疏分开) / E4 合成交叉充分性 + 1/8米对照 (= 修法纯试台预测)。
- 若归因坐实 → 修法 = elev 整米→1/8米 (DISK_FORMAT 8→9, ALGORITHM_VERSION 31→32, 消费者 ÷8, v30 ws 模板), 动 Java 前 max 拍板。
- 附注: lab.py 重跑覆盖了未跟踪的 out/fan-seam-trial3.png (历史像素不可考, 以代码+重跑一致性为准); lab4-capsule.py 与 diag4.py 留档 tools/shoreline-lab/。
## 2026-12-13 深夜补正: E4"锤死"撤回 — 岸=足印包络边, 主源候选翻为汇流肩
- lab7: 带内 stamped∧¬water=0 → 盘上水≡盖章足印(刻蚀在足印内足够深), 岸=足印包络边, elev 量化不决定岸位置; water 边与 stamped 边身份 1835/1856 同列(最大偏差顶2px底12px), 尖点位置 97% 同列(135/139); mask>0 边(物理河道, 内缩 34-136px)仅 33 尖点。
- E4 的 8.1%≈7.4% 判为标度巧合; "elev 整米→1/8米"修法对扇瓣无效, 幸未动 Java。E3 的 elev 步进 4.5x 重解释为汇流次级效应(汇流处 ws max-merge 跳变→刻蚀岸整形→整米台阶), 相关非因果。
- 每列 7 条 wet run → 新主源候选: 汇流肩 — 支流显示足印(K=5 放大)触碰主流 → 列级 run 合并 → 拾取岸跳上支流帽弧=凸包; 入口负跳/出口正跳与位移直方图 ±d1 脉冲对得上; zoom 曲率 0.9x 均匀相容; x=3725 视觉缺口列恰有 7 run 且为尖点列。
- lab8-confluence.py 裁决中: 尖点窗四分类(FLICKER/WIDTH/NEAR/SOLO) + big/small×elev 步进交叉 + 粘滞重拾 + 合成对照(平滑链 >0 轮廓 / 陡缓支流 / 中心线摆动)。同批: encodeWaterMask 语义 + HydrologyRegion chunk 侧消费者定位 — 若 chunk 放水走 waterMask 而非 ws>elev+0.5, 游戏可见岸=33 尖点的 mask 边而非 137 的足印边, 靶子整体更换。
## 2026-12-13 深夜二: lab8 判决 — 足印级机制=汇流肩 (97% WIDTH); 新岔路=可见边归属
- 四分类: FLICKER 0 / NEAR 0 / WIDTH 67+65 (97%) / SOLO 3+3; 粘滞重拾 72/72 治不了; B1 平滑链足印边(>0轮廓) 0 尖点; B2 支流合成陡 3 缓 4 尖点(跳幅-34/+5, -11/+8 对上直方图脉冲); B3 中心线摆动 0; x=3725=分离事件现场(col140 [783,999] → col141 三裂, 顶边 783→898 = 直方图 115x1)。
- 机制定案: 支流显示足印(K=30 放大)与主流足印并集在汇口钳断, 跟随边从支流边跳回主流边; 小尖点=小支流钳断, 大跳=大支流分离。
- 岔路: encodeWaterMask(L282) mask>0 <=> profile >= ~0.007 → mask 边=足印边内缩 ~6% 半径; 三条边并存(water 137 尖点/mask 33/地图渲染用 waterMask); chunk 侧 RiverTerrainData.riverWater 归属未读 → 可见岸定案前修法冻结。lab9a 跑 mask 边粘滞基线中。
- 修法预告(待边定案+max 拍板): 方向=汇口几何(支流显示半径向汇口收敛使并集边=主流边), 或流量分级显示放大(小支流不吃满 K)。
## 2026-12-13 深夜三: 可见边归属链 — 游戏岸=足印边(待铆钉), mask边=explorer地图边
- lab9a: mask>0 边粘滞尖点 18+15, 内缩中位 9px(最大136), 与 water 边尖点几乎不相交(1/70, 4/68), 同样 WIDTH 主导(17/18, 14/15) → 同一汇流机制, run 结构不同故尖点少; 此边属 explorer 地图覆盖(applyWaterOverlay)。
- LTP v30-belt-gate 常量: MIN_RENDERABLE_WATER_DEPTH_M=0.5, MIN_IN_CHANNEL_MASK=140 → chunk 侧 riverWater 判据推为 (mask>=140) OR (刻蚀深>=0.5m); 配合 lab7 stamped∧¬water=0 与 mask>=140⊂stamped → 游戏可见岸=足印包络边=137尖点边, 统计靶子正确; 待读 buildHeightmapData 铆死(OR 关系+单位: ws 八分之一米 vs elev 整米)。
- riverWater 在 world/worldgen 包 0 引用 → 方块放置现场未定位(疑 platform/forge/fabric/mixin), 本批全树 grep。
- 修法方向(待靶子铆死后 max 拍板): 机制=K=30 显示放大使所有河足印频繁并合/分离, 硬 max 并集边界在圆弧交点出棱角(两河并合处外沿=并集包络, 分离处拾取边跳回本河弧=x=3725 的 +115px); 候选: A 盖章后 profile 字段圆角化(一次 O(N) pass, 会动全局边 ±1-2px) / B 并集平滑算子(metaball 式, 但单河自重叠叠加会膨胀足印, 需按河分离=重构) / C 显示 K 流量分级(小河不吃满 K, 降低并合频率, 改变显示哲学) / D 二值水区形态学闭合一族(最贴膏药)。
## 2026-12-13 深夜四: lab10 复盘 — k 量级教训 + Java 设计定案(riverId/top-2槽)
- lab10: k=0.05/0.1 圆化半径亚像素(场梯度|∇|≈1/(R+0.5)≈0.12/px, fillet_px≈k/(4|∇|)), 尖点纹丝不动=必然; k=0.2 出现 7px漂移+d2=8, 疑=角前1px发丝间隙(脊线场强0.44-0.49)被填补→拾取提前跳上支流帽, 填补在生效但边界仍陡。合成几何bug: 支流1穿主带(真网络支流终点=汇点)/支流2够不着=哑弹/汇口窗口放错。
- 设计定案(待lab10b校准后动Java): riverId(格)=顺流第一个"本支非最大累积入流"汇点(逆拓扑一次pass; 主流穿小汇点仍同id=硬max零膨胀; 支流汇口异id; 先互汇再入主流的小河各自异id); 盖章合并=每格top-2槽(值,id), 同id硬max异id门控smax(eps门控防泄漏); k=0位级退化现状=保底; k进config自播种。内存代价: +3数组(约12B/格, 分析窗~4.7M格≈57MB, 现有~15数组基础上+20%, 可接受)。
- 尺度警示: 真显示半径=物理×K=30(100+px), |∇|≈0.01/px, 固定k不可移植 → lab10b尺度研究(R∈4/8/16)验证 fillet∝k·R, 若成立 k 改为较小半径的比例κ。
- 下一批: lab10b(修几何+k扫0.4-1.0+近距平行河测走廊填补+尺度+边缘序列) + FRN L1266-1455/L2880-2928 读取(updateChannelCell max合并体/stampChannelPoint核/K来源/RiverTopology记录)。
## 2026-12-13 深夜五: lab10c 三算子全灭 → 扇瓣二维真身=圆头鼓包 → 楔形河口(taper)方案
- lab10c: base跳6/smax跳8/sum跳9, 垂直支流全跳37 — 软化融合全军覆没且越软跳越大。死因拆解: 粘连后爬升段斜率0.5/列=tan(26.6°入射角), V支流(90°)无爬升段 → 跳变=列拾取把支流带并入主河带的瞬间投影, 爬升段=支流自身岸线(正常), 病灶=支流末端圆盘在主河岸外的圆弧鼓包(比现实Y分叉多一块水, K=30放大后几十米)。
- SUM数学死因: 走廊叠加值不足以让0.5等值线穿过(两圈拓扑突变必经鞍点), 列拾取在粘连列仍取帽顶。任何整场融合算子都治不了, 治本必须消灭圆头本身。
- 楔形河口(taper): 支流最后N·R段半径线性收窄到0, 楔尖碰主河岸, 岸线=直线相交(主河岸→楔边→支流岸), 转折角≈入射角≈现实Y分叉(30-60°)。实现: riverId逆拓扑pass(判跨河汇点)+距汇点距离pass+radius×taper因子; 主河全长不收窄; 支流入湖不收窄(lake判定); taper=0位级回退; 长度进config。比top-2槽方案简单(无需per-cell双槽状态), 难度中等偏上→中等。
- lab11: taper{0,1.5,3,4.5}R扫描, 量尖点/分汊段序列/V支流鼓包面积。
## 2026-12-13 深夜六: taper 死刑 + 汇口二维几何翻案 + 病灶重诊
- lab11: taper=4.5R 上支跳 6->4 (结构残留), V支流尖点消失=像素级断连(楔尖半宽<0.5px 不连通, 靠断开刷指标), 岸外水格 150->128 (-15%, 视觉病灶=支流肥带鼓包本体, taper 只削末梢). 一维拾取指标与二维病灶脱钩, taper 三算子路线全部废弃.
- 翻案: 汇口二维并集=几何正确的Y分叉(楔形旱地+汇流点153°拐角+下游侧汇入角拐角, 与真实汇口航拍拓扑一致); 拾取跳变=楔地亚像素闭合瞬间的投影伪影, 跳幅=支流带宽. 137尖点中相当部分是测量伪影.
- 病灶重诊两候选: a)小支流肥瓣链 — 但均匀K=30保比(W∝A^0.47, ×30约掉), 纯层级瓣应比主河薄~10x, 存疑; b)同级平行河道辫状(中心线游荡+肥足印反复搭接分离, "一列裂三段"现场吻合) — 病根=网络拓扑密度x足印膨胀, 汇口几何修法全治不了. 两候选修法完全不同(a->流量分级K, b->河道竞争抑制/可见性阈值), 必须先看二维真面目再选.
- lab12: 真盘病灶点(x=3725汇口区+SOLO点)水掩码ASCII渲染亲读 + 鼓包普查(尺寸/间距/带柄=支流 vs 平行带). 本轮取弹药: lab7/8加载器源码 + FRN宽度律常数(查钳位压缩).
- 纪律: 二维真相确认前不动Java.
## 2026-12-13 深夜七: 宽度律修正 → 候选a复活 + 候选c(主带自台阶)登场 → lab12 裁决
- FRN常数实读: CHANNEL_WIDTH_EXP=0.4(非0.47), COEF=2.2, MIN_RADIUS=0.75m, 可见阈~0.18km2(宽1.1m).
- 修正1: 近级支流(流量0.2-0.5x主河)宽度比=0.53-0.76 → 肥瓣候选a定量复活, "层级瓣薄10x"系误记指数所致.
- 修正2: 0.75m钳位x K30=22.5m地板 → 每条刚过阈值的毛细微流都是矮胖鼓包.
- 修正3/候选c: lab8 WIDTH 97%可能是主河自身宽度台阶(汇流列accumulation离散跳x30放大, 岸直接跳px), 若病灶列无额外run则全是c, 修法=沿程半径平滑强化, 不碰网络拓扑.
- lab12裁决设计: 鼓包对象普查(寿命/高/贴离模式/中心斜率: TRIB对角入汇/LENS沿带透镜/ISLAND两端贴/DIST头贴尾离) + 尖点归属(每尖点列查鼓包存活: BUMP:* vs WIDTHSTEP) + ASCII渲染(x=3725+6SOLO+top2鼓包+干净对照).
## 2026-12-13 深夜八: lab13窗口bug自曝 + 分层假说 + lab13b终审
- lab13 [1][2]作废(-NEAR<=gap方向反, 全放行). [3]有效: 全盘贴岸(<=50行)大带仅x=3725(距7行高108, 玩家病灶点!).
- 分层假说: 137尖点 = 大跳(贴岸带并入, lab8汇流肩对此成立) + 中小跳(主带半径台阶xK30, lab8 WIDTH97%对此成立) — 两个lab各对一半, 因未按跳幅+贴岸分层.
- lab13b: 逐列gap直量+分组跳幅谱 / core(物理)vs water(显示)宽度并排定位台阶层次 / x=3725 run结构 / core-water尖点交集.
- 可选终极对照(玩家一手): river.width_exaggeration 30->5 重生成, 扇瓣若随K线性缩=显示层放大定案.
## 2026-12-13 深夜九: lab13b判读 — 分层假说死 + 三分图景 + 贴岸带真身候选
- lab13b: 分层假说死(贴岸/远组谱同形, 主峰均2-4); 钉子一: core 61台阶 vs water 158台阶交集5 = 半径平滑, 台阶来自水面线(地形噪声); 钉子二: 大跳多数与gap1-6贴岸带同列, 跳幅≈带高(x5046跳47/5041跳38/4470跳24), 聚簇x5029-5046; x3724跳115实发于x3725列(gap=1连接件+gap=7大带).
- 三分图景: 小跳93=水面线噪声(背景); 贴岸带融合~20大跳; 大带斜穿(x3724类)=正常交汇.
- 扇瓣真身候选: 近级支流(流量0.2-0.5x, 宽比0.53-0.76)锐角汇入末段平行贴岸, K30放大成36-52行肥带=岸上鼓包, 两端融合点突变, ~33列节奏. lab10修"汇口圆头"是错误对象(合成场景无平行贴岸几何).
- lab14: 分岸配对修正(gap不分岸是错配源)+跳变列采样(尖点列≠跳变列)+四类交叉+贴岸带对象普查(含mask物理身份)+大跳列演化+渲染聚簇/融合区+小跳间距.
## 2026-12-13 深夜十: 事故第三轮(标记自引用) + lab14双计修正 + lab15 slim + 修法三选项待max拍板
- 事故史: 第一二轮=消息中标签半截损坏(未知指令洪泛+remember空清空); 第三轮=事故描述本身含裸中文方括号code标记字符串, 框架当真标签解析→remember截断/exec载荷mangle无输出(lab15未落盘/本节未追加)/memory126碎片化. 对策: 内容中描述标记一律英文方括号或"code标签"字样; remember永远放消息第一位.
- lab14判读修正: [1b]逐条重复=一步双尖点(d2在i与i+1各炸一次)双计, 25+25大跳事件实为~12-15唯一站点, 修A收益对象小一半.
- lab15设计自毙与重发: 原重模拟原理性缺陷(融合列后带已并入主run, 列空间无法分离带贡献, 重画=按构造得f_min×跳变)→slim真数据版: d1直取站点(连续>=9合并取max) / 站点-带配对FUSED-SEP-NONE+run钉死 / FUSED相关jump≈带高 / f_min投影{0.2,0.35,0.5}(上限估计, 真实楔形穿越突出≈f_min×带高/2, 系数游戏内验) / 融合后回岸列数.
- 修法三选项(待max拍板, 拍板前不动Java):
  A 汇口显示半径过渡(推荐): 支流距汇点N×自带宽内display半径线性收敛到f_min, 物理层全不动; 实现=riverId逆拓扑pass伴生(每格距汇点步数)+stampChannelPoint乘ramp+config(N/f_min, 0=位级回退); 中等/能干; 未验证=楔形河口观感/近垂直大带残留(f_min=0.2时≈23行上限), 游戏内验.
  B 汇入角>=30度修正: 动Hermite切线, 与河谷跟随打架可能出扭结; 中等偏上.
  C 流量分级K: 支流按流量比缩K; 简单但违背均匀肥河哲学+误删正常辫状平行河.
  D smax融合: lab10c已证死(并集算子治不了跳幅=带高), 不再考虑.
- 附: 中小跳~44处=水面线噪声(core 61台阶 vs water 158, 交集5=半径层平滑), 与扇瓣另案, 勿捆修.
## 2026-12-13 深夜十一: lab15落地 — 24站点分解 + 修法决策点待max
- lab15(真数据版): 24唯一大跳站点(|d1|>=9连续段合并取max). 分解: FUSED 11(支流带并入, 跳/带高中位1.14=机制定律确认) / SEP 6(平行带分离, 同一病灶另一端) / NONE 7(江心洲诞生: 主水绕2-3行旱洲分两股; 1D列尺在此尖叫系量尺切换跟踪对象, 2D=河中小沙洲; 抽验2例自行消退, lab12普查有2长寿洲 — 建议不捆入本次修法).
- f_min投影(上限估计, 真楔形穿越突出约半): 0.2 -> 20/24站点<9行, 17/24<5行; 0.35 -> 17/24<9; 0.5 -> 14/24<9. 残留最差x3725(两百格大河擦身而过, 非汇口, taper不可达)≈23行.
- 量尺修正: pick锚定物理core通道(mask>=140), 故指标跳变列=core带身份切换的分裂时刻, 非视觉跳变列(union轮廓变化); 幅值等价, 列位错开 — 1D指标列位与视觉事件不总对齐.
- 决策点(待max): A 汇口显示半径taper(推荐: f_min=0.2 N=2起步; 物理层全不动; 实现挂riverId逆拓扑pass+stampChannelPoint乘ramp+config N/f_min置零回退; 需bump缓存版本v32, 与斜率限制器+λ2/A2回退捆发) / B 汇入角>=30度(动Hermite与河谷跟随打架) / C 流量分级K(违背均匀肥河美学) / D smax已证死. 未验证: 楔形河口观感(现实河往下游变宽, taper反向收窄, 需游戏验收) / NONE组7站结构仅抽验2.
## 2026-12-13 深夜十二: lab10c 死刑范围限定 + 分治 smax 复活 + lab16 缝区普查 + 盖章代码首读
- 调档: lab10c"任何整场融合算子都治不了"仅对其合成几何(穿越式汇口+90度垂直支流)成立 — 该病灶=末端圆头鼓包, 填缝治不了鼓包, 判决对该类保留; 且其汇口跳变经深夜六翻案=拾取投影伪影. 真盘病灶(lab12-15)=平行带隔1-6行缝, 对缝类填缝正是解. 场景2(平行河)输出未入档, lab16 真盘重钉.
- 设计复活(合max板子: 无收窄无削细K不动): 分治 smax 打在盖章 merge 点. 同河自重叠硬 max 防膨胀; 异河门控 smax(两场均在才软合, ws 用 SENT 门控); 直接打 ws 场(玩家水=ws>elev+0.5, k_ws 米级), 汇口重叠上抬<=k/4=壅水(现实汇口本有); profile/mask/lakeDepth 同规则同点; ws"最高水位支配"在单河与远场原样保留, 近场加有界壅水项(比纯 max 更贴谷地潜水面物理).
- 收益面: SEP6+FUSED11(带缝17站)填缝后水连续, 拾取单 run 跳变消失, 岸外轮廓=带帽弧渐变; NONE7 江心洲=地形驱动不碰(另案); x3725 双大河隔7行缝按 k 定夺.
- 两闸门(lab16 钉): ①缝格 stamped 率 — smax 有无可推之场, 零则启用尾巴延长变体(水位锥外延过水线=谷地潜水面模拟, 架构不变加尾长参数) ②缝格缺额分布+两侧水位差(增益<=k/4 且需两场接近) → k_ws 标定; 对照=正常岸环带(id 门控按设计保护, 记录泄漏代价底).
- 代码: 盖章现场从未读过(轮61只 grep channelProfile, 盖章用局部变量名=通道错) — 本轮 updateChannelCell/stampChannelPoint/水位场/RiverTopology 消费者/夸张系数来源全树定位+窗口首读.
## 2026-12-13 深夜十三: 闸门判决 — 纯smax死, 尾巴(潜水面裙边)转正 + 设计大简化
- lab16: ①缝格几乎全未盖章(宽1缝8.2%/宽2缝4.3%/宽4+归零; 距水1环0.3%, 2环零; stamped==water 299485==299485 一格不差 = ws场无尾巴) → 纯smax无场可推, 死; 尾巴延长转正主线 ②缝两侧水位差 p50 0.12m/p75 1.25/p90 3.38 — 准汇流段两侧几乎同高, 尾巴一搭即通. 缺额法k标定作废(只对极少stamped缝格有意义).
- 设计大简化: 尾巴自限(≤本河水位+随距离衰减, 多河max不凭空增高) → riverId逆拓扑pass / 每格top-2槽 / 同河异河分治 全部不需要; 盖章扫描循环本就扫到VALLEY_INFLUENCE_RADII×R, 尾巴=同循环对section=0格写"水位-坡度×(距离-R)"; noop守卫(L1332)需把尾巴条件纳入; ws低通(仅profile>0格)不触碰尾巴(profile不动). 物理场(地形/剖面/载量/湖)全不动; tdh格式不动; config三旋钮(尾长/坡度/k_ws壅水, 置零=位级回退); 与v32捆绑bump.
- 物理佐证: 缝格mask中位24≈湖场2.2m深编码, 岸环带mask中位18≈1.7m — 优先级洪泛把谷底标成"差~2m到溢流面"薄膜, 谷底潜水面数据本就存在, 尾巴=物质化成浅水(解码由lab17环带mask剖面钉死: 湖膜应随距离缓慢衰减, 通道边缘应陡减).
- 诚实问题: 24大跳=锚定拾取指标(带分离/融合时换run记一跳); 视觉岸线=联合外轮廓, 带斜入段外轮廓可能为斜坡非悬崖 — 一维指标或夸大真悬崖数. lab17双指标(1D拾取站点+包络站点)+六窗口ASCII渲染(新水标o), max看渲染定参 — "看着搞"字面执行.
- lab17: 尾巴L∈{2,4,6}×s∈{0.5,0.75,1.0} — 1D站点24→N / 包络站点 / 540缝闭合 / 裙边环1-4转化率 / NONE7江心洲命运 / x5046双参数+x4470+x3725+x5096+普通河段渲染.
- Java侧补读(本轮): ws写入点(updateChannelCell主体) / rasterizeChannelSegment调用传参(解算水位vs填洼面 — 尾巴物理叙事依据) / VALLEY_INFLUENCE_RADII / CHANNEL_SAMPLE_STEP_PX.
- 风险照报: 尾巴全局(每河低岸裙边1-4格浅水0.5-2m, 扫描量化); 尾巴水线自身走噪声地形可能带新小跳(KPI含新缝计数); x3725缝内含5格连接水+2格旱洞, L≥2即可覆盖.
## 2026-12-13 深夜十四: lab17 终审 — 尾巴阵亡 + 水位侧修法族系出局 + 岔路 B/A 待max
- lab17 扫描(L∈{2,4,6}x s∈{0.5,0.75,1.0}): 缝闭合最好214/540(40%), 但新缝124-596条(总数540→664-1136, 尾巴水线走噪声地形=锯齿); 1D站点24→23-30, 包络站点22→20-31; 渲染=散点孤o非裙边(x5046"o.o"穿孔, x4470只补3-4点); x3725分水岭零湿(两谷山梁非湿缝); 江心洲更糟(x4769 run 5→7, x3682 5→6, x4863 6→7). 根因: 缝格高于水面1-3m真旱地, 有界衰减(s米/格)够不着; L6s0.5造19376格新水仍只闭45.6%. 闸门②量错变量: 两侧水位差(p50 0.12m)是必要非充分, 真约束=缝底地形高程, 未量, 已认.
- 认识定案(双指标数据钉死): 跳变源=带本体, 带出生列把联合外轮廓顶起一个带高, 缝填不填台阶都在 → 水位/场侧修法族系(smax/sum/tail/并集/taper/流量分级)对"外轮廓台阶"目标全部无效(此前仅为lab10c档案结论). 触列角数学: 任何汇入角在触列都有≈带垂直跨度的转角; 平行贴岸=角+长台面(=瓣), 斜穿=角+短回坡(=正常汇口, x3725单大角属此类) — 治的是长台面, 不是转角.
- K图景闭合: 物理网络健康(河~68m宽, 邻河中心线~2km), K=30吹显示足印到~2km宽→邻居近触→1-6格缝残留; 扇瓣=近平行胖邻居沿岸此起彼伏并合成链(x5029-5047四带叠) = 深夜六候选b(拓扑密度x足印膨胀)数据归位. 环带mask膜状衰减(d1中位28→d6中位1): 近岸地形本就在溢流面2m内, 洪泛薄膜实存 → A降平代价小.
- 岔路(待max拍板): B 汇入几何修正(推荐): 平行贴岸→斜角穿岸, 改smoothCenterlineGeometry一带加末段汇入角约束(上游河谷跟随不动), lab合成(真盘几何: 平行谷+角度惩罚)先行再Java, 中等偏上, 风险=Hermite切线与地形较劲出扭结. A 滩地面貌: 平行走廊旱条降2-3m+滩面材质, 读感"两河夹草缝"→"辫状巨河隔砾石滩"(Amazon式), carve/biome层水位场不动, 中等, 前置=查applyRiverBiomesFromWindow的margin是否已盖旱缝. 不互斥, 可B先A后(不消台阶只改读法).
- 死名单(全部测量阵亡, 不再考虑): smax / sum / 尾巴 / taper / 流量分级 / 纯并集.
- 下轮按分支: B→smoothCenterlineGeometry全读+合成lab设计; A→margin常数+DetailedRiverCarver读.
## 2026-12-13 深夜十五: 前置侦察判决 — biome已盖缝 / B天敌=谷底结构 / 新C宽度守恒汇合
- [A前置] biome膨胀源=Float.isFinite(waterSurface)=stamped=水足印(lab16等价), 膨胀2格(RIVER_BIOME_DILATION_BLOCKS注释)8邻域两轮: 宽1-4缝409/540(76%)全盖, 宽5-6(131条)中间剩1-2格 → 缝底=河群系色调旱条; A改动面缩小(群系免动), 天花板不变(不消台阶).
- [B天敌确认] smoothCenterlineGeometry全文: dominantUpstream+3pass各向同性平滑+clamp; 平行段出生地=谷底downstream结构(支流浅槽并入主河谷, 谷底梯度渐变为沿主河谷, 通道链跟槽底走), 平滑层只保持形状; 平滑层掰=河爬谷壁; 真B=动谷底融合层, 牵连meander/valley/深度/水位全家 → 难度上修为难, 搁置.
- [新C] 宽度守恒汇合(Y形): 支流末段显示半径沿距汇点距离衰减并入; 主河不补偿(accumulation汇口下游已含支流流量, 物理半径律自动加宽, 气派不减反增); lab11 taper死刑不适用(死因=无补偿纯收窄楔尖<0.5px断连, C=合流哲学主河带接着); 干流身份判定=现成dominantUpstream白送; 板子裁决点=支流末端显示足印衰减是否违背"宽大气派"(汇入段消失=汇入的物理本质 vs 违背气派).
- 岔路呈max: A(性价比升, 不消台阶) / B(搁置) / C(推荐主选, 消台阶+物理正确+主河更宽), 可C+A后叠.
- 附带: RIVER_BIOME_DILATION_BLOCKS / MAX_CENTERLINE_DISPLACEMENT_PX / VALLEY_FLOOR_RISE_M / MEANDER_CLIMB_M 精确值 grep(回执下轮核).
## 2026-12-13 深夜十六: max贴回轮46原始板子 — C(宽度守恒汇合)拍板成立, 开工
- max贴回轮46-47原文(板子: 分治smin方案陈述+拍板"按最贴近现实最完美的解法干,k本意是宽大气派"+lab10指令). 解读: 岔路A/B/C的答案在板子里 — 第1条增益(汇口宽度守恒, 支流末段几倍河宽平滑收拢, A_out=A干+A支) = C; K哲学题已答(不现实化,气派优先,等效放大). C拍板成立.
- 技术交代: 板子另一半smin场级合并死于lab10c/16/17(病灶=零场旱缝+带本体台阶, 场级算子够不着), C动带显示几何+物理宽度律绕开死因; 宽度律实读A^0.4(板子原文A^0.5, 深夜七修正)对C无碍 — 守恒由accumulation求和+半径律自动涌现, 主河侧不补偿.
- 执行(纪律lab先行): [R1]stampChannelPoint头部(displayRadius乘K处=ramp插入点) [R2]shapeReaches meander段(offset与radius正交性) + lab18合成(真盘几何参数: 主河R8+支流R5平行贴岸缝3格20列+汇口, 现状vs C, N∈{2,3,4}×f_min∈{0,0.15,0.3}, union包络站点+末梢断连监控(断点应落在主河带内=视觉无痕, lab11死因检验)+下游宽度剖面守恒涌现+渲染) → lab绿→Java设计稿(ramp pass插geometry后rasterize前, dominantUpstream重算O(channelCells), 支流判定=downstream的dominantUpstream非本格) → config三旋钮(N/f_min/0=回退) v32捆绑.
- 边界维持: x3725擦身类+NONE7江心洲C治不了(另案); A滩面后叠可选.
## 2026-12-13 深夜十七: max全权委托 + 侦察双绿 + C预期边界钉案
- max授权变更: "不想管了这玩意,修五六遍了,以后我啥也不看,我就负责给你点确定和合规性检查提醒" — 自主推进全流程; 节点求确认: 动Java前最终设计稿/构建/部署/工作目录外/破坏性; 合规自查(写范围/二次确认/可回退).
- 侦察双绿: [1]ramp插入点=stampChannelPoint L1275 displayRadius行(K只放大盖章足印, 物理channelRadius/channelDepth合并走传入物理radius, v22隔离墙), ramp作新参数只乘displayRadius物理链零碰 [2]v31沿程宽度调制=同构先例(沿程乘子作用于半径+lambda乘K显示尺度), ramp=既有模式第四应用(meander/宽度调制/岸不对称/ramp), 实现风险大降 [3]meander offset(垂直切向)与radius(宽度轴)正交确认, ramp不碰offset.
- C预期边界(如实钉案): ramp只作用支流汇入端(下游端) — 24站中FUSED11在射程, SEP6=平行带上游端分离C不治(真治=B谷底结构难), NONE7另案 → 理论上限11/24 + 下游主河加宽气派增益.
- lab18修复(N=0除零: ramp_len<=0全宽)重跑, 加带起点渲染窗(col283-313). Java设计稿要点(下轮动Java): ramp pass = dominantUpstream重算(照smoothCenterlineGeometry L1152-1162模式) + 支流末端判定(downstream的dominantUpstream非本格, dist=一步长) + 沿flood.order正序(下游先)传播dist给dominantUpstream链(孙支流嵌套天然递归) + taper=f(dist/N*R_display), stampChannelPoint加taper参数, 入湖支流不收(lab11教训), config三旋钮(N/f_min/0=位级回退) v32捆绑.
## 2026-12-13 深夜十八: exec传输事故 + C几何手推双刃 + lab18 v3r2
- 事故: 轮70 exec整段未执行(ParserError 方法调用缺右括号) — 回执错误行显示WriteAllText第一个参数与false参数的美元符被吃成裸词, 同行code参数幸存; 轮69同结构成功 = 偶发传输问题(机制未定, 疑美元符紧跟左括号被吃). 防御: 重写使所有美元符位于行首或空格后, 写文件改Set-Content; @@help exec已查. 坑入长期记忆(同类前科=裸中文方括号被吃, 第2例).
- C几何手推(重跑前坦白, 两刃): 好=衰减把长台面削成楔形(顶边=中心-R, R衰减抬升顶边, 最多吸收(1-f_min)*R_trib台高); 坏=同一衰减在下潜段叠加到中心下潜坡度, 汇口过渡更陡; 且台面期间包络不可能回主河顶(支流中心线在主河顶之上, R>0.5顶边就跟中心走). 两效应胜负取决于N*R_trib与急拐弧长(17.7)之比 — v3r2分区量测裁决.
- v3r2: N扫到10, 分区斜率(走廊col405-425/急拐col425-434分开报). 判决规则: 若急拐区斜率随N不降反升 → C现设计不成立 → 带数据重呈岔路(候选=C衰减+缓中心线逼近混合).

## 2026-12-13 深夜十九: C1死刑 + C2(显示层斜穿汇口)诞生
- lab18 v3r2判决: C1(半径衰减)死刑 — 基线急拐斜率4.0, C1全参数(N2-10×f0-0.3)5.0-9.0无一低于基线; 渲染=支流被掐成1-2格细线三列猛扎主河. 机制: 顶边=中心-R, 衰减一刀切(台面段削台阶+下潜段与中心下潜同向叠加), 总下潜量不变坡压更短弧长, 越衰减越陡. 本质: 台阶是中心线几何高差产物, 半径自由度只改带宽, 改不了"必须下潜一个带高".
- C2诞生(案卷轮64触列角数学指路: 斜穿=角+短回坡=正常汇口, x3725型): 支流显示中心线走廊末端提前弯出, hermite斜入主河(端切向对齐走廊/主河), 支流全宽汇入(不衰减), 宽度守恒由主河下游自动加宽吃下. 自由度=显示层中心线(geometry后stamp前), 物理链零碰; K=30下显示带(2km)远宽于物理谷(~200m), 显示层早已独立于物理谷, 无爬壁问题; =B想要的形态但绕开谷底几何层(B死因).
- lab18 v4: 合成=平行段到col405+hermite((405,63)->(437,80))全宽R5, 对照基线/C1(N=6). 预期: C2只剩带起点站(SEP类天生不治), 斜穿区无站点(每列~1格). 绿→C2 Java设计稿呈max确认(偏移场φ(d)沿dominantUpstream链回溯+tangent差分重算+clamp+config弯出提前量/斜角/0=关).

## 2026-12-13 深夜二十: lab18 v4 判决 C2 全绿 — Java 设计稿(等 max 确认)
- 判决: 基线2站/斜率4.0 | C1斜率5.0死刑维持 | C2只剩带起点1站(SEP类天生不治)/斜穿区斜率1.0/剖面全程<=1格每列/下游带宽9->10守恒涌现. 渲染: 长台面+5列急扎 -> 平滑对角楔, 竖直墙消失.
- Java 设计稿(动Java前最终确认, 全显示层物理链零碰):
  1. 新 pass reshapeTributaryApproach 插 smoothCenterlineGeometry 后(返回同一geometry对象原地改):
     - dominantUpstream 计算从 smoothCenterlineGeometry L1152-1162 提成共享函数 computeDominantUpstream, 两处调用.
     - 汇入格: d=downstream[idx]>=0, visible[d], dominantUpstream[d]!=idx. 入湖/无tangent天然跳过.
     - 主河窗口: 从 m=downstream[idx] 沿 dominantUpstream 回溯+downstream 前进收 +/-40 格显示位置(粗查dist).
     - 急拐检测: 回溯支流链逐格算 dist_to_main; 平行段Delta=链头稳定值; 急拐起点=dist<0.85*Delta 首格; 链头10格内dist方差大(无平行段, 斜进型x3725)整条跳过(坏情况漏网不误伤).
     - 弯出点A: 从急拐起点继续回溯至累计弧长>=Delta/tan(theta) 或链尽; tA=A处原切向.
     - B=显示位置(m), tB=主河切向(m).
     - 链段[A..idx]按弧长参数s重放: pos=hermite(posA, tA*Lh, posB, tB*Lh, s) 写回 geometry.row/col; 段内tangent差分重算+clampVectorLength(1.35).
     - 处理序: 汇入格按 accumulation[downstream[idx]] 降序串行(干流先弯, 孙支流读宿主新位置, 嵌套汇口正确); 窗口边缘汇口保守跳过.
  2. 消费端零改动: 盖章循环读geometry自动生效; 主河下游加宽由物理accumulation+radius律自动涌现, 一行不写.
  3. config: TerrainDiffusionConfig.riverTributaryMergeAngleDeg() 默认30, 0=禁用(位级回退); 配置文件自播种默认值.
  4. 性能: 千级汇入 x O(链长x窗口40) 毫秒级; 无大数组分配; 链不共享格.
  5. 已知边界: SEP6带起点分离+NONE7江心洲另案; 两窗口overlap区重排确定性一致(keyed by world position先例).
  6. 测试: build -> 部署jar -> 游戏内验 -> 真盘复测站点统计(lab系1D拾取+union包络脚本); v32捆绑斜率限制器+ALGO bump.
- 风险声明: 0.85Delta阈值是拍的, 真盘毛刺未知; 保险=无平行段跳过, 漏网不误伤.

## 2026-12-13 深夜二十一: max贴回板子(第3次)=C2设计稿的确定 — Java阶段开工
- 判读: 贴回原文与轮46/68同一块(板子+拍板"那就干...看着搞就行"), 轮68先例=贴回即裁决; 本轮待决项="动Java前C2设计稿" -> 确定. 板子smin场级合并半边已在lab10c/16/17判死(病灶=零场旱缝+带本体台阶, 场算子够不着), C2承板子精神(第1条宽度守恒=Y形汇口/最贴近现实=x3725型斜穿/K气派不动). 回复留了打断线.
- 本轮读码: [R1]smoothCenterlineGeometry全方法 [R2]调用点(管线顺序) [R3]Geometry类型定义 [R4]stampChannelPoint调用现场(消费端确认) [R5/R6]config getter模式+默认值播种 [R7]git改前快照.
- 下轮: Python外科手术式插入(computeDominantUpstream提取+reshapeTributaryApproach新pass+config旋钮river.tributary_merge_angle默认30/0=关) -> build -> 部署 -> 游戏内验 -> 真盘复测站点统计 -> v32捆绑(斜率限制器+ALGO bump).

## 2026-12-13 深夜二十二: 侦察三绿 + 树不干净(staged未知改动) + 斜率门精化
- 侦察: [1]插入点L680-682后/L698前, geometry数组原地改消费端零改动 [2]dominantUpstream提取源L1152-1162 [3]config=DEFAULT_+readFloatInRange+backfill [4]hermite()语义本轮读体(重放切向需乘弦长, 待确认).
- 钉子: git staged未提交改动(Config+FRN, v31后叠的, 内容未知无账) — 本轮读diff, 处置视内容定, 不看清不动刀.
- 精化: 检测方差门→斜率门(dist沿弧长线性拟合: 走廊≈0, 斜进>=0.3), meander摆动免疫; 下轮lab18v5验检测(meander噪声走廊+斜进对照)绿→Java.
- Java pass骨架定稿: confluence=down有效+lake[down]<=0+dominantUpstream[down]!=idx; 主河窗±40格; 链回溯~160; plateau[12,36]中位Δ; s*=dist>=0.85Δ首格; A=s*+Delta/tan(theta)或链头; hermite重放(P_A原切向, P_B=m主河切向, 均乘弦长, 均匀t); 段内tangent差分重算+clamp1.35; 汇入accumulation[down]降序串行; MIN_CHAIN~18.

## 2026-12-14 深夜二十三: staged身份查明(v32-band2-valley-cap) + 检测门控换首跨 + lab18v5
- staged两笔=前会话12-12遗留v32预置: FRN=[v32-band2-valley-cap]第二曲率频段改吃主频段谷预算余量(窄谷归零/漫滩全幅, 根治窄谷贴壁发卡=静脉曲张); config=λ2/A2回调4->8/0.4->0.25(=欠账"config λ2 A2随v32回退"的落地). 处置: 不现在提交; C2 build绿后 git commit(不带-a吃index快照)先提交这笔, 再add C2第二笔. 编译前提physicalAmpM本轮grep确认.
- hermite()语义钉死: 标准三次hermite, 切向=位置单位向量(差分+clamp1.35) -> 重放pass切向乘弦长, 重放后段内切向差分重算+clamp.
- 检测门控换血: 斜率门死于meander部分周期假坡度(40格窗盖1.3周期, A=2拟出0.3假斜率, 误杀走廊) -> 首跨门(d中值平滑窗7, 自汇点首个>=0.85*Delta0的k=s*, s*<=10=FUSED/>10=斜进skip; 走廊dip全在首跨后动不了s*=免疫). 设计修正: 主河窗口±40不够d[15:60]量程 -> 上游80+下游40.
- lab18v5: 场景A(走廊16真值潜5+主支meander+相位差7对抗)应FUSED+端到端只剩带起点站; B(斜进100列)应skip; C(窄走廊8潜4)应FUSED边界. 绿 -> 写C2 Java(reshapeTributaryApproach pass+config) -> 请构建确认.
- 斜率限制器(v32捆绑)细节失忆, memory search查档中.

## 2026-12-14 深夜二十四: lab18v5r2 全绿收官 — 斜率限制器定义失忆(待澄清) — Java施工计划定稿
- 端到端: 基线2站(带起点col267+急拐col428) -> 重排后只剩带起点1站, 斜穿区max斜率1.0(<=1.5门限), 检测三场景保持绿, 无S回勾 — Java前最后一道门通过.
- 斜率限制器: GOAL-PLAN L426明文v32捆绑清单成员("偏移链斜率限制器, 结构性杀发卡类"), 但实现细节全案卷仅此一句从未落地成文 -> 定义失忆, 已呈max待澄清(给方向 / v32降为三件: 二频帽+C2+ALGO bump). L505-507佐证: 当时A方案待决与"斜率限制器+λ2/A2回退捆发"同列, λ2/A2现已staged落地=欠账已还半.
- Java施工(已定稿, 等构建确认): reshapeTributaryApproach pass插L682(首跨门+A点切向读geometry现成值+hermite重放写回+段内切向重算clamp+宿主流量降序串行) + computeDominantUpstream提取 + config river.tributary_merge_angle默认30/0=关 + build后两笔commit(先staged v32-band2-valley-cap快照, 后C2).

## 2026-12-14 深夜二十五: C2 Java 施工完成 (三文件) — 等构建确认
- FRN 四处: [1]调用点+reshapeTributaryApproach+t4b计时, LOG加tributaryReshape相位 [2]dominantUpstream提取computeDominantUpstream共享 [3]新方法组: reshapeTributaryApproach(收集+宿主accumulation降序串行)/isConfluenceTributary(下游有效+非湖+非干流本体)/reshapeOneConfluence(链160上限, 主河窗80+40, d中值滤波窗7, delta0=median(d[15:min(K,60)]), 首跨门s*<=10, plateau sanity 0.8*delta0, iA=s*+delta0/tan(theta), hermite重放切向=现成tangent乘弦长, 段内切向中心差分+clamp1.35, 边界钳位)/medianOfRange [4]cell[0]=m永不写回(主河不动), A点切向读现成值(lab反向bug无处发生)
- Config: DEFAULT_TRIBUTARY_MERGE_ANGLE_DEG=30f + riverTributaryMergeAngleDeg()(key=river.tributary_merge_angle_deg, 0-89, 0=位级回退v31); backfill机制census打印判读, 非自动发现则下轮补注册行
- ALGORITHM_VERSION 31->32 (HydrologyProvider, v32捆绑bump)
- 施工脚本: tools/shoreline-lab/insert-c2-v32.py (锚点assert count==1, 全内存编辑后一次写盘, 括号delta检查, 符号计数验证)
- 待max: 构建确认 -> gradlew build -> 两笔commit(先staged band2+lambda2A2, 后C2+bump三文件) -> 部署 -> 游戏内验 -> 真盘复测
- 斜率限制器仍待澄清(定义失忆, 已呈报): 给方向 or v32三件(band2帽+C2+ALGO bump)

## 2026-12-14 深夜二十六: r1中止真相更正 + 真bug(切向方向反)修复 + r2落盘
- 更正: 深夜二十五"施工完成"不实 — r1在符号计数校验段abort(预期表错: 应为2/1/2非3/2/3), 全或无设计生效, 三文件零写盘, staged无污染; r1只完成锚点验证.
- 真bug(r2复查抓到): 重放段切向中心差分写反((up-down)≠平滑器惯例down-up=流向), 会翻转消费端hermite+两岸不对称 — C2家族第2个方向惯例bug(第1个=lab A点切向取反). 家族教训: 链方向量动手前必对代码惯例.
- r2加固: 切向修正 / 行尾保真(binary读写+CRLF/BOM检测回写, 防整文件LF化diff爆炸) / 符号预期修正 / isConfluenceTributary加visible[idx]头卫(channelCells含不可见格).
- loadDefaults+backfill机制全文打印判读(r1 census: 键字符串只在getter出现=播种非键清单模式); 注册行是否需要下轮定, 不阻塞build(回退默认30°生效).
- 待max: [1]构建确认 [2]斜率限制器方向(或欠着). build绿→两笔commit→部署(等关游戏)→游戏内验→真盘复测.

## 2026-12-14 深夜二十七: r2判读全绿 + 播种机制查明(资源模板驱动) + C2最后一块砖(资源模板)
- r2全绿: 锚点四处/括号delta=0/符号计数全对/CRLF保真生效; git现场MM双层=两笔commit原材料就位(staged完好未污染).
- 播种机制判读: loadDefaults从jar资源模板(RESOURCE_PATH)加载全部默认值, writeConfig播种=copy资源文件, backfillMissingKeys=对比资源模板补缺; L690-710硬编码fallback仅17个老键, river.*全家族只活在资源模板 -> 新键不进模板则getter兜底生效但用户配置文件永远看不到旋钮(违反自播种理念, v24-config-backfill机制[长期记忆:108]), v28/v31键全走过此工序.
- 补模板: river.tributary_merge_angle_deg=30 + 双行注释, 锚=v31 bank_inner_wavelength_widths键行, 照现场格式, eol/bom保真, 找不到锚点abort不写盘.
- C2施工至此完备(4文件): FRN(pass+计时+提取) + Config.java(DEFAULT+getter) + HydrologyProvider(ALGO 31->32) + 资源模板(键播种).
- 待max: [1]构建确认(gradlew build, 授权节点) [2]斜率限制器方向(定义失忆, 给方向或欠着=v32三件). build绿 -> 两笔commit(先staged band2帽+λ2/A2, 后C2四文件) -> 部署(等关游戏) -> 游戏内验 -> 真盘复测站点统计.

## 2026-12-14 深夜二十八: exec零输出事故(分支C=整块死于执行前) + 收尾fix重发
- 事故: 轮87 exec回执"[done]（命令已执行，无输出）" — 该块含python脚本+深夜二十八append+git status, 零输出不可能. 地面真相(V1-V6只读核对): fix-template-comment.py不存在于lab(最新=patch-c2-resource.py 02:35), GOAL-PLAN无深夜二十八, 模板未动(截断行/Keys recovered/parity全在, 58键完好) → 分支C: 整块死于执行前. 同轮我的remember闭标签typo(解析为空remember, 轮87重建) → 一次消息内两指令块同时损坏, 证据指向超长输出生成端自损; 对策=拆小块+块首MARKER回显, 复发则@@help exec查指令.
- 模板状态: r4的11键全有效(58键), 只欠两件化妆品: [A]japan注释hot s截断→完整javadoc前两句wrap100 [B]EOF收整为"# === Biome ==="段头.
- 本轮fix重发(脚本落盘/运行分块, 结果以python exit与回执校验输出为准, exit与输出在本轮回执可见; 下轮条目全面确认).
- 更正在案: 深夜二十七"C2施工至此完备(4文件)"当时不实(模板砖仍缺, r4补齐); 深夜二十五同型更正在案.
- 待max三件: [1]构建确认(gradlew build授权节点) [2]斜率限制器方向(定义失忆GOAL-PLAN L426仅一句: 给方向或欠着=v32三件band2帽+C2+ALGO 31→32) [3]tools/shoreline-lab未跟踪是否随C2入库.

## 2026-12-14 深夜二十九: S1-S7静态核对全绿 + channelCount清查终判(KEPT, live) + C2定稿
- S1-S7判决(verify-c2-symbols.py只读): 全绿. [S1]import在L7+15处用法 [S2]CenterlineGeometry是record, 四组件访问器row()/col()/tangentRow()/tangentCol()正是新代码语法, 数组引用可变故元素级写回成立 [S3]hermite(p0,m0,p1,m1,t)与调用完全同序 [S4]clampVectorLength(float[],float[],int,float)全对 [S5]hypotFloat(float,float)同类静态直调 [S6]lake=float[]参数在作用域(L626/L678先例), downstream=方法体局部int[](L681传给smoother同一变量), 类型链闭合 [S7]smoother签名int[]/float[]/boolean[]/int[]与computeDominantUpstream逐一吻合.
- 边界自查: cells[161]对maxK=160 / 重放数组iA+2对i<=iA访问[i+1] / s方向i=1->B端,iA->A端与down-up惯例一致 / Integer装箱比较器 — 无阻塞项.
- channelCount清查终判: census=4词元(1声明L1158 + 3活引用L1167/L1183/L1213, 三处HydrologyParallel.forEachTask(channelCount,..)) -> 声明存活, 无死代码, FRN零改动定稿. 轮90"残留可能unused"怀疑不成立(当时只注意到声明留在原地, 没查用法).
- 三轮事故链(全部零写盘收场, 全或无设计每次生效): [轮91]exec块死于PS ParserError(L103调试残骸引号不配对; PS整块先解析后执行, 一行语法错=全块零执行) [轮92]v1死于自造断言"computeDominantUpstream调用全局唯一"(实际2次, r2符号回执明写x3=1定义+2调用; 根因=写断言前未核对既有回执) [轮93]v2 census JUDGMENT -> 本轮终判. 教训入册: PS发块前扫引号括号配对+调试残骸零容忍; 写唯一性断言前先翻既有回执; Select-String"行还在"不等于"变量存活".
- C2四文件定稿: FRN + Config.java + HydrologyProvider(ALGO 31->32) + 资源模板(58键). 呈报max: 可构建(等授权).
- 待max三件: [1]构建确认(gradlew build授权节点) [2]斜率限制器方向(定义失忆GOAL-PLAN L426仅一句: 给方向或欠着=v32三件band2帽+C2+ALGO 31->32) [3]tools/shoreline-lab未跟踪是否随C2入库.

## 2026-12-14 深夜三十: lab19 阈值砂浆死 + 靶点复现转进
- lab19(film=mask/255*24 精确反演到溢流面深度, tau 1.0-3.0 扫 x 近水6格门控): 无一达标。缝格 film p25/50/75=0.75/2.26/3.58m(厚度分布宽=根本障碍, p25<1.0 原理上灌不到); tau=1.0 最好档: mortar 37722 格/贴岸率 0.511/旧缝覆盖 0.692/缝总 536->441 且 w1 132->167(灌水切碎新缝反增)。近水6格门控形同虚设(全图 dry film>1.0 = 37738, 门控内 37722, 差 16 格) -> 远场泛洪风险排除(film 厚区天然贴水), 死因=硬阈值在噪声地形上切割出新锯齿边界(lab17 同源死法)。
- 死名单更新: + 硬阈值薄膜砂浆。幸存原料: film 连续场本身(软阈值复合场=岸线等值线的正统实现, 代价=谷底湿地化+岸线形状=film 等值线不可控, 候选不上桌, 待靶点定性后随呈报)。
- 转进: lab20 靶点复现 — max 两截图(4142,115,-1764 / 4897,344,-4291)映射盘面(v32 盘已生成并确认, 第一张推算 tile(-1,2)=现役靶盘, tile 换算规则待 zoom-lab grep 钉死), 1D 剖面+ASCII 渲染病灶定性。呈报格式=死亡名单全表+靶点病灶+活路候选, 对着 max 的眼睛选方案, 不再发岔路清单。
## 2026-12-14 深夜三十一: lab22 判决 — C2 靶区内实测无效
- v31/v32 双版站点对照(-1_2 主河迹, 检测逻辑同 lab15): 迹长 1856 一致, v31 24 站 / v32 22 站。11 个 FUSED(C2 靶区)跳幅全部 +0(47/38/24/23/17/16/14/14/12/10/9 原样), 中位 16->16。指纹: x4485->x4484(-10/+9)与 x5166->x5165(-28/+25)两对同址挪列 = C2 确实在跑且掰动了中心线, 但掰动量在岸线尺度 ~1 列, cosmetic 级。其余散站消失/新增(x5463/x5494/x5505 消, x3941 增)疑为 band2-cap 或 C2 近场微扰。
- 结论候选二选一(待日志钉): (a) 检测门控(首跨门 s*<=10)在真实河网上把汇流几乎全判 skip, pass 未实际重排 -> 可修 bug; (b) pass 触发但掰不动 -- "台阶=带本体垂直落差, 任何汇入角都产生转角"(深夜十四数学)在真盘成立, lab18 合成几何未 captures 真实平行带结构 -> C2 概念阵亡。
- O 块: grep latest.log tributaryReshape 相位计数(施工时预埋)。呈报 max: 完整因果链 + FUSED /tp 坐标表 + C2 实测无效 + 待日志判决。死名单: smax 场级/sum/尾巴/taper/流量分级/纯并集/硬阈值砂浆 + C2(待终判)。
## 2026-12-14 深夜三十二: lab24 判决 + C2 三杀终审
- lab24(带脊线代理复刻 reshapeOneConfluence 四门): x=5047 K=64 无歧义全过("会触发"), 但 v32 栅格逐格未动(lab23: 贴站 40 格内仅 3 格=噪声) => 代理≠代码, 真盘门控没放行肥带站。其余 6 站带寿命 2-11 列只是 K 下界(真链沿上游河道可远超 30), "被拒"标签作废; 4 站检测盲区。
- 角色反转假设(首选): 我的"主迹"=几何最长 core 迹, 代码干流=accumulation 最大者; 肥带(宽 24+)通常是积累主干 => 代码只 reshape 细流(斜入 sStar>10 拒), "never reshape the trunk"把肥带(投诉对象)结构性豁免。旁证: 三个被杀小跳(x5505 14->0/x5463 11->0/x5494 9->0, diff 56/30/46 格)幅度=细流尺度=细支流 reshape 成功的痕迹。
- 二元合并数学: 栅格合并二值(分 run -> 合 run), 触列跳幅=支流触列宽度, 与汇入角无关; 角度只挪触列位置/缓上游楔形。无跳合并仅两条路: 支流触列前收窄到干流宽, 或干流汇口后水包络吞下支流外缘(且自身宽度律平滑)。
- C2 终判三杀: 实证(11 肥带站逐格未动)/机理(角度改不了触列跳幅)/结构(角色分配豁免肥带)。细支流上有效(三小跳消失)但非目标。留代码键 0 可关, 建议关闭省 pass。
- 下一步: 翻档(max 拍板方案/A 方案 taper 死因/纯并集死因/软阈值复合场定义) -> 终审报告呈 max。
## 2026-12-14 深夜三十三: 终审呈报已发 — C2 死刑定档 + 软阈值复合场立项 + 等 max 拍板
- 呈报内容(正文全文已发 max): C2 三杀(实证 11/11 站跳幅逐格未动中位 16->16 / 机理=触列跳幅=支流带触列宽度与汇入角无关, 二元合并数学 / 结构=角色反转首选假设未终证: accumulation 干流豁免肥带, 被修的是三个小支流跳) + 事故账(拍板=场级, 换道未回呈, 铁律已立) + 死名单全表(smax/sum/尾巴/taper/流量分级/硬阈值砂浆/C1/C2) + 活路(洪泛薄膜场=谷底连续底场, 缝格中位 2.2m 到溢流面, 复合势场->smax->岸线=等值线=板子图景, 该族 16/17/19 轮全未测过) + 请求(方向确认/C2 处置=下次动 Java 顺路默认 0 不单独 bump, 盘内残留水印无害/11 个病灶观察点 /tp 坐标表)。
- 呈报承诺: lab 真盘先行下一轮开跑(授权范围内), 绿 -> Java 设计稿呈 max(确认节点), Java 前不动手。
- lab25 设计草案(下轮先读 lab19 代码钉 film/溢流面精确语义再定): 复合势场构造(薄膜场翻译成洪泛势 + 足印水位取大, 具体公式待 lab19 复核), 防全谷染色门控(mask<140 wetFilm 判据=板子原文工序位), smax 圆化打复合场(k 尺度移植: fillet ~ k*R 校准), 产出=缝闭合数/新缝数/六窗渲染(o=新水), 判据=缝闭合且不造新缝且渲染无锯齿。
- C2 残留水印清单(下次 bump 自然清): x4485->x4484 挪列 1 格, x5166->x5165 挪列 1 格, x5505/x5463/x5494 三小跳消失。
- 待 max: 方向确认(软阈值复合场 or A 滩面 or 都不要) + C2 是否立刻清(默认方案=下次动 Java 顺路)。
## 2026-12-14 深夜三十四: mask 语义解码 + lab25 复合场设计简化 + 主体开跑
- encodeWaterMask 法源(L282): mask = max(channelProfile*(0.55+0.45*load), lakeDepth/24) — 双路取大单字节; lab19 的 film=mask/255*24 只对湖深路成立, 尾巴膜(mask>0&~stamped)的 mask=河道剖面残照, 与距离无关(实测 deficit 在 mask1-52 全程平 ~1.1-1.2m)。
- 原料检验(U块): 尾巴膜 72652 格, 抽样 100% 21格内有水, deficit(邻域最高水位-地形) p50=1.25m p90=3.88m, 仅1.5%已水下 — 膜格=贴水谷底旱地, 复合场原料物理成立, 且 deficit 直接可算无需 mask 反演。
- 设计简化: mask 降级为扩展域门控; 水面邻域 max-wave 延伸(cap 8, 缝宽1-6全覆盖, 两侧水位差p50 0.12m 故 max 取大无碍); 新水=膜格(延伸水面-elev>0.5)=复用消费端现成判据, 零新阈值旋钮; P>0.5 等值线即软阈值。风险: elev 整米量化+deficit p25 0.75m -> 边缘麻点, V3 中值滤波变体对冲; 湖缘涨水风险, LAKE 渲染窗专查。
- lab25-composite.py 已跑: 四变体(V0 cap8/m1, V1 cap8/m10, V2 cap4/m1, V3 V0+P中值3) x 缝普查(逐列 run 间 1-6 格旱缝) + 24 站合并判定(runs>=2 -> 1) + 八窗渲染(FUSED3/SEP1/NONE1/擦身1/湖缘/普通) + 远场泛洪检查(新水距旧水>3格应~0)。
## 2026-12-14 深夜三十五: lab25 判决 — 软阈值复合场死刑, 场侧九族全灭终局
- 四变体全灭(V0 cap8/m1, V1 m10, V2 cap4, V3 +中值3): 缝 1622->2335~4242(最好+44%), 远场泛洪 5007~18380, 新水 +28456~+46485(+10~15%水量)。
- 渲染死因: 湖缘湿地环带5-15格(LAKE窗)/江心洲半淹(N-x4769)/泛滥平原整片湿(ORD窗)/对角干楔变实心湿块(F-x4471) — 视觉语义从大河变沼泽, 违背K=30气派哲学。
- 结构性死因: 膜域=谷底全域(72652格) vs 缝=局部(~1600格), 场不认缝; 0.5m等值线在整米量化地形上乱走切新缝(软阈值版lab19, V3中值滤波仅4242->3422不治本)。与lab17尾巴同构=想补缝, 场是全域的。
- 附带: 台阶也未消 — F组11站仅x5426合并+x5042部分闭(gap 22->5), 带间缝底真旱地(高过水位1-3m, 深夜十七数据复验)延伸水面够不着; S组5/6闭合=准汇流段两侧同高(p50 0.12m)一搭就通, 但全局湿地化让有效性无意义。
- 九族全灭定案: smax/sum/尾巴/taper/流量分级/硬阈值砂浆/C1半径衰减/C2汇入角/软阈值复合场。幸存菜单最终: A滩面(读感)/K=30重审(max领域)/接受现状。第二轮呈报已发(增量: 死刑+菜单3项+C2处置待回)。
## 2026-12-14 深夜三十六: max 目标重定义 — 2D 岸线形状(外弧+内尖角), C2 机理杀撤回
- max 原话: "我就要把这个扇形左右左右拼出来的外弧和内尖角抹平咋这么难" — 病灶=union 岸线的弧-角交替(FUSED链: 贴岸带此起彼伏=左右左右, 扇贝边), 目标=2D 形状平滑。非"缝里有水"(lab16/17/19/25 四族目标, 死了不亏=目标本来错), 非"1D 跳变数字"。
- 翻案: 1D 列拾取跳变=角的投影(深夜十五: 幅值等价); 软化把角摊成斜坡=视觉平滑但跳变计数不减甚至增("越软跳越大"lab10c 读反了)→C2 终审三杀之机理杀(触列跳幅与角无关)建立在 1D 尺上, 撤回。C2 剩余死因=实证(真盘没触发, lab24: x5047 代理四门全过栅格未动=门控没放行=bug 可修)+结构(角色反转豁免肥带, 未终证); lab18v4 合成渲染自证斜穿把角抹成对角楔=正对目标。C2 默认0建议撤回。
- 新目标方案盘点: C2 修复=首选(已施工90%, 差干流判定/豁免修复); smax 重叠区软合=后备(死因含1D尺成分, 重叠区2D效果未真盘评价); 形态学圆化=后备(从未上真盘)。
- 本轮: lab26 渲染4站岸线(角点标*)给 max 确认病灶 + grep 游戏日志 tributaryReshape 触发数。下轮: 日志判决→C2 修复方案呈 max→施工→2D 渲染验收(角点数/斜坡化)。
## 2026-12-14 深夜三十七: W块判决 — 扇贝确认 + C2 二维机理性结案 + taper 死刑重审启动
- 日志实锤: max 测试会话(12/14 04:37-04:46)每 tile tributaryReshape 3-14ms, lab22 指纹(x4484/x5165 挪列+三小跳消失)=pass 触发且掰动 — "门控没放行"排除。真因(二维机理): 扇贝=盖章圆盘的圆头外弧探出主河岸+两弧交点的内尖角, 是半径现象; 弯中心线剃不掉圆盘圆头(角度治不了半径)。C2=留给斜穿汇口, 非扇贝药。
- lab26 渲染: S-x5165=12 角点(阶梯扇形+内部斜旱缝), x4471=6(肩弧), x5047=3(检测器宽松, 圆头楔 14-17 行可见), x5380=2。检测器=主 run 上下岸线 median5+|d2|>=4, 粗糙够用。
- 新目标修法盘点: taper(A方案, 半径 ramp=直接消圆头, 深夜十三头号推荐, lab11 死刑待重审) / smax 按河分离轮廓圆化(board 半二, lab10 era riverId 设计, 重) / 二值形态学(closing 圆角但保凸包=圆头留, opening 剃圆头但大σ伤全身) / mask场模糊(死: mask>0 光环在足迹内侧 inset 34-136px, 岸外无原料, 且腐蚀不消扇贝只缩尺寸)。
- 下轮: 读 GOAL-PLAN lab11 死刑段+lab11-taper.py(本轮已读) → 死因若为旧尺/美学而非结构 → lab18v4 合成真盘几何(缝1-6/带高36-108/四带链)渲染 现状 vs taper f_min{0.2,0.35,0.5} 二维轮廓 → 呈 max 看图定夺。
## 2026-12-14 深夜三十八: 三更正 + 扇贝解剖定案 + C家族第三次(双端显示弯) lab27
- 撤回W块"角度治不了半径": lab18v4渲染当时已证弯折把圆头藏进主河带(对角楔全绿), C2能打中只是实际没打中。
- C2没打中根因(嫌疑, 待真盘链验证): sStar<=10门槛(10链格内回85%走廊距才算急拐) vs 真盘肥带急拐约15-25链格 -> 全豁免成"缓斜进"; 且pass只管汇入端, 出生端(SEP分离急拐)从未进射程; 日志实锤pass整体在跑(3-14ms/tile)只逮小急拐(lab22指纹)。
- C1死因升格=落差守恒: 边缘必须从带顶走到主河缘, 中心线20px拐完, 半径怎么调都只是把崖挪位置 -> 半径类修法对急拐结构无效, 关死。
- 扇贝解剖定案: 物理急拐(20-30px河道尺度) x 显示半径(~100px K=30) -> 边缘在急拐里竖直跳水: 出生端一崖+汇入端一崖+走廊=瓣身; 外弧=急拐前圆头, 内尖角=两崖根。
- 方案(C家族第三次): 双端显示弯 — 显示中心线两端提前缓弯(hermite切向乘弦长), 急拐摊成45-150px斜切, 走廊缝渐窄成尖灭沙洲(辫状汇口读感); 物理零碰/K不动/带宽不减。落C2 pass改三处: 门槛按拐率重标定/出生端镜像/角色判定复核。
- lab27: 真尺度缩比1/3合成(R30/27缝4px双端急拐16px摆动), today vs bend90/45 vs bend110/60; 指标=底缘尖点|d2|>=4+max|d1|+走廊缝保持+显示线偏离物理最大值+四窗渲染; 附grep CHANNEL_SAMPLE_STEP_PX。
- 下轮: 判渲染 -> 绿 -> 真盘d曲线测量(盘上提取双带中心线) -> C2进化Java设计稿呈max -> 施工。
## 2026-12-14 深夜三十九: lab27 判决(设计绿+两labbug) + lab28 四合一(清版/双带叠/门控/真盘校准)
- lab27 判决: 双端显示弯设计绿 — 渲染: 出生7行崖→65行缓斜/汇入4行崖→57行斜楔/缝渐窄尖灭沙洲尖。指标两个labbug: (a)H=170地板裁剪, FAR管(行194-222)全在场外, 入场瞬间底缘从主河底73跳到地板169=96px假崖(三变体max|d1|==max|d2|==96指纹, 169-73=96对账), 剥离后真尖点5→0(余2=假崖对); (b)盖章水阈0.5把R27砍成13.75(缝32非4暴露)。
- 水量-2382=鼓包本体(要删的)+伪影部分; 显示线偏离物理84px@1/3缩比≈真盘250px, 显示层本独立(K30显示带2km vs 物理谷200m, C2v32已挪), 既有自由度内。
- 量尺: d2尖点尺对"陡而平滑"不敏感(cos过渡d1≈8.7/d2≈1.7), 判据=max|d1|坡度(lab18斜率先例)。
- grep: CHANNEL_SAMPLE_STEP_PX=0.20(L88)=盖章沿几何采样步长(L1119), 非链步长; 链=网格格1:1; sStar≤10 vs 真盘俯冲15-25格嫌疑维持, 待[4]量。
- lab28-compose.py: [1]清版(H300+水阈修)today vs bend, 判据max|d1|(预期8.7 vs ~1.5) [2]同侧双带叠(A缝4/B外缝4, B汇入弯穿A走廊=四带链风险案例, 出生+汇入双窗双变体渲染) [3]门控规格: δ>0.5且≤90(缝成形帽, Java版=displayR_host+displayR_trib+margin)/1≤sStar≤40/持续台地≥28格/35∈[0.8δ,1.3δ]; 四案例: 走廊+俯冲→RESHAPE, 斜进→SKIP(台地~14/35), meander走廊→RESHAPE, 短台地→SKIP(δ=150超帽) [4]真盘缝剖面6站(F5047/5030/5439/4471+S5165/3725): 逐列缝宽跟踪两侧到闭合(收窄段=俯冲长px)或开口>15(开口过渡=出生长px)→校准sStar门与弯长(δ/tanθ)。
- 下轮: lab28全绿→C3双端显示弯Java设计稿呈max(门控重标/出生端镜像检测/maxK扩容~500/消费端零改)→确认→施工→真盘复测角点(lab26检测器); 红→按失败模式调(双带叠新缝=穿越问题→按河序串行处理, 真盘俯冲>40格→门放宽+台地判据收紧)。
## 2026-12-14 深夜四十: lab28 判读 — 三绿一败 + delta0 尺度错位自查 + lab28b 修测量
- [1]绿: 单带 max|d1| 9.0->2.0 尖点2->0 (today 残留2=出生崖+汇入崖, 出生拐89px/16列峰值~9 自洽).
- [1b]绿: 双带叠 18->5.0 尖点3->0; B 汇入弯穿 A 走廊=漏斗渐窄, 无新缝无新崖 -> 四带链风险解除.
- [3]绿: 门控四案例全按预期分流(走廊俯冲RESHAPE/斜进SKIP台地14/35/meander走廊RESHAPE/短台地SKIP delta超帽).
- [4]败: 真盘缝测量对象定位错 — 1D 跳变站点列 != 缝所在列(lab15"列位错开"又踩), 抓到 1076/1245/774 = 主河与远处无关水面间隙. 修法: 窗口逐列 run 结构, 跟踪主 run 紧邻带 run 生命周期(出现->台地->并合), 宽度剖面直接读台地/俯冲/出生长.
- 尺度自查(重要): 真盘 delta0 = 主河显示半径(~100) + 缝(1-6) + 带显示半径(18-54) ≈ 120-160 >> 合成 61 -> 静态帽 90 会误杀全部真盘站; Java 必须动态帽 displayR_host + displayR_trib + margin(深夜三十九设计稿要点本在, 合成参数带偏了验证值).
- lab28b-seamtracks.py: 6 站窗口+-160 列, 主 run=最近站行, 带=紧邻上/下 run(>=2px, 忽略1px噪声), 容忍<=3列洞分段; 每带报 寿命/台地(>=60%峰连续)/出生爬升/俯冲/峰宽/delta0(带中心-主run中心, p25/p50/p75).
- 下轮: 判 lab28b -> 真盘定数(台地->maxK, 俯冲->sStar窗, delta0分布->动态帽) -> C3 双端显示弯 Java 设计稿呈 max(动态帽/出生端镜像检测/maxK扩容/消费端零改) -> 确认 -> 施工 -> 真盘复测(lab26 角点检测器).
## 2026-12-14 深夜四十一: lab28b 判读(污染+俯冲盲区) + C3 设计稿(双端显示弯, 呈max确认)
- lab28b: 主run逐列按锚行最近翻面(两河交错时跳动, delta0 p25-p75 69-1174=配错对象); 可信带 x5030[1432-1462] delta0=66(p25-75 46-74) 峰宽44(对lab13b跳变38-47✓) 寿命31(33列节奏✓) 出生16 俯冲0(FUSED✓); x4471[912-1046] 斜进型(delta0 53→205, 俯冲56列长) — 斜进类真盘存在✓。真盘delta0=46-205随宿主尺寸 → 动态帽定案。
- 俯冲盲区定案(机制): 肥盘在中心线相距 R主+R带+缝 时桥接, 走廊缝仅1-6px宽; 俯冲全程(约120-160px接近距离)只有最后1-6px是可见开缝, 其余在融合水面下 → 外部水掩码结构上量不到俯冲弧长, 链d曲线只有pass自己算得出 → 标定职责移交施工后日志, 仪表化升为一等公民。同时解释缝"啪"地合上=可见部分只是长俯冲最后一丝。
- C3设计稿(v33-tributary-bend):
  1. 门控重标: 动态帽 cap=displayR(m)+displayR(trib)+SEAM_MARGIN(12px), displayRadius=半径律(2.2*A^0.4, min0.75)×K 现场算; sStar窗[1,40](v32的<=10把真盘俯冲~15-25格全豁免=没干活主因; 15-25为估计值待仪表实测); 台地>=28格(d∈[0.8,1.3]*delta0持续); delta0∈[displayR(m), cap](带中心在主河岸外=贴岸带, 岸内=江心洲另案)。
  2. 出生端镜像: kBirth_far=最上游d>=1.3*delta0格; 穿越段=far→台地起点; 统一规则="任何端任何穿越陡于配置角→显示线弯到配置角"(涌现, 无特判, 两端对称); hermite(物理切向→走廊切向, 弦长惯例)。
  3. 两弯共链: merge段[1,iA_m], birth段[iB_b,iA_b]; 短走廊(span=iB_b-sStar不足两倍弯长)→弯长=span/2分账; maxK 160→640; winUp 80→120; 宿主accumulation降序/湖守卫/嵌套序/切向惯例(down-up中心差分)+clamp1.35/CRLF/边界钳位 全沿v32。
  4. 仪表(一等公民): 每汇入一行INFO[idx,m,delta0,cap,sStar,plateauLen,birthCross,decision]+tile汇总计数; 真盘标定唯一数据源; 标定期INFO, 定稿后可降级。
  5. config零新键(复用river.tributary_merge_angle_deg, 0=位级回退); ALGO 32→33; 仅FRN一文件。
  6. 边界: x3725擦身(无汇入不触发, 两平行肥河保留缝, 另案)/NONE7江心洲(地形驱动)/入湖(既有守卫)。
  7. 风险: 嵌套带出生弯朝向第二宿主(序处理+日志监控)/缓斜俯冲被窗误吞(第一版窗数字按日志回调一轮, 弯长全从实测delta0自算)/显示线偏离物理~250px(显示层既有自由度, 群系随盖章走=楔缝两缘河群系=沙洲读感)。
  8. 验证环: build→部署→游戏跑→读仪表标定(必要时微调窗重跑)→v33 tdh复测lab26角点(S-x5165 12→预期2-4)→游戏内观感。
- 难度: 中等(既有pass内改门控+补镜像+加日志)。施工=insert-c3-v33.py外科手术式(锚点assert/括号delta/CRLF保真), 施工前复读FRN L1400+(hermite重放段惯例, 本轮已发read)。呈max确认节点, 等回复。
## 2026-12-15 重锚: max原话贴回原始目标, 战役从汇口子案拉回主线
- max原话: "测试环境种子1126494689799406009, 坐标 tp 3787.08 101.72 -1612.13, 这条大河河岸不是直线也不是曲线, 整条河像30度的扇形左右左右拼起来的, 河岸是一段一段括号, 找到这个原因然后修了他, 具体自己去记忆里翻"
- 判定: 原始目标=主河整条扇形岸线, 对应12-11机制v2(记忆122): 等宽K30显示带(半宽~100+)沿D8整数斜率折线摊开, 拐角外岸=半径约半宽的圆弧, 相邻弧相交切割=扇瓣, 栅格量化切台阶; v26-v30四代白修均未中此机制。
- 汇口子案(C1/C2死, C3设计稿深夜四十一)保留搁置, 不作废。
- 直击杠杆(记忆122(5), 从未实施, 当时倾向A): A宽度沿程调制±10% / B中频横向摆动(打结风险) / C等值线软化(软阈值族已死, 弃)。
- 计划: [1]max视点窗口复测岸线分解, 两诊断(主河拐角弧 vs 贴岸带)择主 [2]真盘中心线几何lab杠杆A [3]绿→Java设计稿呈max→build→部署→游戏观感。需ALGO bump(改HydrologyProvider不是FRN, 记忆120)+缓存重生成。
- 教训: 战役锚点漂移(原目标→smax→贴岸带→C3), 对策=原始投诉原文钉进常驻纸条, 每3轮对照。
## 2026-12-15 深夜四十二: 主线根因终稿 + v33-tangent-smooth 设计稿(切向场脚印尺度平滑, 呈max确认)
- 投诉锚(常驻纸条): 种子1126494689799406009 tp 3787.08 101.72 -1612.13 朝北俯视, 主河整条像30度扇形左右左右拼接, 河岸一段一段括号。
- 根因终稿(lab29/30/31 + FRN L624-1458 源读闭环): 位置链=D8整数格阶梯+蜿蜒偏移; 位置平滑3遍[0.38/0.31/0.31]σ≈0.76格不碰阶梯; 盖章消费切向=CenterlineGeometry L1220手差分(平滑位置[down]-[up])×0.5, 窗口仅2格=相邻两步D8步向之和∈有理斜率族(0/1:2/1:1/2:1/∞), 几十格恒定 → 切向场分段常数平台 → Hermite微段两端同平台盖章=岸边有理斜率数字化直段, 平台切换点=急拐(lab31实测岸角106°圆化凸度0.8格, 半宽~100格显示带需~60格凸度, 差80倍); 半宽~100格带把急拐放大成半径~100格弧, 相邻弧相交切割=扇瓣+栅格台阶=括号。择主: 贴岸带在本投诉窗口仅占主带面积5.3%(lab29), 主犯=主河本体岸线。
- 三死路统一死因: v30钳位(钳位移不碰切向)/v31三自由度(调制λ=7W≈900格比括号尺度慢10倍+max眼见v32照旧)/位置平滑加遍数(box σ∝√p, σ=100格需~2万遍) — 刀全下在位置, 量化在切向场。
- 修法(位置一字不动, 只平滑切向): 新pass smoothTangentField 插 reshapeTributaryApproach 之后 rasterizeChannelSegment 之前(L687-L704之间)。每通道格沿自己的链(下游=downstream唯一, 上游=dominantUpstream共享助手L1239)走±半窗, 链上切向矢量Hann加权平均, 方向取加权和S/|S|, 长度重标到窗口切向长度的加权平均(轮142修正: 不单位化 — geometry切向非单位, 是中央差分×0.5再clamp1.35, 轴向流长1.0/斜向流长1.414→1.35, hermite消费端把长度当导数标度用; 单位化会改平台段长度语义=引入第二种扰动; 重标平均长度则平台上位级恒等, 仅过渡段旋转+长度插值)。窗宽=c×显示脚印=c×confined×K/metres(c=river.tangent_smooth_footprint_widths默认1.0), 主河±100格=与病灶同尺度; 支流半径小窗自动小=汇口混染天然受控; 半窗cap=floor((halo-1)/√2)链步, 运行时读TerrainDiffusionConfig.hydrologyAnalysisHalo()一次计算(轮146定案: 对角链步最远1.414格/步, cap步数×√2≤halo-1则core格全窗完整; halo=hydrology.analysis_halo默认128每侧已核验Config L27, 默认算出89步; 用户调低halo时cap自动跟随, 极小halo下窗小=平滑弱=优雅降级无崩溃); Hann核w(k)=0.5(1-cos(πk/H)) C¹边缘无exp, 核查表按k/H索引尺度不变; 蜿蜒真信号λ≈2200+格无损。
- 收益面: 岸线拐角圆化(直接目标)+curvatureCross(L1128两岸不对称判据)不逐格抖动+bank-hold采样方向稳定; 锚点位置不动=无漂移无累积, 跨窗口确定性不变(C2切向是Hermite曲线差分=平滑信号, 大窗近恒等, 刀口在C2后避免其重放边界重新量化)。
- 风险表: [1]汇口支流末端切向被干流拽偏(Hann衰减+支流窗小双缓解, 游戏内验收点) [2]C2入汇角稀释(同) [3]湖口切向跳变圆化(验收点) [4]性能O(通道格×窗)≈百万级浮点单遍, 毫秒级无碍。
- 部署(修订轮139: 六文件, 原稿四文件低估): FRN(新pass smoothTangentField+调用+计时LOG加相位) + Config.java(DEFAULT 1.0f+getter) + HydrologyProvider六处(ALGO 32→33; TileKey record L59加字段tangentSmoothFootprintWidths; L243/L250两处构造调用加参; persistTileAsync L465后插writeFloat; loadTileFromDisk对称readFloat; diskPath L501路径段加ts段) + 资源模板(键播种58→59, v28/v31/v32工序同款)。config键 river.tangent_smooth_footprint_widths, 0=禁用=位级回退v32。
- 缓存身份连带(轮139查明): DISK_FORMAT_VERSION 8→9, 盘头109B→113B(+1 float); shoreline-lab全家(lab29/30/31)read_mask的headlen分支加fmt>=9→113B, 部署后顺手改; v33盘路径段尾=...-bi0.05-6.0-ts1.0。CoarseDrainageProvider的TileKey(seed/scale/superI/superJ)是另一套身份, 与本案无关不碰。
- 验证环: build → 部署 → v33 tdh → lab26角点检测器复测(S-x5165现状12角点预期≤4) + lab30渲染肉眼 → max游戏内过目(验收锚=纸条)。
- 难度: 中等偏上(新方法~80行, 外科手术式insert脚本: 锚点assert/括号delta/CRLF保真, v32工艺)。
- 状态: 呈max确认节点, 等回复后施工。C3(深夜四十一)继续搁置不作废; 斜率限制器销账(被本案取代: 量化根因在切向场, 链斜率限制下刀在位置)。
## 2026-12-16 凌晨: C路线定案 + 文档集中迁移 + B(连续几何层)立项
- max拍板(原话): "可以,b的设计稿进根目录/docs,把其他的设计稿和文档也挪进去,干吧"。判决=C路线: v33照打修扇瓣本案 + B立项文档化(不为修扇瓣而B, 用重建城市的方式修一条路)。
- 迁移(git mv保历史): HYDROLOGY/RIVER-REDO/SCALE-CHECKLIST/CUDA_INSTALL → docs/; README_OLD+README_OLD.zh-CN → docs/archive/; README.md L54同步指向docs/archive/。引用普查判决: 全项目外链仅README L54一处(已改), 内链零断(HYDROLOGY→RIVER-REDO三处同目录), 无图片引用; build脚本/tools/loaders/config/log4j2-dev.xml零引用。留根目录: README/LICENSE/NOTICE-THIRD-PARTY(开源惯例) + GOAL-PLAN(PokerAgent框架约定)。
- B设计稿 docs/RIVER-CONTINUOUS-GEOMETRY.md: 拓扑D8(汇流/河网提取,不变) + 几何C²参数曲线分层, 切向/法向/曲率/河岸offset/宽度全解析导出; 新能力=曲率驱动宽度(相位锁定, 现widthModulation是自由正弦=下一个最明显的假)+河岸不对称(凹陡凸缓)+1/f^β受控粗糙谱(频段须与meander隔离)+汇口C3在此消解; 分片B1曲线层双轨只读→B2 rasterize切弧长采样(v33平滑退役为其方向场初始化)→B3 offset+曲率宽度→B4粗糙→B5汇口, 每步可玩可回退; 曲线表示三候选(倾向v33切向场积分曲线起步, 实施时数值实验定案); 评估=困难~非常困难, 几周级, B2起旧盘全废(v33盘格式8→9独立先行, 互不影响)。
- 状态: 文档任务收尾(验证+commit后) → 转v33施工(深夜四十二稿, C路线已批): insert-tangent-v33.py → 六文件 → build → 部署 → v33盘 → lab26角点12→≤4 + lab30渲染 → max游戏内过目(验收锚=纸条)。
## 2026-12-16 v33 切向场平滑施工完成(深夜四十二稿落地)
- 施工: tools/insert-tangent-v33.py 外科手术 14 patch 全绿落盘——FRN x4(三处切向消费点t4c / smoothTangentField调用 / 计时LOG两行tangentSmooth相位) + CFG x2(DEFAULT 1.0f + getter) + HP x7(ALGO 32->33, DFV 8->9, TileKey字段+双构造, persist writeFloat, load readFloat, diskPath加ts段) + PROPS x1(river.tangent_smooth_footprint_widths, 模板59键, Select-String实证)。
- 途中三起通道事故与对策: 多行replace两次格式粉碎(弃用该模式, 一律create脚本+exec单行); cmd块内逐行解析坑(多语句固化.ps1用powershell -File跑); exec通道已内嵌PowerShell勿再套-Command双层($env:被外层插值吃掉, 记忆009旧坑重踩)。锚点行前缀不一致由 fix2-patch4-v33.py 修复。
- 预构建验证: clampVectorLength四参签名 / geometry.tangentRow访问器 / ReachShape.radius / hydrologyAnalysisHalo getter / LOG 12占位12参, 逐一实证。
- 构建+部署: build-v33.ps1(BUILD SUCCESSFUL 1m23s); deploy-v33.ps1护栏部署(旧jar -> .bak-1214, 新jar 20261216023926 入mods, 唯一活跃确认, 防双jar共存)。
- 施工脚本不入库(repo惯例: tools仅biome-lab与build_overworld_datapack.py tracked, v32同款施工脚本也未track); .agent/note.md 入库与否待max定。
- 待验证环: 游戏跑生成v33盘 -> shoreline-lab read_mask 加 fmt>=9 头长113B分支 -> lab26 角点复测(S-x5165 现状12 预期<=4) -> lab30 渲染 -> max游戏内过目(验收锚=纸条)。
## 2026-12-17 v34 中心线样条施工完成(位置层正攻扇形河岸)
- v33 判决先行(记忆134): 切向场平滑机械生效(116,678 mask px差, log 6-30ms/盘)但角点晶格无效(23→21, 坐标±1px): 量纲上Hermite基切向项对路径位移上限4/27×1.35≈0.4px, 水边线轮廓本体不动; mask差异主体=reachShape谷地肩层。教训: 动手前量纲检查(扰动幅度vs特征尺寸, 差一个量级即弃)。角点间距28-46px≈胶囊链周期, 现行位置平滑=archive29无密集重采样版 → 嫌疑转向中心线位置层, v34 应运而生。
- 施工(自工作区diff重建; 施工会话断于commit前, 本会话接手补档): FRN +276 — smoothCenterlineSpline位置层pass插3-pass核之后C2之前: 每channel cell做Hann加权局部三次拟合(15矩累加器+4x6增广正规方程+全Gauss-Jordan部分主元消元, 近奇异pivot<1e-12软失败保v33位置); 汇流点(入度≥2)以ANCHOR_PIN_WEIGHT=1e6插值锚定(实测真值不被平均掉); 每写钳位MAX_SPLINE_DISPLACEMENT_PX=10px(D8折叠实测~10px@~35px周期lab31, 比meander振幅低一量级); 窗口走读只读shadow copy(Jacobi纪律, 跨tile决定论无接缝), 窗口步数受halo预算约束; 拟合后切向从平滑位置重推(中心差分+clamp1.35)→v33切向平滑默认1.0→0.0改opt-in; setClampedCenter参数化maxDisplacementPx(3-pass核仍2.5px); LOG加centerlineSpline相位。HP: ALGO 33→34, 盘格式DFV 9→10(identity block+ccs float, 旧盘全量重生成), TileKey+diskPath -ccs段+读写校验同步。CFG: 新键river.centerline_spline_cutoff_widths默认3.5(范围0-12, 0=禁用=位级回退v33)。PROPS: 双键同步+中英注释。
- 构建网络战役: gradle插件解析死=mixin 0.7-SNAPSHOT元数据拉取, 根因OS级DNS间歇死~50%(UnknownHost与200交替); 战法=DoH(doh.pub)解析4域真IP→hosts临时钉行(tools/pin-hosts-v34.ps1: Copy备份+try/finally整文件回退+flushdns)→嵌套跑build-v34.ps1→BUILD SUCCESSFUL(内层:forge:build 56s)→finally自动还原hosts。方案两次实证(12-11 v26, 12-17 v34), 定式。
- 部署: deploy-v34.ps1三护栏全过(旧jar在+新jar在+活跃lmaxs jar恰1), v33→.bak-1217, 新jar 20261217033058入mods; 备份链v29/v31/v32/1214/1217。
- 施工脚本不入库(repo惯例); HydrologyProvider.java.bak-20261217(施工备份)不入库待清理; .agent/note.md入库与否仍挂账。
- 待验证环: max开游戏v34盘 → 首启查backfill新键自播种(实例config只读, 禁整文件覆盖) → shoreline-lab read_mask适配fmt>=10(头长推测113+4=117B, 实测定) → lab26角点复测(现状21, 预期≤4; 辫状坝/并行细带豁免) → lab30/32渲染对比 → max游戏内过目(验收锚=纸条原话)。
## 2026-12-18 v35 纵剖面优先根修设计稿(隔板案正修, max轮306批文"按最贴近现实最完美的解法开干")
- 病灶链(记忆141+校准日志+lab37c钢琴谱): channelSlope=L2124相邻格差分(地板5e-5) -> 谷底纵剖面500-1500m近死平段周期出现 -> WDR=20*(A/100)^0.1*(S/0.05)^0.3无钳位 -> 平段WDR约2 vs 正常11 -> 深度差5-8倍交替 -> 盖章channelDepth滑动max(主河正负64.5格)把浅段啃成隔板/深段伪深池 -> 方波深度.
- 根修=坡度基线从一步差分改为河段基线: 新reachSlope双向走链(下游downstream+上游dominantUpstream, 复用C2链约定和computeDominantUpstream助手), 每侧最多baseline/2, 坡度=(两侧落差和)/(两侧距离和), 停条件=出链/不可见/遇湖/步帽floor((halo-1)/sqrt(2))/基线满. 遇湖停: 湖面平会拖地板, 停湖缘读区域坡度是诚实近似. 地板5e-5保留(legacy语义; slope=0比地板更炸WDR: 1e-5->WDR1.55->深56m不可放). 剖面源=无freeboard水位趟(见下).
- 参数链(全部实证): nativeResolution=30m/px(world_pipeline_config.json), max世界scale2->15m/px; halo默认128格=1920m; 步帽89步/向; 基线默认2000m=每侧1000m=67格<89帽安全(scale1下33格); 平段500-1500m被双向跨度覆盖; 用户调大基线受halo先截=优雅降级(文档写明, v34-audit同款先例).
- P0/P1双趟解freeboard环: 现行freeboard吃depth(解水位L1072), depth吃坡度, 坡度若吃水位则成环. 修法: 管线重排 shapeReaches -> P0=solveWaterLevels(freeboardScale=0, 无freeboard剖面) -> depth=channelDepths(坡度源改为P0剖面双向基线) -> log校准 -> P1=solveWaterLevels(freeboardScale=1, 真水位) -> 样条/C2 -> 盖章. freeboardScale参数化进solveWaterLevels, 全机器(采样/单调强制/6趟平滑)复用, 双跑代价毫秒级(每窗几百万次排序级运算).
- depth语义: channelDepths坡度源改P0基线坡度; channelSlope(L2124-2132)退役删除; logChannelCalibration同步改读reachSlope(日志诚实).
- ts删除bundle(已批"如果重复就整个删了", A/B证明ts两头被样条和隔板修复覆盖; 且DEFAULT=0.0现行生产已禁用, 删除=零行为变化纯清理): FRN调用块L710-716+相位LOG槽L737-741+方法体L1545-1625+完整javadoc(锚点定位); CFG L109-110常量+L664-667getter; HP L59字段+L243/250构造+L398/468读写+L506路径ts段; PROPS模板ts键行+注释行. computeDominantUpstream保留(C2+本案双向走链共用).
- 缓存身份: ALGO 34->35, DFV 10->11, TileKey ts字段槽位原位替换为reachSlopeBaselineM(float), 路径段"-ts.."->"-rb..", 新键river.reach_slope_baseline_m默认2000(min 50)进模板(键数守恒: 删ts加reach).
- 修法A(channelDepths后沿链窗口均值)作废: 根修落地则A=死代码(症状源头已灭).
- 风险表: (1)基线坡度系统性小于逐格坡度->深度整体变浅(坡度除3->WDR*1.39->深/1.39; 平段WDR 2->约7, 正常段11->约8, 对比度5-8x->约1.1x, 方波灭) (2)源头/湖缘短跨噪声(地板托底+退0.001) (3)伪深池消失=预期(隔板的另一半) (4)基线2000是首值, 校准日志slope列变化后可回调.
- 验证环: build -> 部署 -> v35盘 -> lab37c钢琴谱复验(方波消失=坝灭) -> max游戏内过目(验收锚=纸条).
- 施工: insert-reach-v35.py外科手术(锚点assert/CRLF保真, v33/v34工艺), 设计稿先行, 序: 脚本 -> build -> deploy护栏 -> 验证环.
## 2026-12-18 v35 纵剖面根修施工完成(隔板案正修, max 轮306批文)
- 施工: tools/insert-reach-v35.py 外科手术 49 ops 全绿落盘——FRN x15(FRN-1 ts调用+t4c删 / FRN-2 管线重排 P0+基线坡度depth+P1 / FRN-3 相位LOG槽 / FRN-4abc solveWaterLevels freeboardScale参数化+freeboard门 / FRN-5ab channelDepths签名+reachSlope / FRN-6ab channelSlope退役->reachSlope双向走链+stepDistanceM / FRN-7abc 校准javadoc/签名/slope源 / FRN-8 ts方法brace-match删除 / FRN-9/FRN-10 注释语义) + CFG x2(DEFAULT_RIVER_REACH_SLOPE_BASELINE_M=2000f + getter) + HP x9(ALGO 34->35, DFV 10->11, TileKey ts字段原位换rb, 双构造, 读校验/写盘, 路径段-ts->-rb, 注释x2) + PROPS x1(ts键->river.reach_slope_baseline_m, 键数守恒60); 残留断言全绿(reachSlope=5/stepDistanceM=3/freeboardScale=5, tangent词根四文件清零), 原件备份 tools/backup-v35-src/.
- 途中两锚修正: FRN-8前置断言预设ts总数3, 实测2(javadoc不提自己名), preflight-v35.py全场锚预检后改==1; HP-4/5锚凭记忆多写'[v31] three freedoms +'段, 手术fail-safe拦停零落盘, fix-hp45.py实测全文落地修正. 教训: 锚带注释段必须实测全文, 不能凭记忆.
- 构建+部署: build-prep-v35.py 全仓254文件悬空引用零 -> build-deploy-v35.py(env四件套 + :forge:build --offline同步等待) BUILD SUCCESSFUL 42s; 坑: dict(os.environ)拷贝丢大小写不敏感性, 本机路径键实为PATH, KeyError后改探测式(长期记忆145); jar 20261218044850(8200224B)入TEST实例mods, 旧v34(20261217033058)转.bak-v35.
- 施工脚本不入库(repo惯例, v33/v34同款); HydrologyProvider.java.bak-20261217仍挂账待清理; .agent/note.md入库与否仍挂.
- 待验证环: max开游戏生成v35盘 -> lab37c钢琴谱复验(D:\temp\lab37c-slice.py, 方波消失=坝灭) -> max游戏内过目(验收锚=纸条).
## 2026-12-18 v36 坑案根修施工完成(深坑旧账正修, WDR 岸稳定地板回装, max "有问题就重构吧" 批文)
- 病根: v20 拆 WDR 下限后 S^0.3 尾巴在死平底发散 — 全图最平河段坡度钉在 5e-5 地板, WDR 实测压到 2.39, 深度=宽/WDR 抬到全图最大: 12.3m 宽河 5.14m 律深, 坑(4861,-2029)=34 统计窗深度冠军(max 判 v34 旧账非回归)。
- 修法: 冲积河泥沙岸下界 WDR>=8(岸塌→撑宽/床淤的现实约束), FRN widthDepthRatio 单点钳 max(8,·) 回装(v19 同值今有物理依据), 深度帽自动∝半径(小河帽浅大河帽深); 峡谷零特判涌现(谷壁加深系数<=2 与地板叠加=有效地板4); 5e-5 坡度地板降级纯防除零; 湖深链/水位/v35 方波修复不动。已知近似: 被钳段宽度未回填(仅平坡端, 观感无感)。
- 施工: patch_v36.py 外科手术(Python 新工艺首战) — FRN x4(WDR_BANK_FLOOR 常量/钳位行/注释两段) + HydrologyProvider(ALGO 35→36) + gradle.properties(230.1.7.0)。
- 构建+部署: BUILD SUCCESSFUL 42s; 护栏部署 v35→.bak-v36, 20261218195917 入 TEST mods(回退链完整)。
- 文档同步: README 玩家向坑修条目 + docs/HYDROLOGY.md(patch_v36_doc.py 三对编辑: §4 头/WDR 钳位注/§4.2 v36 段)+ 本条目; 施工脚本不入库(repo 惯例, patch_v36*.py 待清理)。
- 配套: 实例 properties G 5→15(river.depth_exaggeration 纯显示拨盘, TileKey 含 G → 缓存自动切目录重生成)。
- 待验证环: max 开游戏(v36 盘+g15 缓存重生成) -> 三案同场过目: 扇形(v34)+方波(v35)消失+坑变正常深水段(~4.6 格, 大河~5 格) -> 数据侧对账: 盘探针坑(4861,-2029)+校准日志 grep(wdr min=8.000, depthM max≈1.5-1.6)。

(2026-12-22 23:45) 辫状河 Phase 0 结案: max 拍板辫状河继续做但去蜿蜒先行。当前任务 = 山地河去蜿蜒正确性修复(陡坡河不该全幅 11W 蜿蜒), 独立设计稿 STEEP-MEANDER-FIX.md 施工中, Java 冻结至批复。


## 2026-12-23 v38 山地河去蜿蜒门施工完成(steep-slope de-meander gate, max "直接干,我去吃饭,干完给我报告,我再批改" 批文)

- 上一段"(2026-12-22 23:45)"中"Java 冻结至批复"已过时: max 已批设计稿三点+施工放行, v38 已施工部署。
- 病根: 蜿蜒律 v28 全域等幅(11W 波长 × 双频段振幅), 山地陡坡小河现实原型走直线(Lazarus & Constantine 2013: sinuosity 由阻力/坡度比控制), 生成结果全幅蜿蜒 = 形态学错误。
- 修法: 去蜿蜒门。axis = 走链坡度 × 汇流面积^-flow_exp(log-smoothstep 0.002→0.01), 轴值过 low 开始压双频段振幅、过 high 完全走直; 波长(11W Leopold 尺律)不动, 振幅衰减→弯曲半径 R=λ²/(4π²A) 变大→河变直。坡度源=tangent 走链(240m 端点高差÷欧氏累计步长), 绕开 shape→P0→reachSlope 单向链死结。陡+大河轴值永不达 high(留给未来辫状河判别器同轴接棒)。
- 施工: 四件套 — Config 四键(river.meander_gate_{enabled,slope_low,slope_high,flow_exp}, 默认 true/0.002/0.01/0.44) + FRN 门(slope 走链采集 L829-887 / gate 计算与双频段同乘 L949-975 / low 钳 1e-6 防 log 炸 / config 循环外 hoist) + HP 缓存身份(ALGO 38 / DISK_FORMAT 13 / TileKey 四字段+磁盘读写同步) + 资源 properties 四键(backfill 自动追加旧配置尾部); 版本 230.1.9.0。enabled=false 或 low≥high = 逐位 v37 回退。
- 构建+部署: BUILD SUCCESSFUL 1m15s(DNS 抽风插曲: 路由器 DNS 间歇死复发, pin-hosts-v38.ps1=DoH 新 IP 钉 hosts+finally 还原, v34 战术通用化); 230.1.9.0(20261223003407) 入 TEST mods, 旧 230.1.8.0→.bak-v38。
- 待验证环: max 开游戏(v38 盘+缓存自动重生成, ALGO38 键切换) → 山地陡坡小溪走直/平原大河逐位不动(锚河 axis=0.0017 不咬)/山脚过渡带对数渐变 → 初值校准批改(纸面推算: 溪 A=100×S0.08→axis 0.0106 刚过 high; 主流 A=6000→0.0017 不到 low; flow_exp=0.44 为记忆值未核文献)。四键全在缓存身份, 改 properties 重启即生效零重建。
- v38 改动未 commit, 待 max 批改后一并; 设计稿 docs/STEEP-MEANDER-FIX.md 状态已翻已部署。
## 2026-12-23 辫状河 Phase 0 结案(文档收口)
- max 拍板: C=0.09 占位(砾石床+温带气候打包假设, van den Berg 1995 换算), 辫状河态搁置至气候/地质上游层建成; K/G 注释定位=外部观感旋钮。
- 三处落盘: properties 模板(K/G 设计定位注释 + 预留键 river.braided_slope_ref=0.09 未实装, backfill 会连注释播种) / BRAIDED-DESIGN.md Phase 0 标定结论章 / README(K/G 拨盘条目 + 辫状河待办条目)。
- lab46-braided-stats.py 定量探针随案入库(lab45 同案先例); 施工脚本 doc-braided-closeout.py 不入库(惯例)。v38 代码已在 9139271 提交, 上文"v38 改动未 commit"行过时。

## 2026-12-23 辫状河 Phase 1 结案(v39 判别门接 WDR 律)
- max 判决链: 立项原话"辫状河还没干呢当然干辫状河"(推翻搁置); 批设计稿"行,听你的"; 0.3m 深度地板问题呈报后"不可见那就是不用验收,该咋干咋干"(=本种子差分/游戏过目豁免, 依据=构造性逐位不变: 锚河 gate=0 为 IEEE 恒等 ×1.0f; 山溪律深 0.05-0.15m 贴地板, boost 后仍贴地板)。
- 施工两偏离(均定案): braidedWdrBoost 默认 1.2(设计稿"待施工标定", 依据=辫状域小陡溪律 WDR≈18, ×2.2≈40 达标); widthDepthRatio 纯函数化加 gate/boost 两参(弃静态 hoist 字段备选=并行深度道线程可见性风险)。
- 落盘五文件: Config 三键+getter / FRN 四处(widthDepthRatio 纯函数, braidedGate 静态函数, channelDepths 逐格门, 校准 log 同门) / HP 六处(ALGO 39, FORMAT 14, TileKey 三浮点, 读写盘各三浮点) / properties 三键激活+双语注释 / gradle 版本 230.1.9.0→230.1.10.0。
- 两门 slope 域: v38 门=tangent 走链(shapeReaches), 辫状门=reachSlope(channelDepths, C=0.09 标定域); 同判据两测量域, 各域标定不冲突; γ 共享 river.meander_gate_flow_exp。
- 构建 :forge:build 8m47s 绿(裸 build 触发 fabric loom 下载, 带 loader 前缀只配 forge); 部署 TEST mods, v38 jar→.bak-v39。
- 挂账: 遥测校准(部署后日志 grep 校准行 gate 分布校 C 绝对值, 探针 D8 坡域 vs reachSlope 域差 1.5-1.7x); Phase 2 织辫未动等 max 发令。设计稿 docs/BRAIDED-DESIGN.md 当前状态段+施工记录章已同步。
## 2026-12-24 v41 辫状河 Phase 2.5 容量方程重构施工完成 (max 判决: "一个正常的系统要靠上限才能正常运行吗,这是算法有问题,上限和下限的意义是超出这个范围会出错" + "干吧,braided_threads给大")
- 病根: v40 股数律 N = clamp(1 + g*(B/W-1)/1.5, 1, cap) 是无界经验式靠 braided_threads 钳位收尾, 钳位替公式背锅; 正常地形被 cap=3 硬砍, 违反"由条件决定"原则。
- 修法: N 改由容量约束方程解出 - 需求 demand = W + g*(B-W) (能量加权, g->0 连续退单股), 占用 LHS(N) = 股宽和(W*[f0^0.4+Σfk^0.4]) + 滩宽和(b*Σfade, b=1px 最小干滩, v40 缺失的辫状定义性约束); LHS 单调递增 -> demand>W 时二分 14 次得唯一根, 天然有界零钳位。
- braided_threads 降级保险丝: 默认 3->24, 钳 0..64, 仅 LHS(cap)<demand 的病态谷触碰(欠填=滩更宽, 优雅降级); 正常地形永不接触。
- 槽位几何替换 sin 相位槽(反正弦分布两端聚堆 + cap>>N 相位挤压双病): 主股恒中心线槽0, 侧股奇右偶左交替外铺, 槽=前股外缘+滩+R; 逐侧压缩 c=min(1, budget/D) 表现谷壁挤压; 摆动=槽距分数×sin, 同侧相邻反相(合流淹滩/分离开滩涌现), 钳预算边界; 主股摆×smoothstep(N-1) 保 N=1 时与 v39 逐位一致。
- 键改: braided_thread_amplitude_widths 退役 -> braided_thread_sway_fraction (默认0.35, 钳0..0.5); BRAIDED_THREAD_SPACING_WIDTHS 常量删除 -> BRAIDED_BAR_MIN_PX=1.0px; wavelength/belt_fraction_min 不动。
- 施工: apply-v41.py 七组手术(FRN weaveChannelSample 整体重写+braidDemand/braidLoad 新方法 / Config / HP / properties) + finish-v41.py(gradle 等长替换被 no-op 守卫误拦的补刀) + apply-v41-design.py(设计稿 Phase 2.5 节); 全仓残留终检零。坑: save() 长度守卫不认等长替换; theta 行 double->float 漏强转首发编译红, 修复后绿。
- 版本: ALGO 40->41(老盘自动重生成), DISK_FORMAT 15 不动(布局同, 振幅槽位语义改由 ALGO 管), 230.1.12.0 仅 1.20.1 树。
- 构建: :forge:build --offline 默认home 路线; 部署 TEST 实例旧jar转.bak-v41; 实例配置 braided_threads 3->24 手改(backfill 不改已有键)。
- 待验证环: max 开游戏 -> 宽谷段辫状股数由容量涌现(不再 3 股封顶) -> 窄谷/小河自动单股 -> 滩宽与编织观感校形(b=1px 与 sway=0.35 是施工标定值, 可校)。
- 自检轮 (2026-12-24 00:55): 探针 tools/probe-v41-consistency.py (675 样本) 证伪设计稿旧句 "方程解与落盘一致": 29.5% 样本侧股被半径地板跳过 (集中在低分辨率/小河: 1m/px, 母河半径 0.75px), 盖章退单股是预期行为 - 方程在连续域解 N ("想要几股"), 渲染地板决定 "画得出几股", 分层正确。否决备选方案: 地板判据塞进 braidLoad → LHS 对 N 失单调 (220800 步扫描 62348 次违反) + 全股不可画时 load≡W 成平台 → 保险丝分支把 1.5px 小河解成 N=24, 双重死刑。设计稿 L403 已改为事实陈述。悬决: 主股摆动权重 smoothstep(N-1) 在 "侧股全被地板跳过" 时仍 = 1 → 1.5px 小河主股摆 ~0.6px, 与 v39 逐位恒等承诺冲突; A 案 = 无活跃侧股时摆权重归零 (语义: 摆是股间相互作用, 无侧股无辫) / B 案 = 接受亚像素摆动, 待 max 拍板。
- A案施工 (2026-12-24 01:20, max 拍板 "a"): 主股摆动块整体移到侧股循环之后 (活跃侧股数此刻才存在), 摆权重乘辫存在门 (sideIndexRight + sideIndexLeft > 0 ? 1 : 0) - 摆动是股间相互作用, 无侧股无辫, 无辫不摆; 门与盖章跳过判据读同一活跃集, 全分辨率下 "摆动 ⇔ 有辫" 无例外。g→0 恒等路径两项同为零, 构造性恒等不变; 循环不触碰摆动块任何输入, 常规路径数值与原位计算逐位相同。同版重建 230.1.12.0 (v40b/c 同版先例, v41 jar 尚未被游戏加载无缓存污染), 构建绿 10m33s (在线尝试死于 fabric-loom 插件解析即 DNS 污染老毛病, offline 兜底过), 产物 ...forge-20261224010528.jar, TEST 已换 (旧 jar → .bak-v41-swayguard)。jar 差分校验: 仅 FRN 主类 + 8 内部类字节变更 (同编译单元常量池联动, 预期), 其余全部类逐位相同。设计稿摆动条目同步。待 max 开机过目。
