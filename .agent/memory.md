<!-- ID:001 -->
[2026-10-11 v3终版,已推翻v1雨闸门模型] VS2 2.4.11 world_weather 哨兵坐标bug(全案报告:vs-td-investigation/CASE-REPORT.md):船坞区块ticking+任意镂空/悬空/地下ship→tickChunk每tick以1/16抽列做冰雪探测查getBiome(不问天气:晴天raining=0全速复现,level.dat字节级证实;/weather clear已执行且无效)→VS2 occlude对镂空列返回哨兵(0,minY-1,0)→useBiomeAtWorldPos无条件套shipToWorld→输出c_w+R·(-c_s)≈船坞模长(2400万格级)且随船摇晃逐tick移动→TD等同步推理型BiomeSource必miss→主线程每tick park 3.5-5.4s→TPS0.18,无自然终点(流停=退档[Stopping server前8秒签名]或船坞卸载)。修复:VS2侧两个wrap(useBiomeAtWorldPos/usePrecipitationAtWorldPos)加 if(pos.getY()<level.getMinBuildHeight()) return original.call(level,pos);;BiomeSource mod侧防御=Server thread且缓存miss直接走default/null fallback。诊断指纹:远点半径=某船坞中心模长+角度窄弧单调漂移+每tick恰1次miss+离群点模长=另一船坞。v1翻车教训:对MC源码的"记忆"未核对禁止当事实(唯一记错处=isRaining守卫);"雨停"从"流停"反推=循环论证。
tag: Minecraft, VS2, bug根因, mod兼容, 哨兵坐标
<!-- END:001 -->
<!-- ID:002 -->
[2026-10-12] 用户(max)对VS2(Valkyrien Skies)开发组强烈反感:更新不积极、文档不好好写、开发组小圈子各行其是。倾向避免与其交互、不想编译VS2本体。涉及VS2 bug修复路线决策时:优先本地mixin模组或下游防御,PR只作fire-and-forget;勿默认用户愿意等上游或升VS2版本(其整合包锁2.4.11)。
tag: Minecraft, VS2, 用户偏好, 修复路线
<!-- END:002 -->
<!-- ID:003 -->
Max 的待办/备忘录是单文件扁平记录,路径: D:\Documents\my\日常\置顶\!备忘录-剪贴板-随笔记-待办_不要删除这个文件.md (约19.9KB@2026-11下旬,持续增长)。注意: 原路径 D:\Documents\my\日常\ 下的同名文件已不存在,只留了一个零字节的占位txt写着"备忘录,笔记,提示词已经迁入置顶文件夹内",文件实际位于 置顶\ 子目录内。"置顶"文件夹内还有: aiagent代码提示词.md(33.7KB), ai代码提示词.md(14.9KB), ai通用提示词.md(11.4KB), 生物掉落物合理化.md(20KB)。标记约定: 无前缀=未完成,✔=完成,❌=决定不做,➖=部分完成,⭕=搁置/纠结中,🟡=进行中,⚠️=特殊注意,可多个按时间序。分类: 杂乱/整合包(Integrated Revolution 2040,E:\MC\.minecraft\versions\Industrial Revolution 2040)/pokeragent(本地D:\Documents\my\Poker Agent)/mc模组(本地D:\Documents\mcmod)/tht(TansHugeTrees,https://github.com/LMaxRouterCN/TansHugeTrees)/emi(LMaxs-Recipe-Viewer)/Terrain diffusion(https://github.com/LMaxRouterCN/terrain-diffusion-plus)/tdh(terrain-diffusion-horizons,https://github.com/LMaxRouterCN/terrain-diffusion-horizons)。
tag: 待办文件，备忘录路径
<!-- END:003 -->
<!-- ID:004 -->
2026-10-18 02:17 审查结论: 爆炸效果重写与大火燃烧重构在本地为纯绿地项目, mcmod全部项目过目加全盘检索AppliedCannon零命中, 无任何现有代码。可行性报告落盘于 D:\Documents\my\日常\爆炸大火-可行性审查\爆炸与大火-可行性审查报告.md。核心: 爆炸=射线改体积场, ExplosionEvent.Start取消加getToBlow填充, 零mixin, 中等难度, 建议先行; 大火=燃烧管线, 架构决策留给max: chunk级SavedData燃烧图(推荐) 对比 每方块BE, 中高难度; 两项目共享分帧调度器基建。许可证MPL-2.0, Forge 1.20.1。
环境事实: max真实桌面路径为 D:\Desktop 而非C盘用户目录下Desktop; 后端终端为PowerShell。
[2026-11-10 更正] 桌面"30分钟后休眠.bat"现为正常30分钟版: 触发器 AddMinutes(30) 已实锤(全文复读), 早前"AddHours(2)漏改"报告过时(10-18当天或之后已被修正)。残留: 计划任务名仍叫 AutoHibernate2h(纯名字无功能影响, 取消=桌面"取消休眠.bat")。等效执行: Register-ScheduledTask -TaskName AutoHibernate2h -Action (New-ScheduledTaskAction shutdown.exe /h) -Trigger (Once -At (Get-Date).AddMinutes(30)) -Force。桌面bat一览: 2小时后休眠/2小时休眠/30分钟后休眠/结束所有进程/取消休眠/杀edge/杀filec/杀QQ/重启EarTrumpet。
tag: 爆炸, 大火, 绿地项目, 可行性审查, 桌面路径, 休眠bat
<!-- END:004 -->
<!-- ID:005 -->
LLMwc4n是max的LLM提示词/破限分享仓库,用户常来开issue求助模型拒绝问题. 2026-09-25时max自述要忙一两个月(约到12月). 5个open issue全是用户求助: #2(2025-11),#4(gemini敏感词),#5(ds已"打穿",用的claude-fable-5.1改的提示词),#6(捧场),#8(2026-10-13,v4/v4.1被拒,等max回复). #7编号空缺(404).
tag: LLMwc4n项目, 用户求助, max忙期
<!-- END:005 -->
<!-- ID:006 -->
pipez fork 远端定稿(2026-11-06):仓库已改名 https://github.com/LMaxRouterCN/LMaxs-Pipez-fork(原fork名pipez),工作分支lmaxs/1.20.1,云端头0fddedb,本地origin已指向新名。旧私有仓已由max网页手删(gh无delete_repo scope,跳过了授权流程)。三commit:894b17c镜像适配,175312c BFS修复(#1),0fddedb案卷文档(GOAL-PLAN/TODO/AUDIT/ENERGY-MAP+.agent,公开化max豁免)。遗留:1.上游henkelmax/pipez无LICENSE,正式分发前需上游许可确认 2.默认分支仍是master(上游快照),lmaxs/1.20.1非默认,待max定 3.fork的parent显示null疑似已detach(未验证) 4.#1修复后未跑构建(import星号导入,大概率过未验证) 5.分支名与备忘录规范(1.20.1+forge)不一致,维持现状
tag: LMaxs-Pipez-fork, git远程, 发布闭环
<!-- END:006 -->
<!-- ID:007 -->
GitHub Search API(gh search / search/issues)索引滞后且分页排序不稳定: 近期创建的issue可能完全不在结果(实例:LLMwc4n#8和WindowTextExtractor#1存在于GraphQL直查但搜索无),total_count与实际可有±几条抖动(实例:BCLib#172在第2页和第3页重复出现). 权威做法:名下仓库用GraphQL批量查,具体issue用repos API直查. 2026-10-18实测.
tag: gh-cli, 搜索索引坑, 数据可信度
<!-- END:007 -->
<!-- ID:008 -->
gh api -f key=true 发送的是字符串"true"而非JSON布尔,subscription端点(PUT /repos/{owner}/{repo}/subscription)不认就静默空转:HTTP 2xx退出码0但订阅不生效,2026-10-19实证(failed:0但27仓未建订阅). 正确做法:JSON body管道喂gh api --input -. 回读验证必须独立GET,不能信PUT退出码.
tag: gh-cli, API坑, 布尔参数, subscription
<!-- END:008 -->
<!-- ID:009 -->
exec已在PowerShell中运行,不要再套powershell -Command "..."双层:外层引号会对$变量先行插值,内层收到的脚本$n/$fail全成空壳,foreach直接ParserError. 直接裸写循环/管道即可. 2026-10-19实证.
tag: exec指令, PowerShell嵌套, 引号插值坑
<!-- END:009 -->
<!-- ID:010 -->
2026-10-19 IR2040启动卡死定案闭环: Ixeris 4.6.9+1.20.1-forge线程接管与FML早显窗口互锁死锁. 机制: 原main线程被改名Ixeris Event Polling Thread,卡在MainThreadDispatcher.await不泵Win32消息,Ixeris另开线程跑Minecraft构造,fmlearlydisplay对该早显窗口glfwSetWindowTitle跨线程同步SendMessage需等待消息泵→环死锁. max回退Ixeris旧版后启动成功=根因实证. 证据: jstack dump在$env:TEMP\ir2040_td.txt(另存D:\Documents\my\ir2040-thread-dump.txt待确认),日志冻结15:59:14.920,Render thread卡937s仅耗2.1s cpu,已排除磁盘/Defender/堆(Xmx14336m)/双显卡. 后续: 给Ixeris仓库开issue,草稿证据链齐. 该包mods在版本隔离目录,E盘机械盘与本案无关.
tag: bug根因, Minecraft, Ixeris
<!-- END:010 -->
<!-- ID:011 -->
2026-10-19 create等写入载荷的转义坑: 运行中后端会把载荷里的```替换为三反引号; 需要在目标文件保留字面```时(如给源码写断言), 用字符串拼接(TICK+3)绕开替换. 三反引号直接写载荷会原样落盘但破坏聊天端markdown渲染, 应写```让其转换. 自2026-10-19起后端转义新约定: 载荷中的反斜杠+反引号由后端还原为字面反引号, 旧记号退役(后端重启后生效, 重启前旧记号仍有效).
tag: API坑, PokerAgent
<!-- END:011 -->
<!-- ID:012 -->
2026-10-19 终版勘误(覆盖旧版): (1)双禁铁律: 指令标记序列(方括号包裹的cmd/code那两对)不得以字面形式出现在载荷与正文任何位置(注释/引用/示例不豁免), 讨论时用口述或码位描述. (2)码位铁律: 凡引用文件已有特殊字符一律从文件自适应提取(探针)或\uXXXX写法, 永不凭记忆心算(两连错: 12300=角括号, 12336=U+3030波浪线; 方头括号=U+3010/U+3011). (3)GBK控制台: python脚本print非GBK字符会UnicodeEncodeError吞诊断, 开头sys.stdout.reconfigure(encoding='utf-8', errors='replace'). (4)剪贴板read经展示层转换不保真, 取证一律行号模式. (5)旧记号TICK+3字面写入remember/memory载荷会被运行中旧后端替换成三反引号存进记忆文本, 记忆里提及该记号用TICK+3拼接口述. (6)转义语义生效条件(实测修正): commit 72a761a后实测运行中后端仍为旧语义(反斜杠加反引号原样落盘, 旧记号替换仍生效)——备份通知不能证明重启加载了新代码(该功能4ad4306就有); 转义还原需max重启后端后生效, 重启前载荷继续用旧记号, 重启后切反斜杠转义, 要字面反斜杠加反引号则双写反斜杠. 关联011.
tag: API坑, PokerAgent
<!-- END:012 -->
<!-- ID:013 -->
[2026-10-26深夜终态] IR2040客户端冻结案→已发布GitHub issue: https://github.com/Antikythera-Studios/epicfight/issues/2625 (title带[1.20.1/20.14.17]前缀,body 8523字符,OPEN).根因链:Render thread钉死在EpicFight 20.14.17 AnimationClip.getPoseInTime:100(NaN毒化二分搜索,三个分支全false区间永不收缩)←SPChangeLivingMotion包处理→ClientAnimator.offAllLayers→Layer.off→getEnabledPose→ConcurrentLinkAnimation.getPoseByTime:72→NaN elapsedTime源自AnimationPlayer.tick 48-51(EMPTY_ANIMATION totalTime=0且isRepeat=true,elapsedTime%=0→NaN,任何曾被禁用的composite层一tick带毒).NaN出生:Animations:143匿名DirectStaticAnimation→StaticAnimation()无参构造99行super(0.0F,true)→EMPTY_CLIP(AnimationClip:14)clipTime默认0.修复建议三条已在issue:tick守卫getTotalTime()>0/getPoseByTime洗NaN/animationClip加NaN守卫.验证闭环:dump栈23帧epicfight侧9帧与本地源码双向锁死,线上body每行断言有实锤.完整案卷D:\Documents\my\日常\epicfight-bug-case\(body.md/issue-draft.md v2/evidence两dump).dump原件%TEMP%\mc_td.txt与td2.txt.后续:max网页审+拖dump附件,可插桩build定位具体entity/animation对(需复现).次生案:DH-Regen Queue烧核非死锁,零BLOCKED,不另报.教训:jcmd的nid是十进制(Zulu21).附:StaticAnimation.java:101上游typo"emtpy"无关本bug.
tag: bug根因，Minecraft, EpicFight
<!-- END:013 -->
<!-- ID:014 -->
2026-10-26 PokerAgent框架坑(v2修正): ①create指令写入内容约4000字符处静默截断,回执仍报"已创建"——大文件必须分块(每块≤1500字符)+append+每块read校验,严禁单次写长文档. ②append会剥掉新块开头的全部空行(不是只吞一个!前缀空行防吞策略无效),接缝补空行只能用replace -l. ③replace默认整块匹配,行内片段搜不到;精确改行用-l行号模式,支持2行扩3行的插入. ④同一轮连续两个行号replace:先执行行号大的(下游)再小的(上游),否则前面插入导致行号漂移会打错位置.
tag: API坑, PokerAgent
<!-- END:014 -->
<!-- ID:015 -->
2026-10-26 gh api + PokerAgent exec通道实测谱系(修正:推翻早前"含管道必挂"的过度概括):
[安全] 裸URL零flag的gh api;简单jq字符串路径(--jq ".workflows[].path" / --jq ".content");exec内含PowerShell管道的纯本地命令(Get-ChildItem | Select-Object 实测通过).
[挂起无回执] gh api加自定义Accept头(-H "Accept: application/vnd.github.raw");gh api --jq ".content" 后接PowerShell解码管道(ForEach-Object内嵌套中括号圆括号).
[疑似毒,未干净验证] jq表达式内转义嵌套双引号——今晚样本被正文标签污染混杂,早前轮次有独立案底,标记存疑.
[立即报错] gh api -o 不存在(那是curl的flag).
[框架解析铁律] 解释性正文严禁字面出现中文方括号形式的cmd或code标签对——后端会从假标签起抓,把后续散文连同同批真指令一起解析成垃圾,连环报"未知指令".引用标签一律用英文方括号描述.
[输出纪律] 今晚三次消息停在"即将发指令"的冒号处然后直接结束,指令块从未生成.铁律:宣布与指令块必须同条消息,消息不得以预告冒号收尾.
[取文件内容标准姿势] contents端点用--jq ".content"拿base64,回执按宽度折行,去换行再解码;验标签或操作真伪,直接打事件API看actor字段.
[批量解析观察] 深夜四指令批(2×memory+remember+read):remember碎裂出2条未知指令噪声(正文首行+闭合code标签被当指令名),016回执出现两次,疑似碎裂触发批内重放(幂等无害),最终全对(remember新内容经注入回执自验).推论:批内多行指令可能碎裂并引发重放,非幂等变更(gh issue comment/add-label等)忌混批,单独成条发送.
tag: gh-cli, API坑, exec指令, PokerAgent
<!-- END:015 -->
<!-- ID:016 -->
2026-10-26 实锤版+2026-11-02补遗: epicfight上游自动打标机制已由events API验证. issue#2625唯一labeled事件: actor=github-actions[bot](type:Bot),时间2026-10-26T12:53:13Z(贴issue创建后约1分钟). 机制全貌: 仓库.github/workflows/issue-label.yml监听issues opened,按author_association分流——OWNER/MEMBER/COLLABORATOR打"core contributor",其余所有人(含max/LMaxRouterCN)一律自动打"triage",由workflow内gh issue edit --add-label执行. 结论: 该仓库所有外来issue出生即带triage,与人工关注零关联. 通用方法论: 判断issue标签是否人工,查events API对应事件的actor字段,bot即自动化. 2026-11-02补遗: issue#2625的comments字段=1之谜已解——挂附件=发comment,comments API实锤返回10-26T13:01:55Z一条,作者LMaxRouterCN,内容为双dump附件链接(ir2040-ef-td1/td2.txt). 此前events流无commented记录是当时查询的时间窗口问题,附件挂载确实以comment形式落地,疑点闭环. 转写件中GITHUB_VTOKEN错字确认是base64转写噪声,workflow文件本体完好(bot实际执行成功).
tag: EpicFight, gh-cli, 数据可信度
<!-- END:016 -->
<!-- ID:017 -->
[2026-11-02] EpicFight issue#2625 侦察收尾+决策落定(013根因链续篇): ①两分支全链实锤: 1.20.1(HEAD 20.15.1)涉案三文件自20.14.17零改动,issue行号分析对HEAD原样成立;1.21.1(默认分支)tick无守卫+EMPTY匿名类+StaticAnimation无参构造super(0.0F,true)三环同构中招."emtpy"typo两分支都活着. ②上游GPL-3.0;PR队列尸检:外部2521/2591/2605+内部2573全躺3-7个月零合并,issue零真人回应→上游PR=发射后不管. ③全库搜NaN无重复劳动(仅#2625+2021老issue#449). ④2026-11-02晚max拍板:路径C双轨确认. README动机定稿:epicfight本体更新快,但附属Weapons of Miracles更新极慢且闭源,玩家被锁旧版epicfight,上游合并也大概率不回移旧分支→独立mixin模组是旧版玩家出路. 模组名候选EpicFight NaN Freeze Fix(推荐,参照VS2 Sentinel Guard Fix句式)/EpicFight NaN Guard,查重后定. max将自建项目文件夹+转移PokerAgent工作目录,目录就位后项目正式启动,届时定PR分支(1.20.1先行待确认)与修复层级(tick守卫根修+getPoseInTime纵深+可选ConcurrentLink洗startsAt). GPL注脚:本地LAN自用零风险,整合包公开发布时mixin挂GPL-3.0最稳. 证据:案卷epicfight-bug-case\evidence\upstream-src-20261102\五源码副本,GOAL-PLAN.md含完整侦察章节
tag: EpicFight, 修复路线, Minecraft, mod兼容, bug根因
<!-- END:017 -->
<!-- ID:018 -->
2026-11-02 教训：自动模式二次确认唤醒时，连发多条"任务未完成，挂起中"式极简回复，每条都是一轮对话，都会截断最老上下文，把关键决策点细节顶丢。正确做法：任务挂起等用户决策时，唤醒回复必须零冗余（一句确认未完成），不发多余指令，用户回归后从GOAL-PLAN.md/memory/git log恢复现场，而非反复空转回复。
tag: 空转教训, 自动模式, 上下文管理, PokerAgent
<!-- END:018 -->
<!-- ID:019 -->
Minecraft联机拓扑(2026-11-02确认,含修正):max(游戏id=LMaxRouter)开Forge1.20.1整合包"Industrial Revolution 2040"(E:\MC\.minecraft\versions\下,549mods)单人世界→Open to LAN(手动指定25565)→SakuraFrp隧道(节点名gali,公网门牌frp-now.com:21540,免费档10Mbps上限)→朋友old_gali连接。朋友客户端=其机器上的Forge镜像(经FML握手+36min游玩推断),非Fabric。E:\MC\juyue123≠朋友端:它是PCL实例的Fabric1.20.1轻量建筑包(28mods:litematica/printer/axiom/syncmatica/worldedit/lanserverproperties),与IR2040联机无关。实证(10/26晚):36min内old_gali异常掉线重连4次(无一次正常"left the game"),join间夹等距重复异常栈,断线根因(带宽vs服务端异常循环)待日志定性。max端kreno jar文件名含空格前缀:"优化-性能   Krypton Reno-forge-1.20.1-26.1.1-1.20.1.jar"。
tag: Minecraft, 联机拓扑, old_gali, SakuraFrp, mod兼容
<!-- END:019 -->
<!-- ID:020 -->
PokerAgent create指令坑(2026-11-03):对同一路径连续create两次以上时,第一次create会把被覆盖文件移入.agent_trash回收站,第二次create若回收站已存在同路径历史备份则拒绝执行(报错"回收站已存在该路径的历史备份")。解除法:把.agent_trash下对应备份文件改名或删除(如GOAL-PLAN.v1.bak.md),再重发create。勿在指令名上猜(是create不是write)。
tag: API坑, PokerAgent, 文件操作
<!-- END:020 -->
<!-- ID:021 -->
2026-11-03 弹药盒×aeinfinitybooster失配案,完整证据链与可复用结论:
①NoSuchFieldError消息里打印的类型是【调用方编译期烧死的期望类型】,不是目标类现状。诊断法:两边jar各javap一次比对字段描述符(javap -p -classpath <jar> <全限定类名>)。
②aeinfinitybooster 2.1.0(2026-10-23发布)做了RegistryObject→Supplier字段类型迁移,字段名不变描述符变;旧线1.0.0+19/+20(Modrinth)和1.0.0+51(整合包v50实际pin的版本)仍是RegistryObject。Forge社区这波迁移是下游mod的隐形ABI断点。IR2040包v50.zip内含+51原版jar,回滚材料在包本体里(勿重复下载边角版)。
③mixin软依赖模式(编译期不链接对方+mixin注入直接字段访问指令)会把对方字段类型冻成ABI:注入期不解析字段所以启动无异常,首tick执行到getstatic才链接期炸,常被tick崩溃拦截类(Neruina)吞掉。症状=聊天栏刷"捕获到物品堆叠"+服务端不崩+日志NoSuchFieldError。
④修复四路:回滚(最优=从包zip抽原版pin版本,配磁盘CreationTime取证定位"谁何时换的mod")/等作者适配/踢mod/ASM手术(getstatic描述符改Supplier+invokevirtual改invokeinterface,栈形状不变checkcast保留,只动mixin类)。
⑤取证技巧:mod文件CreationTime vs v50.zip内条目对照 = "包解压落盘"vs"后来手动放入";lightspeed-cache内mod指纹=包实际跑过的版本;包config目录有无某mod配置文件=该mod新功能是否被用过。
tag: bug根因, mod兼容, Minecraft, mixin, 字节码, 修复路线
<!-- END:021 -->
<!-- ID:022 -->
(2026-11-03 max告知)当前对话渠道的文件上传API已损坏,read全文模式(剪贴板API整文件上传)不可用;字面量读取上限80000字符,大文件必须行号模式分段读,或exec+Select-String在本地过滤只回显命中行。影响:通读大源码(PokerAgent框架/大Java项目)成本极高,max因此冻结了PokerAgent框架侧全部待办。选活时优先小JSON/配置文件类,或grep定位后局部读
tag: API坑, 上下文管理, exec指令
<!-- END:022 -->
<!-- ID:023 -->
[2026-11-03终态v3-项目完结]EpicFight-NaN-Freeze-Fix全链闭环含实测:①修复(0002124,分支1.20.1forge)②构建(3mixin OK)③投mods清旧1.0.0④GitHub release(repo public,url=https://github.com/LMaxRouterCN/EpicFight-NaN-Freeze-Fix/releases/tag/v1.0.1,jar asset在位)⑤max实测通过(首帧不崩+JEI漏斗45mb/高炉矿车450/合成10)。代码侧+验证侧全终结,零未完。完整因果链:改整合包配方→TC连坐(026)→EF冻结(013)→mixin尾参崩溃(024)→1.0.1→实测销案。nanhealthfixer定性:TeamPotato血量卫生mod,服务端only三事件监听洗NaN/负值血量+取消NaN伤害,与本mod动画时间线正交零冲突,max未表态去留(纯功能选择)。遗留仅两项无时限:上游issue#2625跟踪(自动triage机制见016)+上游PR fire-and-forget可选(见017,PR队列3-7个月)。教训:行动前探remote勿信记忆;非原版mixin handler尾参必javap实测运行时jar;dev依赖版本≠运行时+remap关闭时编译期校验不可信
tag: 当前任务, 1.0.1发布, nanhealthfixer定性, 发布闭环
<!-- END:023 -->
<!-- ID:024 -->
(2026-11-03)EpicFight-NaN-Freeze-Fix(D:\Documents\mcmod\EpicFight NaN Freeze Fix)崩溃根因:ConcurrentLinkAnimationMixin的@Inject(method="getPoseByTime")handler尾参用了CallbackInfo,但epicfight 20.14.17运行时该方法返回非void→mixin校验报"CallbackInfoReturnable is required"→APPLY失败→游戏死。触发链:进世界首帧LocalPlayer构造→epicfight挂capability→ConcurrentLinkAnimation类首次加载→mixin转换爆炸。主菜单阶段不触发目标类加载,故装载期全程无报错。修法:尾参改CallbackInfoReturnable<javap实测返回类型>,逻辑不变(只洗startsAt,不setReturnValue不cancel,纯观察合法)。另2个mixin(AnimationPlayer根修/AnimationClip兜底)同款风险待javap审计。编译期未拦截两嫌疑:①commit cd1a3a7关remap连带瞎掉AP签名校验②dev依赖epicfight版本≠运行时20.14.17。教训:非原版目标+remap=false时,编译期校验不可信,mixin handler尾参类型必须对运行时jar javap实测
tag: bug根因，EpicFight, mixin, Minecraft
<!-- END:024 -->
<!-- ID:025 -->
(2026-11-03事故立规)exec输出纪律,三次同源教训(两次回执超长+一次锟斤拷洪水卡爆前端):①任何内容读取前必须先查文件大小+扩展名,二进制(zip/jar/mca/png/nbt)永不当文本读,白名单=json/toml/txt/md/js/java/mcmeta等纯文本②每级输出双上限:Select-Object -First N+单行Substring截120字③对-Recurse文件集做内容搜索必须带扩展名过滤④PowerShell/框架无输出保护,洪水=前端死,保护层责任在agent侧
tag: exec指令, API坑, 用户偏好
<!-- END:025 -->
<!-- ID:026 -->
(2026-11-03漏斗案终态-实测通过)max自定义配方/数据包改动固定在config\openloader\data\LMaxRouter Datapack(版本目录E:\MC\.minecraft\versions\Industrial Revolution 2040\config\openloader),排查配方先查这里,kubejs和saves世界datapacks搜不到是假阴性;openloader结构=data放数据包/resources放资源包(内有MusicPack/resourcepack/Unique Dark大量二进制,exec内容扫描必须绕开);TC匠魂melt配方有共用条目(ingot_5.json=高炉/漏斗/矿车共享450mb),改单物品数值必须拆分:覆盖原配方移除目标+新建独立配方,直改连坐;vanilla datapack JSON不吃注释。mods顶层465个jar,命名=中文前缀+英文原名(本体:匠魂-TConstruct-1.20.1-3.12.1.231.jar,前置:前置库 匠魂 地幔-Mantle-1.20.1-1.11.117.jar,附属:魂樱工匠-sakuratinker-1.4.2.3.jar+前置etstlib/l2library/sakura_library),按英文名正则找jar必漏本体,须全列或带中文关键词;TC melt配方路径data\tconstruct\recipes\smeltery\melting\metal\iron\,锭=90mb基准。2026-11-03凌晨max实测三断言全通过(45mb×10=450mb=90mb×5锭,合成10/熔炼/连坐清),配方案销案
tag: Minecraft, openloader, 配方排查, 文件操作
<!-- END:026 -->
<!-- ID:027 -->
(2026-11-03)PowerShell坑:非StrictMode下访问.NET对象不存在的属性返回$null且不报错(笔误$z.EnEntries→静默null),null经管道给Where-Object产出零项→"零命中"类输出无条件成立,具有欺骗性。防御:①判定"是否为零"前先打印已知非零的总量自检(证明扫描器活着,如recipe总数)②可Set-StrictMode -Version Latest让笔误变显式报错③zip条目扫描属性$z.Entries逐字符核对。同类:引号插值坑
tag: PowerShell, exec指令, 文件操作
<!-- END:027 -->
<!-- ID:028 -->
万能闸门UniversalGate(立项2026-11-06),路径D:\Documents\mcmod\UniversalGate,GOAL-PLAN.md已落盘。核心:max的"0厚度传送门"方块,外表普通方块,逻辑上从世界拓扑删除该格,两侧焊住。架构(含关键修正):单点mixin折叠getBlockState因方向歧义死掉(查询无方向参数),定为"translate(pos,dir)定向翻译原语+系统入口薄钩"(流体传播/updateShape/capability,只看坐标不看内容,零方块类型特判)。实体穿越=碰撞箱置空零mixin。管道网络不融合(代理限流阀语义,深度防环)。v0:同维度对面配对,深度1,验证T1-T10(水7格自检/双箱63格/FE直充/实体穿)。最大风险:1.20.1注入点未核实,Phase 0反编译调研=go/no-go关口;neighborChanged需BE主动桥;写路径漏一条=水写进闸门。状态(2026-11-06):Phase 0调研已授权但排队中(前面有max的其他优先任务),mod代码冻结未授权。待max定:正式名/开关交互/FE取舍/外观/配置项
tag: 万能闸门, 绿地项目, 当前任务, Minecraft, 架构决策
<!-- END:028 -->
<!-- ID:029 -->
万能闸门Phase 0结论(2026-11-06):GO。报告在research/phase0-report.md。核心事实坐标:流体写=FlowingFluid:253 setBlock(pos,fluid,3)直写,漏翻译水顶闸门(实锤);流体读双通道Level.getBlockState(L351→LevelChunk:150)+Level.getFluidState(L360→LevelChunk:187)必须双钩;邻居通知总闸=NeighborUpdater接口(redstone包,Level:147唯一CollectingNeighborUpdater实例);渲染读走RenderChunkRegion直调LevelChunk.getBlockState绕过Level层→与逻辑读正交,翻译写物理落格渲染自然正确;客户端同步同样正交(sendBlockUpdated只发被写格);BE.pos=final+immutable+chunk map键,移动BE=重建对象,capability注入点=BE构造gatherCapabilities(IForgeBlockEntity extends ICapabilitySerializable);BE传送建议v1排除。待max拍板:读翻译层(Level vs LevelChunk)、写覆盖面(仅setBlock vs 全家桶)、BE分期。渲染编译循环618/629同格流体+方块双渲
tag: 万能闸门, 架构决策, Minecraft, mixin, 可行性审查
<!-- END:029 -->
<!-- ID:030 -->
td修复案上游情报(2026-11-07):主仓xandergos/terrain-diffusion-mc代码冻结于2026-05-21(develop),release停在5-13的2.3.0-preview。PR#172官方修洞穴灌水(density二值化)合入develop但从未发布,max的jar没吃到。作者活着,精力在SIGGRAPH论文侧(研究仓8-12仍在推)+alt-dev-2分支做1.21.11新版(自述已验证beta candidate:biomes/rivers/优化),1.20.1=弃子版本官方不再碰。issue#255用户luo2006817-byte是趟过雷的战友:1.21.1本地补丁全套(density null branch/default_fluid/cave cheese回归/biome tag修),尸检结论:1.21.1 fluid走seaLevel路径,PR#172二值化修复在其上无效。issue#231证词(1.21.11 Fabric):deep_dark极罕见但存在,lush/basalt极其常见——与1.20.1 Forge实锤(possibleBiomes无deep_dark)冲突,跨版本漂移或声明表与实际返回不一致,待源码验证。max已排除bigglobe主世界路线:bigglobe全自研+自家数据包,兼容缺口=整个模组生态,bigglobe作者亲测"模组数据包转换器"路线并放弃(权威死亡证明);max现行架构=主世界/下界td(vanilla管线)+末地bigglobe(内容少),已知代价=龙之研究龙岛丢失
tag: td情报, terrain-diffusion-mc, 上游状态
<!-- END:030 -->
<!-- ID:031 -->
td修复案技术档案(2026-11-07,配套报告D:\Documents\my\日常\td修复案-分析报告-2026-11-07.md):架构三层=AI(2D栅格)→BiomeClassifier(纯Java规则引擎,非AI!)→vanilla管线。缺口:G1 possibleBiomes无deep_dark(远古城第一关被拒)G2 findBiomeHorizontal/findClosestBiome3d直接return null(/locate死)G3 sparse三群系缺is_overworld标签 G4 density null分支返回-y→未解码tile变0~63海(我的推断,#133"all terrain submerged"原文支持;与luo的seaLevel符号论竞争,PR#172移植后实测裁决)G5 carver隧道在biome JSON(在岗)但cheese/spaghetti/noodle噪声洞穴被final_density替换没了 G6 aquifers off全海平面流体 G7 td覆盖vanilla grove(温度2.0干热林,不修) G8解码缓存不落盘#248(不修,VS2刀缓解)。修复设计:A刀mixin BiomeSource(y<阈值→2D区域噪声选deep_dark/lush/dripstone+possibleBiomes注入+VS2防御刀+可选findBiomeHorizontal粗实现)+DensityFunction null分支-y→1.0(PR#172六行移植);B刀纯数据=is_overworld标签合并(Forge自动union)+新noise_settings(router从vanilla overworld全量抄,final_density=min(td密度,vanilla洞穴部分),aquifers开)+新world_preset(td注册表项公开可组合),交付默认preset路线;C刀MPL-2.0发布。不确定:U1两论竞争U2 aquifer×柱状密度交互U3远古城biome检查采样y(若表面采样柱状路由够不着)U4 beard_thin×高度域1968 U5 1.20.1/1.21.1流体路径同构性U6注入时序(低风险)。工时A3-5h/B2-4h/C1-2h,日历最好2天典型3-5天最坏1-2周
tag: td情报, terrain-diffusion-mc, bug根因，Minecraft, mixin
<!-- END:031 -->
<!-- ID:032 -->
(2026-11-07实勘)max家网络:maven.neoforged.net被SNI阻断(GFW级):本地DNS污染(每次解析返回随机假IP),DoH真身在cdn77(89.222.116.12/103.228.130.61),但真IP+正确SNI仍TLS握手RST→改hosts无效。无本地代理;LAN代理10.24.136.70:2080仅注册表残留,TCP死。可达:maven.minecraftforge.net直连OK,BMCLAPI的/maven/映forge不映neoforged(404),腾讯mirrors(gradle发行版OK),doh.pub与223.5.5.5的DoH可用。结论:neoforged系构建必须:等代理/找镜像/预填本地缓存。exec通道持管理员权限。
[2026-12-07 01:26 复测]阻断持续有效:真IP 89.222.116.12 curl --resolve 仍吃 RST(35),103.228.130.61超时(28),Central与maven.minecraftforge.net可达但无neoforged工件(404)。新发现:阿里DoH(dns.alidns.com)应答给Meta段假IP 199.96.63.75——阿里DoH应答不再可信,doh.pub仍给真IP。恢复构建三板斧不变:开代理/镜像(大概率无)/预填缓存+init脚本注入。
tag: Minecraft, 网络环境, DNS污染, maven.neoforged, neoforged, 构建坑
<!-- END:032 -->
<!-- ID:033 -->
PowerShell三大坑之三(与引号插值/静默null并列):foreach语句块(非管道对象)不能直接接"|"管道,报ParserError"An empty pipe element is not allowed",且解析期死亡=整个脚本报废,前面代码也不执行。防御:循环内收集到List/数组变量,循环后"$out | Select-Object"分两步。2026-11-07实证(MDG源码考古块阵亡,浪费一轮)。判读技巧:回执只有ParserError无任何输出=全脚本未运行,不是部分执行。
tag: PowerShell, exec指令, 坑
<!-- END:033 -->
<!-- ID:034 -->
(2026-11-07)墙内拉取被SNI阻断的GitHub生态maven仓(如maven.neoforged.net)的CI-fork旁路技法:①gh repo fork <owner>/<repo>②PUT repos/<me>/<repo>/actions/permissions body={"enabled":true,"allowed_actions":"all"}启用fork的Actions③gh api repos/<me>/<repo>/git/refs POST建branch指向目标commit(版本=tag+distance公式,如1.0.13=tag1.0后第13commit,可用compare API数出)④branch名以feature/**开头自动触发build-prs.yml(push触发),或workflow_dispatch兜底⑤run完成后GET .../actions/artifacts,下载maven-publish artifact(zip=完整maven仓结构含.module/.pom/jar/校验和,走api.github.com,墙内可达)⑥解压成file://本地仓+init-script(-I,projectsLoaded/allprojects/afterEvaluate)注入gradle:摘除死端点仓+尾挂本地镜像,版本用-P对齐。gh api喂body用[IO.File]::WriteAllText无BOM json+--input文件。此法可复用于任何"上游maven被墙但源码在GitHub且CI有publish动作"的场景。
tag: 构建坑，网络环境，gh-cli，CI旁路，技巧
<!-- END:034 -->
<!-- ID:035 -->
[2026-11-09 夜] td案 γ壳版已部署: terrain-diffusion-mc-forge-1.20.1-2.3.0-windows.jar 8,167,740B 现役TEST实例(mods\), 回滚锚 .bak-caveshell; 三 commit: 76c364c 洞穴壳+手术(surface_cave豁出lift+mountain chance30→15) / 4b65be6 modrinth钉版本 / 案卷commit(含日期勘误,哈希以git log为准); 实例 carver_altitudes.json 已备份 D:\temp\carver_altitudes.json.bak-20261110 并删除, 首启动以新种子重播种(应含 excluded:[minecraft:canyon, bettercaves:surface_cave] + shellExempt:[minecraft:canyon])。**构建配方(两次救命,勿丢)**: 环境四件套 TD_MIRROR=1 + GRADLE_USER_HOME=F:\MOVED\.gradle + JAVA_HOME=E:\Java\Zulu\zulu-17 + TEMP/TMP=D:\temp, 任务名 buildForgeWindows; TD_MIRROR 激活 init.d\td-mirror.init.gradle(C盘活动home与F盘旧home双份同MD5): 摘 maven.neoforged.net 死仓 + 头插 D:\temp\td-maven 本地仓(NFRT 1.0.13 + minecraft-dependencies 1.20.1 全套22文件)。不设 TD_MIRROR → neoform-runtime 解析 404(maven.neoforged.net = GFW级SNI阻断, 见记忆032)。yungs 坐标已钉版本可离线。**教训: 开工先检索长期记忆/案卷**——11-09夜白绕12回合网络侦查, 配方一直躺在记忆035里。[2026-11-10 更新] push 悬案销: github 直连已恢复, 07:02 push 成功(b536576); 输出 7d004d9..b536576 = 仅推新 commit, 此前 pending 的 9 commit 已在远端(何时推上未观察到,某次网络窗口已成功), commit 债清零。BC密度已落地(cave_spawn_chance 100→70, 见记忆042), 该悬案销。GOAL-PLAN 日期勘误维持已 amend。
tag: td情报, terrain-diffusion-mc, 构建坑, 网络环境, 当前任务
<!-- END:035 -->
<!-- ID:036 -->
HF (huggingface.co) 网络坑 (2026-11-07 td案实证): Java 报 PKIX path building failed + curl schannel 报 CRYPT_E_NO_REVOCATION_CHECK = 证书吊销检查通道 (OCSP/CRL) 被墙, 证书本身是真的 (curl --ssl-no-revoke 直连 200, Zulu cacerts 168 条根全在). 解法: hf-mirror.com 完全可达 (API+resolve 通道全 200, 307 重定向正常), 替换 URL 即通. 注意与 maven.neoforged.net 的 SNI 阻断 (连 curl 都死) 是两种不同性质的墙, 诊断时先分清: 吊销检查死=证书真+握手半途死; SNI 死=连接层死.
tag: hf-mirror, 坑, 网络环境, API坑
<!-- END:036 -->
<!-- ID:037 -->
PokerAgent 长跑技巧 (2026-11-07 实证): agent 框架在 exec 指令结束时会屠杀全部后台进程 (Start-Process -PassThru 的进程 90s 内被杀). 解法: schtasks /create /f /tn 名字 /tr bat路径 /sc once /st 23:59 + schtasks /run /tn 名字 立即触发, 计划任务父进程是系统服务, agent 屠刀够不着, 构建跑满 4m59s 实证. 判据: bat 尾部 echo %ERRORLEVEL% > 完成标记文件, 轮询 Get-Process + 日志尾部. 另: bat 内 set 环境变量不穿透 (需在 bat 内写死), init.d + 环境变量对 schtasks 触发的构建同样生效.
tag: 构建坑, 技巧, schtasks, PokerAgent
<!-- END:037 -->
<!-- ID:038 -->
2026-11-07 09:25 td案构建大捷: terrain-diffusion-mc-forge-1.20.1-2.3.0-windows.jar (7.78MB) BUILD SUCCESSFUL exit0, 产物@versions\1.20.1\forge\build\libs, 验尸全绿. 三墙三对策: ①maven.neoforged.net SNI死→init.d F:\MOVED\.gradle\init.d\td-mirror.init.gradle (TD_MIRROR env闸门,不设零副作用) + TDMirror=D:\temp\td-maven (重版本化NFRT1.0.13+GMD CI生成minecraft-dependencies:1.20.1) ②HF吊销检查通道死(证书真)→hf-mirror替换multiloader-loader.gradle L69+L88,备份D:\temp\td-mll-backup.gradle ③PokerAgent屠后台进程→schtasks tdbuild20261107脱离进程树. 构建配方=D:\temp\td-build-run.bat(TD_MIRROR=1+GRADLE_USER_HOME=F:\MOVED\.gradle+JAVA_HOME=E:\Java\Zulu\zulu-17+TEMP/TMP=D:\temp,cd versions\1.20.1跑根gradlew buildForgeWindows),日志D:\temp\td-b-out/err.log,标记td-b-exit.txt(0=成功). 剩余: 实测8项(远古城市/locate biome等)+locate修复+PR回馈. git未commit(等max过目).
tag: td情报, terrain-diffusion-mc, 构建坑, 网络环境
<!-- END:038 -->
<!-- ID:039 -->
HF(huggingface.co)网络坑实证(2026-11-07 td案): Java报PKIX path building failed + curl schannel报CRYPT_E_NO_REVOCATION_CHECK = 证书吊销检查通道(OCSP/CRL)被墙,证书本身是真的(curl --ssl-no-revoke直连200,Zulu cacerts 168条根全在). 解法=hf-mirror.com完全可达(API+resolve全200,307重定向正常),URL替换即通. 与maven.neoforged.net的SNI阻断(curl都死)是两种性质的墙,诊断先分清: 吊销检查死=握手半途死+证书真; SNI死=连接层全死.
tag: hf-mirror, 坑, 网络环境, API坑
<!-- END:039 -->
<!-- ID:040 -->
PokerAgent长跑技巧(2026-11-07实证): agent框架在exec指令结束时屠杀全部后台进程(Start-Process -PassThru的子进程90s内被杀,连同java进程). 解法: schtasks /create /f /tn 名字 /tr "bat路径" /sc once /st 23:59, 再 schtasks /run /tn 名字 立即触发. 计划任务父进程=系统服务,agent屠刀够不着,构建跑满4m59s实证. 判据: bat尾部 echo %ERRORLEVEL% > 完成标记文件,轮询Get-Process+日志尾部. env变量要在bat内写死(set不穿透),init.d+bat内set对schtasks触发的构建同样生效.
tag: PokerAgent, 技巧, schtasks, 构建坑
<!-- END:040 -->
<!-- ID:041 -->
TD fork 测试实例: E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10 (1.20.1 + Forge 47.4.10, 生产 jar 实测用实例, 2026-11-08 起用于 td 案实测)。关键路径: ①实例配置 = gameDir\config\terrain-diffusion-mc\terrain-diffusion-mc.properties (注意: 同名子目录里套同名文件, 不是 config 下直接放——搜两轮才找到的坑) ②磁盘缓存 = gameDir\terrain-diffusion-cache\{hydrology,coarse-drainage}\ ③mods 跑 lmaxs fork jar。gameDir 即版本文件夹本身(PCL 启动参数实锤)。
tag: 测试环境, Minecraft
<!-- END:041 -->
<!-- ID:042 -->
TD洞穴体系关键结构(2026-11-08):mod jar-in-jar捆YUNG's Better Caves 2.0.6(默认开,properties键caves.bundled_cave_mod);caves.noise_caves=auto语义=BC在场且启用→mod自己的噪声洞穴(cave_density.json整套)关闭→BC在场时cave_density是死配置,改它无效。max最终决策:不关BC,走BC实例层调参(零mod侵入);max实测:BC摘除(bundled_cave_mod=false)机器能跑不崩。noise_settings: min_y=-64,height=2032,dimension_type min_y=-64/height=800(不一致但能跑),sea_level 63,aquifers_enabled=true,bedrock_floor渐变-60/-55。实例config在versions\TEST 1.20.1-Forge_47.4.10\config\隔离(PCL实例)。[2026-11-10 结案补充] BC形态实锤: 捆在TD主jar的META-INF/jarjar/yungs-better-caves-1.20.1-Forge-2.0.6.jar 405KB(+yungs-api 370KB+onnxruntime 6.8MB)。**坑: META-INF/jarjar/ 是Forge的jarJar路径, META-INF/jars/ 是Fabric的——grep错路径必扑空,踩了三轮**。BC主配置=jar内data-driven JSON(data/bettercaves/worldgen/configured_carver/better_cave.json),实例config\bettercaves\只放liquidregions等附加选项,主配置不落盘;覆盖法=OpenLoader数据包(实例已有OEIBF先例)。密度杠杆定案: cave_spawn_chance(区域级洞穴生成率,默认100.0=每区域必出洞="任意处5x5竖井必遇洞"根因)是唯一干净旋钮——BC主carver概率已1.0,TD密度补偿(×3.34封顶)对它无效,vanilla probability字段是死旋钮。落地: config\openloader\data\z-bc-cave-density\包,100→70(-30%),仅新世界生效; cavern(23)与surface_cave(0.15→被TD补偿至0.5)未动。BC经biome_modifier(add_carvers/remove_carvers)挂is_overworld全群系,carver重建走BetterCavesWorldCarverConfig codec,datapack覆盖应生效,BCConfigForge运行时覆盖风险低。
tag: td情报, terrain-diffusion-mc, Minecraft, bug根因, 坑
<!-- END:042 -->
<!-- ID:043 -->
[2026-11-08] terrain-diffusion-mc 四案判词浓缩(全案详见fork仓库GOAL-PLAN.md及C3/C4 commit):
①World Scale=30/scale米/格线性(native_resolution=30,模型包world_pipeline_config.json自述实锤)。勘误2026-12-06(原判词两处误,经D10全案调查推翻): (a)"MAX_SCALE=6→5m/格是分辨率地板"不成立——6是人为上限非结构墙: clampScale全仓15处调用全是纯算术,无一处逻辑在7/8档会坏; dimension_type高度s1..s5=464/800/1136/1472/1808严格按ceil16(127+333.33×档位)线性(每档+336),而s6按公式应2128实际2032压平96格=上游刻意收手,三版本一致; (b)"1m/格需换1m分辨率的模型,全球公开DEM天花板SRTM=30m原料不存在"混淆了生成式模型与真实DEM导入: scale是上采样系数,scale=30即1m/格尺寸,生成式模型无需真实DEM原料,SRTM推理链不适用于尺寸放大; 但水平精度恒30m/px双线性插值,故只有"细节1:1"才需换更高分辨率模型,"尺寸1:1"只需改档位+世界高度。详见GOAL-PLAN D10案卷及同日判词条目。
②江河(勘误2026-11-09,原判词两处误): 河宽三层漏斗:幂律wanted(radiusPixels L1183)→绝对墙min(MAX_CHANNEL_RADIUS_PX=16半径,全宽封顶32格,原判词"封顶16px=16格"语义笔误)→confinement min(wanted,0.36×谷底px); accumulation=localRunoff×cellAreaKm2(L2226,传入pixelSizeM)面积补偿→流量为物理量与scale无关(原判词此半句正确);但confinement按格计→scale1(30m/格)全宽~24格=720m(confinement墙≈12px半径先拦),scale6(5m/格)16墙生效全宽32格=160m→格数24→32不恒定,物理米宽反缩4.5倍,scale红利为负非零;泰晤士级万km²盆flow≈1e4 wanted≈60-64px被墙砍转深度;大江存在(vanilla大河3倍宽)但需万km²盆地+宽谷平原,山地confinement(谷底=两侧升高<18m)压窄成溪;湖浅<15m+小<0.135km²+无补给=puddle删除;cherry_grove三重门(气候窗+cherryNoise>0.15+rarity10 RARE)极稀有,locate找不到=半径内无样本,均非bug;实测建议:看大江用scale1+宽谷(720m级),scale6下大江封顶160m。
③onnx-cache泄漏:缓存文件名=name-ORT版本标签-模型hash(OnnxModel L270),unknown=getImplementationVersion()返null回退,unspecified=manifest字面量;旧ORT版本条目永不清,每换捆绑ORT版本+~1.08GB;换mod jar不触发(key不含mod版本)。测试实例(E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10):现役=unknown系(06-13),unspecified系1.08GB化石零风险可删;地形盘缓存terrain-diffusion-cache 7.69GB全可再生。
④实测路:游戏内/td-explore开web地图(端口19801)俯瞰河网,是江河案唯一游戏侧验证手段。
tag: terrain-diffusion-mc，td情报，坑
<!-- END:043 -->
<!-- ID:044 -->
[2026-11-09] td fork配置架构决策:carver_altitudes.json改为播种式(source of truth模式)——首运行把默认规则落盘成用户可编辑文件,之后只读文件,内置常量仅种子+坏文件内存兜底;坏文件绝不覆盖(保留用户手改,响亮报错)。max明确偏好:反运行时硬编码/反merge式"内置+文件合并",配置必须落盘可见可改,用户删行=功能关(后果自负)。旧BUILT_IN表+BUILT_IN_EXCLUDED+applyOverrides merge语义已删。语义变更:文件缺bettercaves条目=BC不被lift。通用教训:给max做任何"默认配置"一律走落盘播种,不走代码内常量参与运行时。此前判词:vanilla canyon被reach_summits+density_compensation误伤(p0.01→0.125~0.34,y顶拉穿天窗),豁免minecraft:canyon为种子默认。
tag: td情报, terrain-diffusion-mc, 架构决策, 用户偏好
<!-- END:044 -->
<!-- ID:045 -->
TD fork 构建配方·终版 (2026-11-10实证, 12-05/12-11补充, 12-23 v40终裁): 任务 buildForgeWindows 必须在 versions\1.20.1 上下文跑, 两种等效姿势: ①Set-Location versions\1.20.1 后 gradlew.bat ②任意位置 gradlew.bat -p versions\1.20.1 (wrapper 用 fork 根那份); 产物 versions\1.20.1\forge\build\libs\。settings.gradle 按任务名智能 include: 任务名含 forge/fabric 字样只 include 对应 loader(跳过 Fabric Loom 加速), 含 build/assemble 等全量词才双 loader。改公共代码只改 fork 根 common/ (terrainDiffusionSyncCommonMainJavaOverlay 同步进 1.20.1 树)。
[2026-12-23 v40 终裁] 三路线判决:
(A) 在线全量: TD_MIRROR=1 + GRADLE_USER_HOME=F:\MOVED\.gradle + JAVA_HOME=E:\Java\Zulu\zulu-17 + TEMP=TMP=D:\temp — 12-23夜撞墙: maven 域 DNS 抽风(forge maven UnknownHostException, 记忆112) 且 F:\MOVED home 缓存旧需联网补; TD_MIRROR 防的是 neoforged SNI 死墙(在线时必须)。
(B) 离线默认home(当前最优): 不设 GRADLE_USER_HOME 不设 TD_MIRROR + JAVA_HOME + TEMP/TMP + --offline — 12-23 23:08 实证绿(4m25s)。默认 home C:\Users\LLL95\.gradle 缓存全(mcp_config-1.20.1.zip 在 caches\forge_gradle\maven_downloader\, 12-23凌晨 v39 在线构建 8m47s 已把网络依赖全填入默认 home)。前提: 无新依赖(纯 Java 改动); 有新依赖 → offline 失败回路线 A。
(C) 假命令(作废勿抄): 根 gradlew + :versions:1.20.1:build — build-v39.py 里这条从未跑通(根 settings.gradle 9 行无 include, :versions 永远 not found); v39 jar 实际由 A 类配方产出。教训: 抄旧脚本命令前先验证其真实性, 以 jar 时间戳+日志对账, "文件里写着" 不等于 "跑通过"。
战术(记忆112): DNS 抽风时 DoH(doh.pub) 拿真IP → hosts 预填 → 构建过, forge maven 挂 Cloudflare 吃 hosts; 平时构建 up-to-date 不碰网, 改源码强制重跑才真解析依赖(记035/088) — "平时能过"不等于"网络健康"。
tag: 构建坑, terrain-diffusion-mc, buildForgeWindows, gradle
<!-- END:045 -->
<!-- ID:046 -->
TD 种子架构 (2026-11-10 D5-U4 实测二次反转后修正): 管线随机源全链条吃 seed (coarse L195 seed / L211 seed+1, latent seed+5819/5820, decoder seed+5819, 均为管线seed+用途偏移, 接线本身健康)。**2026-11-10 04:1x max 实测: codec 修复后存读不崩 (codec 案结案), 但新世界地形+出生点与旧世界全同 → "level.dat 写残致 seed 复用/两案合并"结论被实测推翻, 种子案独立重开**。铁证: 地形+spawn 全同 = pipeline 眼中 seed 恒定。分水岭 = max 对两个世界各输 /seed 对报 (seed 同=创建侧, seed 异=传递链断)。新嫌疑: ①两世界 seed 本就相同 ②pipeline 构造时 seed 来源 (biome source ctor?) ③init/setSeed 触发时机晚于地形/spawn 计算 ④静态单例不随世界重建 ⑤config 固定 seed 项。**新雷: fork 根下 common/ 与 versions\1.20.1\common/ 双源码副本, 构建用后者, D5-U1/U2 侦查读的是前者, 同步性 D5-U4 hash 钉死中**。磁盘缓存 TileKey 含 seed 无污染 (此结论不受影响)。
tag: td情报, terrain-diffusion-mc, 种子
<!-- END:046 -->
<!-- ID:047 -->
TD 数据包损坏案根因 (2026-11-10, 机制约 70% 把握): 保存时 PrimaryLevelData 报 "Unknown registry element in biome_source" → WorldGenSettings 编码失败 → level.dat 写残 (seed 陪葬) → 重进读档炸, 新建世界正常。机制: biome_source 注册表按对象身份存 codec, 保存时拿实例 codec() 反查 ID, 而 MapCodec.codec() 每次调用返回新包装实例 → 注册实例与反查实例身份不等 → 反查失败。new TerrainDiffusionBiomeSource 全仓零命中, "运行时 new" 假说已排除。修复 = CODEC 单例化 (static final, 注册与 codec() 返回同一对象), 三行改动; 若无效, 下一嫌疑 = RegistryOps 上下文错配。上游原版即有 (归档 log 2026-11-07-2 起 11 处实锤)。附赠修复: 存档可重进, level.dat 可存 seed (77-85 九世界空 seed 即此案所致)。
tag: td情报, terrain-diffusion-mc, bug根因, 数据包损坏
<!-- END:047 -->
<!-- ID:048 -->
DH 加速 LOD 生成评估结论 (2026-11-10, 报告 D:\Documents\my\日常\DH加速LOD生成-可行性评估-2026-11-10.md): 可行。官方入口=DhApi.worldGenOverrides.registerWorldGeneratorOverride; 推荐路线=IDhApiWorldGenerator.generateLod+setApiDataPointColumn (非 chunk 抽象类); 数据点=DhApiTerrainDataPoint.create(detailLevel,blockLight,skyLight,bottomY,topY,blockStateWrapper,biomeWrapper); 尺度=TD 30m/px×scale2=60m/px vs DH detail6=64blocks/列, 插值吸收。最大风险=wrapper 实例获取无公开工厂(兜底: 反射 core BlockStateWrapper 工厂钉死 2.3.2-b / DhApiBlockStateWrapperCreatedEvent 拦截); 次风险=DH 2.3.2-b beta API 易变→compileOnly 软依赖+在场检测注册(TerraBlenderSurfaceCompat 先例)。联机拓扑=DH 生成在客户端, 模型 2GB 在服务端→单机先行联机二期。工时典型 2-4 天最坏 1 周。模块边界: TdLodTranslator 纯翻译/TdDhGenerator 壳/DhCompat 注册/配置落盘播种。待 max 决策: 做不做/范围/依赖策略。
tag: td情报, terrain-diffusion-mc, 可行性审查, DH
<!-- END:048 -->
<!-- ID:049 -->
[2026-11-10] Windows loader 模块身份=基名(非路径): 进程内已有同名DLL时, LoadLibrary/System.load 传任意绝对路径都只会返回已加载的那个模块。"预载System32新版VC++再加载目标DLL"这类实验天然作废——JDK bin里捆绑的VC++运行时(如Zulu17的14.29)在JVM启动时就随JVM的DLL入进程, 之后无法替换。实战: ORT-DML 1.26 的 onnxruntime.dll 在 Zulu17 下 System.load 报1114(初始化例程失败), 同一DLL文件 python(无捆绑CRT走System32 14.51)加载成功; Zulu17 preload System32 CRT 后依旧1114(preload拿回的是旧模块)。调试这类问题的正解=换不同JVM做矩阵测试, 而非进程内 preload。CRT遮蔽链(Zulu17 bin 14.29 → 静默遮蔽 System32 14.51)为当时主嫌, 矩阵验证中。
tag: 坑, Windows, DLL, terrain-diffusion-mc, bug根因
<!-- END:049 -->
<!-- ID:050 -->
[2026-11-10] ORT-DML 1.26 (onnxruntime.dll FileVersion 1.26.0) 在 Windows 各 JVM 下 System.load 报 1114 的实证矩阵: JDK bin 捆绑 VC++ CRT ≥14.40 → PASS (zulu214219=21.0.7, zulu-25, VSCode redhat JRE25); bin 捆绑 14.29/14.31 → UnsatisfiedLinkError 1114 初始化例程失败 (zulu-17=17.0.12, Oracle jdk-21=21.0.2, zulu21=21.0.4)。机制=应用目录(java.home\bin)在 DLL 搜索序第一位, 旧 CRT 遮蔽 System32 的 14.51; 注: 缺入口理论上应报 126/127 而实测 1114, 精确机制未深究, 版本相关性为实证结论。max 的游戏(PCL)实际用 E:\Java\zulu214219 (latest.log "java version 21.0.7 by Azul Systems") 所以从没炸过。**mod 兼容性影响: terrain-diffusion-mc 用户用捆绑旧 CRT 的 JDK 启动会直接 UnsatisfiedLinkError 1114, 建议写进 README 系统要求 + 崩溃时的友好提示**。另发现: E:\Java\jdk-17.0.14.7-hotspot 疑似 32 位安装(加载 64 位 DLL 报 "Can't load AMD 64-bit .dll on a IA 32-bit platform")。调试正解=换 JVM 矩阵测试, 进程内 preload System32 CRT 无效(模块身份=基名, 见记忆 049)。
tag: 坑, Windows, DLL, terrain-diffusion-mc, bug根因, JVM, mod兼容
<!-- END:050 -->
<!-- ID:051 -->
2026-11-11 td案取证教训(通用):①Minecraft轮转log时间戳格式为"日+月"(如11-08=0811月2026,11-10=1011月2026),跨多日扫描时禁止硬编码日期前缀,必须按目标日动态生成,否则静默0命中还误判"日志已轮转丢失";②mod的"Persisted ... to <路径>"日志行尾部含完整缓存路径(含seed-hex分目录),截断显示会永久遮蔽关键键值,涉路径行Cap用200+;③javap输出为2空格缩进,自写方法解析器勿按4空格匹配;④gradle缓存里vanilla反编译源不存在.java散文件,运行时版本jar(versions\<ver>\<ver>.jar)可直接javap取证Forge补丁后的真实字节码。
tag: 坑, 日志分析, terrain-diffusion-mc
<!-- END:051 -->
<!-- ID:052 -->
td案结案卷(2026-11-12):TD(Terrain Diffusion mod)种子丢失bug根因=LocalTerrainProvider双实例竞速。init(static synchronized类锁,LevelEvent.Load时刻,持真种子)与getInstance(独立INIT_LOCK,首批coarse调用者,Load+0.03~0.75s)各持一把锁互不互斥,两边都是查INSTANCE空→重量级构造器→无条件赋值;两线程并行构建LTP,后完成者覆盖先完成者:getInstance后写=0L覆盖live种子=新世界整场seed-0(指纹=加载飞快+spawn固定(-5120,69,5120)+24x24扩张);init后写=好场(else分支setSeed自愈+双批次指纹);重进必好(INSTANCE已在,else-if setSeed)。修复=getInstance锁改LocalTerrainProvider.class与init互斥(INSTANCE volatile,DCL安全),可回馈上游。九场铁证:坏场w83,w84,w85,(86),(90)全单批次;好首建w77,(87),(91)全双批次。seed hex:(86)坏c80ac7a0678ee9a0/(90)坏539eb6874ef9c574/(91)好8e9f8c97872ce0a0/(92)好6f27a29b076e1160/(87)好937c0cf8d4dc9ad8/(88)好8791516634639969/(89)好27106f412749fe46。悬案:重进会话coarse37+uncached54(DH LOD候选);(83)(84)(85)=codec测试世界全seed-0;codecfix=f58966e正常。环境:fork=D:\Documents\mcmod\LMaxs Terrain Diffusion fork;构建D:\temp\td-build-run.bat(TD_MIRROR=1);测试实例E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10;probe=同实例mods\tdseedprobe-1.0.0.jar(源码D:\Documents\mcmod\td-seed-probe);部署jar=mods\terrain-diffusion-mc-forge-1.20.1-2.3.0-windows.jar。PokerAgent教训(2026-11-12):多行消息可能被通道剥换行→多行脚本压成单行注释空跑(回执=已执行无输出);单行exec内联会吃空格;remember/memory内联已弃用必须code块;稳妥姿势=exec单code块多行+消息短。
tag: bug根因, Minecraft, td情报, terrain-diffusion-mc
<!-- END:052 -->
<!-- ID:053 -->
[2026-11-12 03:35] td种子竞速案封卷。修复=cf6d44f(LocalTerrainProvider: getInstance与init统一类锁,INIT_LOCK字段删除),已部署TEST实例,备份D:\temp\td-jar-backup\pre-seedfix-1112-022114.jar。终审证据:max冷启动连建6新世界,6/6好:每场ServerStarted行chainSeed=levelGetSeed=instanceSeed=seed四值全等,零0值;W1 AboutToStart时INSTANCE=null(旧竞态窗口安全通过,getInstance排队进门见活实例);W2-6 AboutToStart时instanceSeed=旧值→ServerStarted收敛(init else分支setSeed自愈实锤);六场均~2分钟冷算(修复前坏场秒进)。两条交错支路(实例未建/实例旧种子)均被实测覆盖。修复前首建坏率62.5%,未修复6连好概率≈0.28%。probe=tdseedprobe-1.0.0.jar(源码D:\Documents\mcmod\td-seed-probe)。后续:上游PR待max点头。
tag: terrain-diffusion-mc, td情报, bug根因，种子
<!-- END:053 -->
<!-- ID:054 -->
2026-11-14 td深度案收线: max裁决"-128合理,收工"——原目标"洞穴不捅基岩/墙不可感知"闭环;设计哲学(max原话):"基岩是墙但正常游玩不应感知墙"。better_caves bottom_y维持-63(-127灌洞否决,深部内容全部延后)。延后backlog(重启时用): ①下界岩(基岩层附近少量)+岩浆河置新底 ②矿石边角:gold_lower成-64~-48悬空薄片(唯一遗留) ③洞带是否下扩bottom_y ④OEIBF包识别。世界生成链实锤: td零carver数据,carver实现内嵌td jar(bettercaves jar不在mods);OpenLoader包z-bc-cave-density喂better_cave.json(bottom_y=-63×2区域,top_y=80);td经NoiseBasedChunkGeneratorMixin@Redirect getCarvers→ScaledCarvers抬升外来carver。vanilla矿石锚点(1.20.1版本jar实测)劈两半: 跟随组above_bottom自动灌新深部=diamond/buried/large(-80~80→裁剪后-128~-48),redstone(底~15),redstone_lower(-32~32→裁剪后-128~-96),iron_small(底~72),lapis_buried(底~64);留守组absolute不动=gold(-64~32),gold_lower(-64~-48悬浮),lapis(-32~32),iron_middle(-24~56),copper(-16~112),emerald(-16~480)。深板岩矿变体由ore_feature自带deepslate target自动处理。未实锤: td biome→vanilla矿引用链(fork resources无biome目录,biome json疑在jar内或代码生成)。TEST实例jar已打-128补丁,备份D:\temp\td-jar-backup\pre-depthfix-1113-175954.jar,回退=回拷mods;fork三版本同步(1.20.1+1.21.1+1.21.11,Δ=64+基岩锚above_bottom化+ScaledCarvers L373注释)待max裁决。
[2026-11-14 03:55修正,MD5+max证词] ①上述"TEST实例jar已打-128补丁"不成立: 063② MD5实证,11-14 02:59部署时刻 mods 活跃jar≡pre-depthfix备份→-128补丁当时不在mods;max表态不追究去向,事项封口。②"fork三版本同步待裁决"已由056作废(深度案全撤销,fork源码从未改)。③本条延后backlog(下界岩/岩浆新底/gold_lower/洞带下扩)随-128撤销作废,仅历史档;岩浆河唯一存活分支=地底河案water_region_spawn_chance调法(见058/064)。④当前世界生成态(液面-46/河床-52/密度100)以056/058/064为准。
tag: td情报, terrain-diffusion-mc, 矿石锚点, 深度案, 延后清单
<!-- END:054 -->
<!-- ID:055 -->
2026-11-14 洞穴带侦察收口:better_cave.json结构=2隧道(bottom_y=-63,top_y=80,y_compression 5.0/2.2)+2大空腔(-63..-18无底is_floored=false,-63..-28有底,cavern_spawn 23/region)+misc.replaceable=#minecraft:overworld_carver_replaceables。深度案原始病灶实锤:bottom_y=-63语义=旧底-64上方1格,旧基岩带-64..-55→洞带下沿9格嵌在基岩带内,carver啃不动基岩(不在replaceable标签)→洞底暴露基岩墙=当年"河贴基岩"根因。手术后基岩-124..-119,洞底-63悬空56格,"洞穴不碰基岩"当前已成立零改动达标。max指令"bottom_y高点"读作下扩灌新深部留缓冲,候选-110/-103/-96(缓冲9/16/24),倾向只动隧道L9/L32两处,cavern留-63;td properties L158实锤noise型carver自适应band。未实锤:旧世界地底河水源(aquifer vs BC自带液态逻辑)。bettercaves实现疑td捆绑注册(jar内路径无bettercaves字样,mods无其jar,但type=bettercaves:better_cave活体生效)。
tag: td情报，terrain-diffusion-mc，深度案，洞穴，bug根因
<!-- END:055 -->
<!-- ID:056 -->
2026-11-14终改:深度案全撤销——max明令"把-128改回去",TEST mods内td jar已回拷为原版(D:\temp\td-jar-backup\pre-depthfix-1113-175954.jar,MD5校验一致),-128补丁版归档同目录terrain-diffusion-2.3.0-depth128-patched.jar(撤销的撤销可用)。fork源码从未改动,三版本同步议题就此终结。世界终态:原生深度-64,基岩带-55~-64(max口径),洞穴底bottom_y=-48(better_cave.json 4处,原-63嵌基岩带9格=旧"河贴基岩"根因),洞底与墙间6格实心深板岩垫,top_y全部未动。深部白纸backlog(下界岩/岩浆河/gold_lower/洞带下扩)随-128撤销作废,仅剩历史档(054/055)。生效范围仅新区块,旧区块保持-128形状。
tag: td情报，terrain-diffusion-mc，深度案，fork同步
<!-- END:056 -->
<!-- ID:057 -->
2026-11-14沟通教训(修正版,前版"零改动读法优先"已被证伪作废):max的短句裁决按祈使句优先直译。"bottom_y高点,离基岩层远点"=把bottom_y抬高的动作指令,我连续三轮误读(维持-63不动→下扩灌新底抛-110/-103/-96→"描述现状句"),还把错误结论写成教训存档,根因=发明"现状自洽"解释覆盖字面义。新规则:字面像祈使就按祈使执行,与现状冲突也不自行折衷;"把X改回去"=撤销X的补丁回原状;"X完事"才是结案句;拿不准时一句话向max复述指令内容再动手,禁止三轮解读。
tag: 用户偏好，沟通，坑
<!-- END:057 -->
<!-- ID:058 -->
2026-11-14 地底河案结案(侦破+修复双闭环):根因=BC(嵌td jar JiJ内yungs-better-caves-1.20.1-Forge-2.0.6)液体系统Liquid Regions,液面默认-55(基岩顶),旧世界bottom_y-63洞底8格淹水贴墙,新bottom_y高于液面洞全干河消失。液体系统全配置=config\bettercaves\forge-1_20_1\liquidregions.json三钮(独立于carver json/td properties,td不碰):①liquid_altitude水岩共用液面绝对Y零校验②water_region_spawn_chance水区份额%(校验[0,100]fail-soft,岩浆吃补集)③liquid_region_size区域波长(0.001=千格级)。极性实锤:srg_to_official_1.20.1.tsrg f_49990_=WATER f_49991_=LAVA;getLiquidBlockAtPos三态逐列:水<阈值-jitter/岩浆>阈值+jitter/null过渡带~5%水岩隔离。C档已执行且max目视验收通过(11-14凌晨):液面-46+bottom_y-52×4,终态水深6/墙垫2,生效新区块,BC加载零报错。备份链D:\temp\td-jar-backup:liquidregions.json.orig-55.bak+better_cave.json.bottom-48.bak+better_cave.json.bottom-63.bak。岩浆河调法=chance 40→15(未动,等max指示)。后续任务(进行中):把-46/-52固化进td mod分发默认——bottom_y已在z-bc-cave-density数据包(分发友好),液面在config侧需查BC jar内有无内嵌默认json(有→gradle构建时替换JiJ内BC文件;无→mixin/写config/fork BC三选)。测试环境:E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10。
tag: td情报，terrain-diffusion-mc，深度案，地底河，液面，bug根因
<!-- END:058 -->
<!-- ID:059 -->
2026-11-14 Forge模组jar数据包机制(通用事实):模组jar内data/(assets/)目录本身就是自动常驻全局数据包/资源包,无需OpenLoader、无需建世界挂载、无需pack.mcmeta(Forge的ModFilePackResources内置处理,文件夹包才需要mcmeta)。硬门槛:jar必须是合法mod(mods.toml齐全),裸data/ jar扔mods目录会被跳过;壳mod(mods.toml几行+data/,1KB级)是集成包生态标准件;改第三方jar塞data是脏路(更新冲掉+版本链污染),正确姿势=塞自家mod。覆盖优先级:事件注册包(AddPackFindersEvent)>模组包>原版;模组包之间同路径优先级未实测。OpenLoader唯一残值=玩家拖文件夹+热改免重打包,对mod作者零价值。BC jar自带data/bettercaves/worldgen/configured_carver/better_cave.json即此机制实证。
tag: Minecraft, 技巧, td情报, terrain-diffusion-mc
<!-- END:059 -->
<!-- ID:060 -->
max的fork模组版本号规范(2026-11-14,源:备忘录mc模组规范段,路径见记忆003):两段式[原作版本号去点].[我的版本号],例1124.2=emi原作1.1.24+自己.2;原作大版本更新→我的小版本重置回.1;我的段正常三段式1.0.0,用不上可一位(230.1)。td fork 2026-11-14发布=230.1.1.0(原作td2.3.0+自己1.1.0)。fork与原作差异大(重写/新功能占比高/原作长期停更)→可去掉原作段。release tag=版本号。通用jar名:模组名-模组版本号+mc版本+加载器-编译时间戳.jar(例lmaxs-emi-fork-1124.2+1.20.1+forge-20260928235749.jar)。branch=mc版本+加载器(多加载器取mc版本,stonecutter取main)。fork命名LMaxs X fork(保留原作名,继任者不必保留此段)。命名空间com/lmaxrouter优先。新增物品→创造标签页单开一页。更新日志只写增量。主控配置文件一站式(依赖/mods.toml内容链入)。
tag: 用户偏好, 版本号规范, fork规范, mc模组, 备忘录
<!-- END:060 -->
<!-- ID:061 -->
2026-11-14实测:解释正文裸写中文方括号指令标签字样→解析器识别为真标签→后续全部内容被逐行拆成单行指令→回执大量"未知指令",首条是正文后半句,全部被拒执行零副作用。正确姿势:正文提及标签必须转义(反斜杠)或用英文方括号,指令标识符只出现在真正指令位置。症状特征=回执逐行未知指令轰炸。
tag: PokerAgent, 坑, 指令格式
<!-- END:061 -->
<!-- ID:062 -->
2026-11-14: PokerAgent exec 传复杂 PowerShell 脚本偶发 mangling→ParserError。症状:引号串被吞成超大 token、多语句拼行;Parse 期即拒,零执行零副作用,可直接重试。防御:脚本扁平化——不定义 function、不用 for 循环(改直接[0][1]索引)、注释全英文、try 块慎用、长 -like 通配换 -match。当日扁平化重写成功。另:memory 指令 tag 参数必须半角冒号+半角逗号,全角"tag："会报"不支持内联文本"。
tag: PokerAgent，技巧，坑
<!-- END:062 -->
<!-- ID:063 -->
2026-11-14 03:10 地底河案部署前取证终卷(全部实证,修正054):
① LiquidRegions$Settings javap 反汇编: <clinit> DEFAULT=(liquidRegionSize 0.001, waterRegionSpawnChance 40.0, liquidAltitude -55); bipush -55 为 clinit 唯一 bipush(offset 10); 构造器校验: size<=0回0.001, chance∉[0,100]回40.0(fail-soft)。fork mixin 改 DEFAULT.altitude→-46 后,无 json 实例运行时=(0.001,40.0,-46),与 C 档验收终态等价;液面单一真相源=mixin。
② MD5 实证: TEST 实例 mods 活跃 jar(mtime 11-12 02:20) == pre-depthfix 备份(11-13 17:59) = 87467F235392D3DF2550A018B55FCBC0 → -128 深度补丁在 2026-11-14 部署前不在 mods,054 的"TEST实例jar已打-128补丁"不成立于该时刻(去向: 或验证后恢复/或从未部署,待 max 证词)。
③ fork noise_settings(1.20.1): min_y/height 在 noise 子对象内(取顶层必得空值): noise.min_y=-64,height=2032; dimension_type -64/800; fork 从未带 -128(054 的 fork 三版本同步为"待裁决"未执行)。
④ BC 无内嵌 liquidregions 默认 json(纯 class 硬编码),fork 固化液面唯一可行路=mixin(已实现)。
⑤ 洞穴密度: fork 内嵌 pack cave_spawn_chance=100(=upstream),z-bc 包(70)已随 2026-11-14 部署移出实例→运行密度=100 满格。
tag: td情报，terrain-diffusion-mc，地底河，液面，bug根因
<!-- END:063 -->
<!-- ID:064 -->
2026-11-14 03:45 地底河案 z-bc 拆包修正(推翻我基于058的差异预期):
① D:\temp\z-bc-cave-density-removed-20261114-025920 拆包实测: cave_spawn_chance=100(非70!), carver0/1+cavern0/1 bottom_y 全=-52, 其余字段=upstream → z-bc 包内容≡内嵌包, 它是"河床-52包"而非密度包。
② 密度70仅存在于D6时代(commit b536576 记录落地), 地底河案改写z-bc做河床固化时 chance 被 upstream 值(100)覆盖, README"密度降低"句自那时起描述不存在之物。
③ 教训: 058长期记忆里的"z-bc=70"是历史状态非部署实况, 部署前取证必须以实拆为准, 记忆只当线索。
④ 验收(2026-11-14 03:40 max 口头"验收通过"): 值层面零差异(液面-46/河床-52/密度100/岩浆河40/深度-64全部同值换来源), 结构差异=固化进jar+json可选+fail-loud+显示名。实例扫描: openloader空/saves无better_cave.json副本/config bettercaves仅.bak → BC参数唯一来源=内嵌包。
⑤ 待max三决策: A README密度句删or折70 B岩浆河chance 40→15 C -128补丁去向(054待修)。清理候选: z-bc备份/liquidregions.json.bak/六旧jar(5个.bak-*尸体+1个干净2.3.0上游,建议仅留上游)。
tag: td情报，terrain-diffusion-mc，地底河，液面，bug根因
<!-- END:064 -->
<!-- ID:065 -->
2026-11-14 04:40 地底河案B(岩浆河份额)落地: BC water_region_spawn_chance 出厂默认 40→25 (水25%/岩浆75%, max裁决B=25)。实现=mixin 三处常量全改(javap实证40.0全类恰3处: clinit DEFAULT参数1+<init> fail-soft日志参数offset89+回写offset100), "默认值"整体迁移——非法json回退值与新出厂一致,不留两套默认;已有合法json用户零影响(json仍是覆盖面)。旧值40=upstream默认,058时代提过40→15方案,max终裁25。版本230.1.1.0→230.1.2.0(gradle.properties:2真身+build.gradle:230注释示例)。构建绿(schtasks tdbuild20261114b,exit0,~1min,产物lmaxs-terrain-diffusion-fork-230.1.2.0+1.20.1+forge-20261114043413.jar 8173348B),javap验尸3方法/25.0×2/-46×1断言过,toml version对。已部署TEST(mods仅230.1.2.0,旧jar归档mods-swapped-20261114-025920,MD5一致)。commit 4438a9e(4文件38+/4-)。README 30行同步(删失效密度分句+液25%岩浆75%句)。build wart待max: javac无encoding配置,GBK读UTF-8源100条警告(全落注释,零语义,修法JavaCompile统一UTF-8)。游戏仍未跑=运行时检验pending(fail-loud设计)。
tag: td情报，terrain-diffusion-mc，地底河，液面，bug根因
<!-- END:065 -->
<!-- ID:066 -->
2026-11-14 td fork git拓扑实况: origin=https://github.com/LMaxRouterCN/terrain-diffusion-plus.git(max自己的公开fork,push目标), upstream=https://github.com/derekvawdrey/terrain-diffusion-plus(直接上游), xandergos(源头作者)无remote仅历史链路。工作分支=LMax-master(GOAL-PLAN§5曾记branch=1.20.1+forge系备忘录060规范,从未落地,悬而未决)。.agent/(agent记忆目录)被git追踪且已公开在origin远端(2026-11-14确认:9-commit债清零那次push已带案卷commits如f1aeda5),属max知情既定实践;若撤需动历史或前向gitignore。.agent_trash/__external__=2026-11-10 DH评估案detprobe脚本残留(dll_diag.py/tdh_autopsy.py),未追踪无害。
tag: td情报，terrain-diffusion-mc，fork同步
<!-- END:066 -->
<!-- ID:067 -->
2026-11-14 v2 (JOIN-TEST 补证): PokerAgent exec 通道对换行的破坏比初判更深 — 行尾 "-join $crlf" 被吞后数组按 $OFS 空格连成单行 (b7e93bc 僵尸根因, commit 每文件恰 2 insertions 铁证); 且 char-code 构造 CRLF 的诊断输出经通道后仍显示空格连接 (type=String 但无换行), 连 [string][char]13+[string][char]10 拼接都不可全信。可靠写法收敛为一条: 多行内容一律 here-string @'...'@ 模板 ({{TOKEN}} 占位替换缩进/前缀), 写入后必须结构断言 (关键代码行独立成行, 注释标记与代码不得同行) 再 commit。纯字符串数组与 here-string 实证可靠 (D:\temp 清理 82/82, 探针 bat 多行跑通, $pinTpl 修复块全绿)。
tag: PokerAgent，坑，指令格式，技巧
<!-- END:067 -->
<!-- ID:068 -->
2026-11-14 td fork javadoc GBK 警告案结案 (通用构建坑): Gradle 多模块只给 JavaCompile 钉 UTF-8 不够 — Javadoc 任务有独立 encoding (未钉 = 平台默认, 中文 Windows = GBK), javadoc tool 按 GBK 读 UTF-8 源产 unmappable 警告; 即使 javadocJar SKIPPED, :forge:javadoc 任务照样执行照样报警 (在 build 依赖链上)。修法 = tasks.withType(Javadoc).configureEach 三键同钉: options.encoding + options.docEncoding + options.charSet = 'UTF-8' (源读取/HTML 输出/meta charset)。诊断手法: ①init script 探针 taskGraph.whenReady dump 全任务 encoding (--dry-run 只读); ②负对照 = 保留坏状态 --rerun 复现警告计数。落地: b5f722d (conventions + 三版本 4 文件), 负对照 100 条 → 复验 0 条。
tag: 构建坑，gradle，javadoc
<!-- END:068 -->
<!-- ID:069 -->
DH (Distant Horizons) 加速 LOD 生成模组可行性报告路径: D:\Documents\my\日常\DH加速LOD生成-可行性评估-2026-11-10.md (2026-11-10 D6 侦查产出)。结论: 可行, 官方 worldGenOverrides 入口, 典型 2-4 天工作量, 最大风险 = wrapper 获取。2026-11-14 max 拍板开干。备忘录关联槽点: DH 生成的区块没有地表河流和地物只有地形——本模组有机会一并解决。
tag: DH加速, td情报, 可行性报告, mc模组, DistantHorizons
<!-- END:069 -->
<!-- ID:070 -->
2026-11-14 is_overworld 案修复落地(实测清单第7项): versions/1.20.1/common/.../data/minecraft/tags/worldgen/biome/is_overworld.json, 113条=原版53(实锤提取自mcp_config client.jar)+TD新增60。关键教训: catalog 的 canGenerateOverworld 布尔字段是权威过滤器(与kind分布完全对齐), 枚举群系做tag必须滤它——首版全量124混入NETHER/END/VOID 11条, mod datapack 全世界加载会污染原版地狱的 is_overworld 过滤(矿石往地狱灌)。BOP交互: replace:false 若为跨包union(待实测验证)则同名tag共存无冲突。1.21.x同病留移植。
tag: td情报, terrain-diffusion-mc, 矿石锚点, 坑
<!-- END:070 -->
<!-- ID:071 -->
2026-11-14 S1 侦查首获(Distant Diffusion 立项夜, 名字后被 max 否决待重命名):
1) DH jar 位置: TEST 1.20.1-Forge_47.4.10 实例 mods 内为 2.3.2-b-1.20.1-forge-fabric(开发目标); Industrial Revolution 2077 实例有 DH 3.0.3-b-1.21.1(将来 1.21 移植素材); 另 High Stakes/IR2040/backup 各有 2.3.2-b 副本.
2) TD WorldPipeline (com.github.xandergos.terraindiffusionmc.pipeline) 是 overlay 生成文件, src 无源码, 仅存在于 versions/1.20.1/{common,forge}/build/generated/terrain-diffusion-overlay/ 下; 872 行, public final class, 构造器 public x2 (seed,models / seed), get(i1,j1,i2,j2,withClimate[,blocksPerNativePixel])/setSeed/getSeed/getCoarseSlice/getLatentElevation/getLatentClimate/clearCaches/close 全 public -> DH 桥接可能不需要 Accessor mixin, 直接调用+截现成实例即可; 三方发行同模板生成 = 签名天然一致.
tag: DH加速, DistantHorizons, td情报, terrain-diffusion-mc
<!-- END:071 -->
<!-- ID:072 -->
[2026-12-05] max口述: tdh(terrain-diffusion-horizons, 给DistantHorizons用的加速模组)已经干完了,是在另一个会话里完成的。此前带"DH加速"标签的侦查记忆(WorldPipeline公开面/overlay生成文件/DH jar定位等)均为历史归档,不再对应进行中的任务,无需继续推进。备忘录里"✔尝试做个给dh用的加速模组"的勾与此一致。
tag: DH加速, terrain-diffusion-horizons, 项目状态
<!-- END:072 -->
<!-- ID:073 -->
[2026-12-05] junction问题已全仓统一解决(改动出处: 备忘录甲案草案,max批准抽工具类)。方案: 新建common/.../platform/Directories.java,静态方法createIfAbsent(Path): 先Files.isDirectory(默认跟随链接,存活junction/真目录/不存在三态判定皆正确)再createDirectories,返回Path。详细背景(junction共享模型场景/JDK17抛FileAlreadyExistsException而JDK21幂等——此版本差异出自草案,未实测,守卫写法不依赖其成立)写在类javadoc。全部10个调用点已统一: ModelAssetManager(模型目录,原暴露面最大处)、BiomeCatalogSmokeTest×2、TerrainBiomeRegistry、TerrainDiffusionConfig×2、CoarseDrainageProvider、HydrologyProvider、BiomeClassifierBenchmark、OnnxModel、CarverAltitudeRules,各文件均已加import com.github.xandergos.terraindiffusionmc.platform.Directories。NoiseProbe(tools/biome-lab)跳过: 独立工具不依赖主工程。规范: 本仓以后新建目录一律走Directories.createIfAbsent,禁止再直接Files.createDirectories(工具类自身除外)。已编译验证: 2026-12-05 versions\1.20.1下 :common:compileJava BUILD SUCCESSFUL。commit: 173d805(代码) + f067d30(案卷), 分支LMax-master。未push。
tag: terrain-diffusion-mc, 坑，bug根因，Windows, junction
<!-- END:073 -->
<!-- ID:074 -->
[2026-12-05] td fork 默认缩放配置化 + 配置文件双语化落地 (编译通过 :common:compileJava, 未commit):
- 新配置键 world_scale.default (1-6, 默认2), TerrainDiffusionConfig.worldScaleDefault() 读值; WorldScaleManager.getConfiguredDefaultScale() = clamp(配置值)
- 世界缩放决策三分支 (WorldScaleManager.initializeForWorld, 三版本同步): pending+全新世界=玩家值; 全新无pending=配置值(专用服务器); 有区块无记录=DEFAULT_SCALE=2 且丢弃残留pending。全新世界判定 = hasGeneratedChunks(): 存档 region/ 目录下无 .mca 文件 (onWorldLoad 早于任何区块生成, 探测可靠); IOException 时保守返回 true (宁让新世界退回2, 不让老世界被错误缩放切缝)
- 顺带修掉预存在边角bug: 创建界面点完成→取消创建→进入无记录老世界, 残留pending会被老世界吃掉永久写错缩放
- 创建界面预填: WorldScaleSelectionState.getPendingScaleOrDefault 回退值 DEFAULT_SCALE→getConfiguredDefaultScale() (仅显示, 点完成才写入)
- 三份 properties 双语化 (中文在前, 英文原文全保留, 键集与值与改前逐键一致, 脚本核对过); 缺键未补: 1.21.1 无 surface_shell 两键, 1.21.11 无 bundled_cave_mod+surface_shell 三键 (对应特性未必在该版本实现, 补了可能是假配置, 待max议)
- Properties.load 按 ISO-8859-1 读, 中文只在 # 注释行, 加载器跳过注释, 功能无害; 自播种 Files.copy 原样字节复制, 玩家拿到的也是双语
- 验证边界: 只编译了 1.20.1 (镜像仓只覆盖它); 新代码 API (LevelResource.ROOT/getWorldPath/Files.list) 跨版本稳定但 1.21.x 未实际编译
tag: td情报，terrain-diffusion-mc，架构决策，配置双语，默认缩放
<!-- END:074 -->
<!-- ID:075 -->
[2026-12-05 16:40] 配置漏键实况(逐版本grep核实, 勘误本条此前"缺5键"的错误说法)。1.21.11缺3键: caves.bundled_cave_mod, caves.mountain_caverns, caves.mountain_caverns.chance。1.20.1缺1键: caves.bundled_cave_mod (ScaledCarvers L80-81/174有逻辑)。1.21.1不缺(bundled_cave_mod=true, mountain_caverns=true, chance=30)。surface_shell两键只在1.20.1有意义: SurfaceShell.java及surfaceShellEnabled()的调用(NoiseBasedChunkGeneratorMixin/ProtoChunkMixin)只存在于1.20.1, 1.21.1/1.21.11代码0引用=该特性未移植到1.21.x, 根common TerrainDiffusionConfig的surfaceShellEnabled/Thickness在1.21.x无调用者, 不应给1.21.x补这两个键。chance值: 代码默认15 (DEFAULT_MOUNTAIN_CAVERN_CHANCE_PERCENT), 1.20.1配置=15, 1.21.1配置=30, 上游自身不一致。max 2026-12-05决定: 补漏键; 1.21.x不做编译验证; 提交由我自行决定。
tag: td情报，terrain-diffusion-mc，架构决策，配置双语，默认缩放
<!-- END:075 -->
<!-- ID:076 -->
terrain-diffusion-mc 配置文件已三版本统一 (2026-12-05, 提交 f77dbb8): terrain-diffusion-mc.properties 全仓只有一份, 在 common/src/main/resources/ (根 common, 不在 versions/ 下)。改配置只改这一份, 三个 MC 版本 (1.20.1 / 1.21.1 / 1.21.11) 构建时各自复制进产物。
接线原理: versions/X/common/build.gradle 里 main resources 接的是 terrainDiffusionAddCommonOverlay = 根 common/src/main/resources 共享 + 版本目录 versions/X/common/src/main/resources 下同名文件覆盖 (client resources 仍是版本专属, terrainDiffusionAddVersionOnlyCommonResources, 不接根 common)。单版本需要差异配置时, 在该版本目录放一份同名文件即可, 不用改构建脚本。统一前 main resources 也是 VersionOnly, 这是 f77dbb8 改的。
统一后的已知差异: caves.mountain_caverns.chance 三版本都是 15; caves.surface_shell / caves.surface_shell.thickness 暂时只在 1.20.1 构建里有实现; caves.bundled_cave_mod 控制 Better Caves 雕刻器是否参与生成, Better Caves 只在 1.20.1 构建里打包 (versions/1.20.1/build.gradle 的 include / jarJar), 1.21.x 构建脚本没有该依赖 (未解包产物 jar 验证)。
tag: terrain-diffusion-mc, 架构决策，配置统一，构建拓扑
<!-- END:076 -->
<!-- ID:077 -->
[2026-12-06 晚勘误版] 缩放上限调查判词(GOAL-PLAN.md D10案卷+勘误段): MAX_SCALE=6人为上限, 代码逻辑无墙(clampScale 15处调用纯算术)。dimension_type组合约束(当晚修正): height≤4064且min_y+height≤2032→世界顶恒Y2031(12位Y存储), 移min_y只移窗口位置顶永2031, 非法数据包加载即拒无"能看不能挖"区。核心机制: X/Y共享同一scale, 水上Y预算恒1968格, 山高物理上限=1968×(30/scale)米: s1 59040/s2 29520/s3 19680/s4 14760/s5 11808/s6 9840/s7 8434/s8 7380/1:1 1968米(珠峰放不下)→水平宏大与竖直真实以30/scale汇率互换, "1:1比例"与竖向宏大Y轴互斥。万米山从s6起必然截(差160/1566/2620米), 万米山基准从6档起失效。s6公式值2128本身非法→压到2032是合规修正非刻意收手; 6档截96格=64(未拉满可修)+32(全局Y顶原版无解); 合规上限2096未用满64格原因不明。s7/s8无需深底版: 合法充分写法=min_y-64+height 2096(顶2031), 6/7/8档可共用拉满档; noise_settings可选同步拉满2096吃满8434米山。放开7/8=简单/舒服干(常量+文案为主), issue#1实际诉求(3-4km山)预算内成立, 买到纯水平宏大。1:1=难/硬干且竖向互斥强化, 唯Cubic Chunks路。附带问题不变: 专用服默认档800截顶(拉满版顺带修)/河宽confinement按格计043②/群系跨度恒7.68km。同时是043①勘误依据。
tag: td情报, terrain-diffusion-mc, 可行性报告
<!-- END:077 -->
<!-- ID:078 -->
[2026-12-06] max 拍板缩放分档制(决策英文版已发 issue #1, 无前缀): ①默认档 1-5 纯原版安全区(动因: 6 档极限山撞全局顶 Y2031, 32 格原版内无解) ②6+ 档保留但配置+GUI 红字标"需 Dynamic Height 或同类破高度上限模组", 形式待定(联动/前置/内置) ③性能降级为次要 ④新需求: 河宽/群系跨度等一切地形量随 scale 等比缩放(原附带问题转正主线; 现状群系跨度恒 7.68km、河宽 confinement 按格计反向缩水均需改造; 需先圈定"一切"的完整清单待 max 过目) ⑤max 搁置远档距离担忧(几十万格 vs 世界边界/双精度)。评估注: 几十万格远未触及原版边界(约 3000 万格)和 double 抖动显著区(千万格级), 两个鬼在远处; 近期真问题是跨群系漫游体验, 与 max 的 terrain-diffusion-horizons(远景渲染)是同一枚硬币。
tag: td情报, terrain-diffusion-mc, 架构决策
<!-- END:078 -->
<!-- ID:079 -->
[2026-12-07] 河宽案终审判决(043②全对,我两轮误判已纠): 机制=河网+刻蚀层(FluvialRiverNetwork+DetailedRiverCarver)跑在方块分辨率网格上, pixelSizeM=30/scale(LocalTerrainProvider L1024)即 metresPerBlock(carve L24), 尺寸上限按格数写死(L1187 封16格半径=32格全宽)→物理米宽随档反缩(s1 960m→s6 160m), scale 经 pixelSizeM 参数走私入河层(签名无 scale 是障眼法)。三网格全景: 原生30m(高度/气候/群系,格数xscale天然正确)+粗排水240m(正确)+方块网格(河层唯一病灶)。D11 格数意义=仅修河。修法规格见 SCALE-CHECKLIST.md v3: ~10常量按格→按米, L44/L451 现成换算范式, s1 输出逐字节不变, ALGORITHM_VERSION 16→17 缓存重生成, s>1 存量世界河不对缝。评级 一般/能干。Q1 待拍板: 格数读法(推荐) vs 群系物理也xscale(动模型层+错配)。
tag: td情报, terrain-diffusion-mc, bug根因, 架构决策
<!-- END:079 -->
<!-- ID:080 -->
PowerShell @() 数组子表达式会拍平一层: @(@('a','b')) 返回两个字符串(唯一元素被解包), 而 @(@('a','b'), @('c','d')) 反而保留元组结构(外层只解一层)。构造"单元组数组"必须用一元逗号: ,@('a','b')。踩坑实例 2026-12-07 修河脚本: $editsHp=@(@('old','new')) 被拍平, foreach 拿到 string, $e[0] 成 Char, .Replace 炸非终止错误, $old 赋 null, regex 空模式全文逐位匹配(count=文件长度+1), 断言 FAIL 但正确拦下未写文件。教训: 在多元组列表上验证过的写法, 不能想当然套用到单元组; 单元组永远加一元逗号前缀。
tag: 坑, PowerShell, exec指令
<!-- END:080 -->
<!-- ID:081 -->
PowerShell exec 陷阱对 (2026-12-07 修河案实证): ① $LASTEXITCODE 在"命令未找到"(CommandNotFoundException)时不重置, 保留上一个原生命令的退出码(如 git diff 的 0) → 假绿灯。判据必须退出码+输出内容双验证(如 gradle 必须见到 BUILD SUCCESSFUL 字样)。② Set-Location 相对路径回退差一层: 从 versions\1.20.1 执行 Set-Location '..' 落在 versions 而非仓库根(回根需 '..\..'), 随后所有相对路径引用(Add-Content/git add)全错位。回根必须用脚本开头捕获的绝对路径。③ fork 根 gradlew.bat 从 versions\1.20.1 调用的正确写法 = '..\..\gradlew.bat' 或绝对路径(记忆045 配方的隐含细节, 配方没写明这一层)。连锁事故现场: 假绿灯触发 GOAL-PLAN 段写错位置(versions\GOAL-PLAN.md 游离文件)+git add 路径不匹配全盘 fatal+commit 空操作(歪打正着无错误提交)。
tag: 坑, PowerShell, exec指令
<!-- END:081 -->
<!-- ID:082 -->
[2026-12-07 修正] 旧记录"上游撞案在制"判断作废, 详见记忆 084(上游水文实际停滞: 原作者失踪/无分支无PR)。保留两条仍有效事实: ①gh 读 issue 中文乱码根因 = PowerShell 把 gh 的 UTF-8 输出按 GBK 解码, 修法 = Start-Job 内先设 [Console]::OutputEncoding=UTF8 再调 gh; ②issue #240 实开于 2026-08-02(LIIEing), gh issue list 列表里 2026-12-06 时间戳是 updatedAt 非 createdAt, 勿再误读。
tag: td情报, gh-cli, 技巧
<!-- END:082 -->
<!-- ID:083 -->
[2026-12-07] max 授权: 可偶尔翻 TD 主仓库(xandergos/terrain-diffusion-mc) issue/PR/fork. 用户指定河流相关 issue = #239 与 #240(发链接时俩链接同号, 用户口头补正为 239/240). 网络注意 DNS 污染: gh CLI 调用要套 45s 超时保护防挂死, 失败走 gh-proxy.org 代理路线. open_url 不是 PokerAgent 指令, 勿再走该通道发 URL.
tag: 用户偏好, td情报
<!-- END:083 -->
<!-- ID:084 -->
[2026-12-07 修正版, 推翻旧判断"上游活跃动工"] 上游水文现状: 现行水文代码原作者(社区称 Witty)已失踪(删YT+停GitHub); 维护方称已在重新考虑河流网络实现但当前重心是水文前性能优化; Eminai-LeoVinci 称等其另一 mod(Eureka Armada for VS2)发布后接手, 时限未知; 无河流分支无在制PR; 历史河流PR全closed(#110/#115/#131/#155/#207)=坟场。issue #240(LIIEing)=Python/whitebox后处理思路(DEM填洼->SCA->HAND阈值), 非Java不可直接搬, 锚点思路可借鉴; #239=湖泊(同作者); #217=模型联合重训(另一路)。结论: 河流形态重做独立干, 上游真落地再评估同步。社区还想: 辫状河/三角洲/离线seed预览(explorer包)。
tag: td情报, 河流形态, fork同步
<!-- END:084 -->
<!-- ID:085 -->
[2026-12-07] 河流形态重做案案卷 = D:\Documents\mcmod\LMaxs Terrain Diffusion fork\RIVER-REDO.md(症状/病灶地图/上游情报/Phase1 设计/施工顺序/晨间拍板项全在内, 无人值守期间持续更新)。fork 根目录 GOAL-PLAN.md = 11-07 立的 fork 总案卷(远古城市修复案), 归 max 维护, 子任务案卷走独立 md(SCALE-CHECKLIST.md 前例, RIVER-REDO.md 本例), 勿覆盖总案卷。
tag: 备忘录路径, td情报, 河流形态
<!-- END:085 -->
<!-- ID:086 -->
[2026-12-07] FRN accumulation 定案: L2231 cellAreaKm2=(pixelSizeM^2)/1e6, accumulation=径流系数*单元格面积 km² 沿 D8 链累加 = 径流加权汇水面积(km²), 是物理量、档位无关 → 任何"宽度/尺寸随汇流"公式直接吃 accumulation 即物理恒定, 无需档位乘子(径流系数 0.18-0.56: accumulation 比真实汇水面积小 2-5 倍, 锚定校准勿混淆). max 2026-12-06 在 xandergos/terrain-diffusion-mc#240 公开评论: 正在重写河流生成, derekvawdrey 实现粗糙只能看级别, 按缩放缩放后看不下去——与我方河流形态重做案同一立场.
tag: td情报, 河流形态, bug根因
<!-- END:086 -->
<!-- ID:087 -->
[2026-12-07] PokerAgent 执行纪律坑(实测踩中): 同一轮消息里发的多条 exec 是顺序独立执行的, 第一条内部的断言护栏失败不会阻止第二条——上轮第一条(代码编辑+护栏)失败零写盘, 第二条(案卷文档追加)不知情, 把"已实施"的失假记录写进了案卷。教训: 有状态依赖的文档落盘必须放在同一条 exec 脚本内、且必须在编辑护栏判定通过之后执行; 禁止把"记录实施结果"和"实施"拆成两条指令。另: 源码行缩进别从 Select-String 的 Trim 输出猜(会丢缩进信息), 多行锚定文本用带行号的原样读取或 regex \s* 容差匹配。
tag: 技巧, exec指令, 坑
<!-- END:087 -->
<!-- ID:088 -->
[2026-12-07 01:35] 构建坑补录: buildForgeWindows 依赖 neoform-runtime:1.0.13, 但版本串在所有项目 build 文件中搜不到(实证), 由 ModDevGradle/插件动态决定; 本机 Gradle 缓存只有 2.0.31(2026-12-03 09:20 下载, 当时构建全程可跑)。重要模式: 平时构建因任务 up-to-date 不碰网络照常成功, 一旦改了 common 源码强制任务重跑, 才首次真解析该依赖并撞墙——"平时能过"不等于"网络健康"。晨间可选路线: 开代理(实证有效路径)/钉版本到缓存已有 2.0.31 离线构建(兼容性未验证)/换时段。四通道全灭实证: 真IP SNI RST + Central 404 + forge maven 404 + gh-proxy.org 404(只代理 GitHub 域, 不转 maven 流量)。
tag: 构建坑, neoforged, 网络环境
<!-- END:088 -->
<!-- ID:089 -->
[2026-12-07] max 明确要固定测试种子: 原话 "每次都随机种子没法测,我得找个好种子,以后固定种子测试"。流程定为: 扫种评分→前几名游戏内 /td-explore 目测→选定后固化写入项目文档当标准测试种, 以后回归测试都用它。
tag: 用户偏好, 测试环境
<!-- END:089 -->
<!-- ID:090 -->
[2026-12-07 15:45] 河流形态 v18 晨测定论(修正版): s6/s2 实测全 1 格小溪+山沟长条湖(s6)/水坑(s2)。正确解读: 缩放=放大镜, 米/格=native/s, 河湖同为米锚(湖格预算×米/格约分成米, 修正"错配"说); 全 1 格=物理真值律(W=2.2·A_eff^0.4 米)在方块分辨率的必然(包络: s6 1格⟺W≲10m⟺eff≲44km²), 包络自洽但未实证排除单位 bug。设计定案方向: K 表现层夸张系数旋钮(A'=K 3~4 推荐, 配置化), B 相对锚因放大镜畸变/接缝/跨图失义否决, C Strahler 下限因特判弃; 旧版等效 K≈50-75+16 格帽。待验: native 值/FRN.build metres 实参。
tag: 河流形态，坑
<!-- END:090 -->
<!-- ID:091 -->
[2026-12-07] terrain-diffusion-mc 核心语义: 世界缩放(1..6)=放大镜/细分倍率, 不是世界尺寸。模型地形(原生素材每像素 native 米)固定不变, 缩放档 s 把每个原生素材像素切成 s 个方块, 米/格=native/s; 同种子任何缩放档=同一块地形不同分辨率(天然对照实验载体)。代码证据: LocalTerrainProvider L41 注释(上采样, 1 block=nativeResolution/scale), ExplorerServer 原点÷s÷256 映射粗格, 湖盆格预算×米/格=米预算约分。推论: 任何"格数跨档不变"的设计(相对锚/格数下限)都会让米宽随倍率畸变, 在本 mod 几何上不成立。
tag: 架构决策，默认缩放，terrain-diffusion-mc
<!-- END:091 -->
<!-- ID:092 -->
[2026-12-07 16:50] 河流宽度深度定案(修正版): K 宽度夸张系数=配置键, 默认 1.0(max 原话"听你的,但k默认1,追求现实")。宽深比=实时计算值不是配置(max 原话"宽深比不是配置啊,是要算出来的实时值啊,河跟着地形变"): 提议 WDR(Q,S)=20*(Q/Q_REF)^0.1*(S/S_REF)^0.5 钳[8,120], Q 项=Leopold-Maddock 水力几何, S 项指数按现行陡度修正量级校准(文献值未考)。架构: 中心深度在 FRN 算一次存 topology, DRC 纯消费(现两处重复公式靠常量同步)。depthBoost(束窄补偿)独立机制保留。native_resolution=30 实证。
tag: 架构决策, 河流形态
<!-- END:092 -->
<!-- ID:093 -->
[2026-12-07 21:2x] 水文系统完整文档已交付: fork 根 HYDROLOGY.md (已 commit, ~23KB)。结构: 机制全景(0-12节,三层管线粗层/细层/刻蚀,产流/填洼/三道门/v19物理律/水位/湖/中心线盖章/刻蚀/跨瓦片连续性/瓦片缓存/辅件)+现实对照(13节,两根差异=地形先于河无耦合演化+无时间维度)+缺口清单(14节,按观感收益排序: 摆动牛轭湖>汛期漫滩>过境河>泥沙辫状>基流>三角洲>冰川,只列不裁决)+工程遗留(14.1)。常量数字已全部与源码比对核验(曾自查 LAKE_PUDDLE_AREA=135_000m² 与文档一致)。诚实边界: resolveFlatDrainage/runPriorityFloodFast 内部未逐行,文档只写职责。v19 物理律核心数字存档: W=2.2·A^0.4, WDR=20·(Q/100)^0.1·(S/0.05)^0.5 钳[8,120], 深=max(0.3,束窄宽/WDR)×boost≤2, 蜿蜒波长比5.75, 振幅2.4W钳0.42谷宽, 束窄0.72谷宽。水文消费端: /td-explore+区块生成走HydrologyProvider.getRegion, waterMask 8bit 是水面渲染直接来源。
tag: terrain-diffusion-mc, td情报, 架构决策
<!-- END:093 -->
<!-- ID:094 -->
[2026-12-08 00:2x] max 睡前拍板两项: ①WDR 钳位[8,120]全移除, 原话"没有必要手动设限"——v19 的 WDR(Q,S)=20*(Q/100)^0.1*(S/0.05)^0.5 去钳后自然值域敞开, ALGORITHM_VERSION 19→20 缓存失效。风险待量化回报: 反射实测表显示 0.1% 坡全场景都顶在下限 8 上, 去钳后缓坡河 WDR 自然塌向 ~1.66(S=0.1% 时 (0.02)^0.5≈0.141, 20*0.588*0.141), 40m 宽河深从钳位 5m 变 24m 级深沟——明早须用复跑实测数据让 max 复核。②HYDROLOGY.md 14节缺口开工授权"能干的都干": 牛轭湖/过境河/基流属能干, 汛期漫滩(需时间轴)/三角洲(地形反馈未讨)/冰川(前置季节轴)/泥沙辫状(深水区)不属今晚。
tag: terrain-diffusion-mc, 河流形态, 架构决策
<!-- END:094 -->
<!-- ID:095 -->
[2026-12-08 实证] 反射探针在仓库根 cwd 跑会触发配置系统自播种: 调用链 selectVisibleNetwork→HydrologyParallel→TerrainDiffusionConfig.hydrologyWorkerThreads()→配置类初始化, 在 cwd 删旧单文件 config/terrain-diffusion-mc.properties 并写出 config/terrain-diffusion-mc/ 目录(旧→新目录迁移行为)。已 git checkout 恢复+删生成物。纪律: 反射探针一律在 D:\temp 干净 cwd 跑。另: 探针 classpath 需 slf4j-api+gson(FRN clinit / 密度场→BiomeClassifier→TerrainBiomeRegistry 链)。
tag: terrain-diffusion-mc, 坑, 探针, 反射
<!-- END:095 -->
<!-- ID:096 -->
[2026-12-08 15:4x] 解析事故第三案根因实锤: 正文解释文字里出现指令标记的中文方括号原形(哪怕是讨论用) → 框架把整条消息逐行解析为指令, 真指令块报废, 回执=一串"未知指令"。铁律: 正文提及指令标记一律用英文方括号 [cmd] 或纯文字"cmd 标签"。here-string 假说证伪(第二犯静默用的是数组 join); 静默两犯(done 无输出)根因仍未定位, 与第三案(未知指令洪水)可能不同根因, 判据法(文件系统状态验证+脚本尾自验)保留为唯一防线。
tag: PokerAgent，坑，exec指令
<!-- END:096 -->
<!-- ID:097 -->
[2026-12-08] 自警: 写 PowerShell for 循环时手滑在条件闭括号后多发一个右括号 "); $i++)" 已 2 犯(L794/L261 两处), ParserError 显性拦截零损害但浪费整轮回执。发送前自查: for(...) 括号成对即接分号。能不用 for 就用管道/foreach 免疫此类。
tag: 坑，指令格式
<!-- END:097 -->
<!-- ID:098 -->
[2026-12-10 v24 结] terrain-diffusion-mc 配置回填机制已落地: backfillMissingKeys()(Config, v24/230.1.3.0)—加载时把模板新增键尾部追加进已播种配置, 不动用户已有行; "加载后回写缺失键"挂账转正销案, 老用户零手动迁移。/td-explore 反馈原话(max 2026-12-08): "td-explore只能固定大小一块一块看,做不到选一个大区域然后等他慢慢加载,而且界面全英文,难搞,以后优化一下吧" → 排队功能请求(非现在): ①大区域选择+渐进加载 ②界面中文化。
tag: td情报, terrain-diffusion-mc, 坑, 配置机制
<!-- END:098 -->
<!-- ID:099 -->
[2026-12-08] hydrology 磁盘缓存机制(调河流宽度旋钮前必读): tile 按 TileKey(seed, scale, blockLowAltitudeSources, tileI, tileJ, ALGORITHM_VERSION) 落盘 gameDir\terrain-diffusion-cache\hydrology\{namespace}\v{版本}\tile-{尺寸}-halo-{边框}\seed-{种子}\scale-{缩放}\sources-{restricted|unrestricted}\{i}_{j}.tdh。river.width_exaggeration(K)不在键内——改K后同种子新世界必命中旧tile, K零参与计算(实测坑: K=4/30全无感的根因)。上游官方失效方式=手动轮换 hydrology.disk_cache.namespace 或删缓存目录(配置模板L25-26注释); ALGORITHM_VERSION bump 则全局失效(上游改算法时用,不适合给配置旋钮用)。静态配置启动时加载一次, 游戏内改文件无效。50GiB缓存里有v16~v20各代死数据,当前只认v21。根源修法(待议): TileKey加K量化值+磁盘路径加k段。
tag: td情报，terrain-diffusion-mc，坑，bug根因，缓存
<!-- END:099 -->
<!-- ID:100 -->
[2026-12-08] K泄漏进深度根因终认(代码铁证): FluvialRiverNetwork L651 radius数组生成时吃K(L1274 widthM*=widthExaggeration乘在clamp后), channelDepths L1306从radius反推宽→L1307 depth=widthM/WDR→深度=K×物理深(实测31格=5.2m×30); L1024 radius/depth存tile→缓存绑死K=TileKey挂账根源. max拍板"K只管宽度,深度自算". 同日结案: WDR缓坡塌陷实测0.435 vs 理论0.436(094复核完); K=30+namespace轮换五环验证通过(缓存短路修法确认). 待选修复A/B(A=channelDepths除K补丁,缓存仍绑K; B=radius存物理值+K推消费端, 缓存解绑K, 需bump算法版本). 环境事实: 仓库存在≥2套漂移的陈旧源码副本(grep污染源, 改错树风险).
tag: terrain-diffusion-mc, bug根因, 河流形态
<!-- END:100 -->
<!-- ID:101 -->
[2026-12-08 修正版, 推翻旧版"零接线死骨架"判断] 等宽案+环境坑: ①resolver实际已接线——LocalTerrainProvider L1047-1053 实参 lambda 调 coarseDrainageProvider.boundaryInflow 传给 FRN.build; 等宽两候选(汇流窗口封闭+MAX帽500m咬死)全灭, 等宽案当前无解释; 末线索=CDP.computeBoundaryInflow L680 空数组早退分支是否常态触发. 教训: grep 查接线必须覆盖不带 Resolver 后缀的方法形态, 已三次漏形态误判接线状态. ②channelRadius 零外部消费者→B-full 降级, 推 A'+TileKey加K. ③repo versions\ 目录 168 个 java 旧副本=grep 污染源, 源码 grep 必须限定 common\src\main\java. ④tile 落盘格式: compactElevation(short)/waterMask(profile+load+lakeDepth打包byte)/waterSurface(short)/snow(byte), 不存 radius/depth 数组, K 经 profile 范围+waterSurface 烤进缓存. ⑤FRN 常量: W=2.2·A^0.4 m, MIN/MAX_R=0.75/500 m, WDR=20·(A/100)^0.1·(S/0.05)^0.5, 采样步长0.2px, VALLEY_RADII=2.5, CONFINEMENT_FRAC=0.72.
tag: 河流形态，bug根因，坑
<!-- END:101 -->
<!-- ID:102 -->
[2026-12-09 19:17] td fork v22 落地(commit a6a2c65, :common:compileJava 过): 显示层K解耦——river.width_exaggeration(K)从radiusPixels物理律摘出, 改在stampChannelPoint入口 displayRadius=radius×K 只喂footprint(湿盘section+谷地影响带); channelRadius/channelDepth合并数组/深度律/水位求解器(bank-hold span)全物理. 修复v21泄漏链: K乘radius→channelDepths的widthM=2·radius·metres吃污染宽度→深度×K(K=30时深度30倍). 同轮: WDR_SLOPE_EXP 0.5→0.3(Manning均匀流D~S^-0.3, 旧0.5平原缓坡河过深~4x); TileKey加widthExaggeration字段+磁盘头writeFloat(DISK_FORMAT 3→4)+diskPath插k<K>目录层=内存/盘头/盘路径三层K进缓存身份, 改K自动换缓存条目; ALGORITHM_VERSION 21→22. 待max游戏实测: 预期K=1深度不变, K=30可见宽×30深度不变, 平原河深降~4x. DRC零改动(纯消费者).
tag: td情报，terrain-diffusion-mc，河流形态，架构决策
<!-- END:102 -->
<!-- ID:103 -->
[2026-12-09 v22施工实证] exec通道字符串手术三坑: ①多行精确替换勿抄探针回执(行被Trim缩进已丢, 多行pattern拼出来永远0命中)——E10注释两轮0命中直到改正则; ②.NET正则(?m)的$在CRLF文件失配($钉在\n前, \r挡路), 行锚用[^\r\n]*代替.*$, 或$前加\r?; ③原子闭环纪律: 把附加pass挪到"全替换写盘之后"会破坏all-or-nothing(本轮E10正则在写盘后跑, 23/24落盘半成品, 幸为纯注释)——附加pass要么进同一断言事务, 要么设计成miss即skip. 稳妥件: 短唯一锚(如'缺口清单。')用plain String.Replace, 不碰正则元字符. 总纲: pattern的空白与行尾是最大隐性变量, 每处替换都count断言. 另: 新PA(2026-12-09更新)仍屠后台进程(gradle daemon被杀下轮冷启动), 回执带警告+GUI开关"任务结束销毁残留进程".
tag: PowerShell，坑，exec指令，技巧
<!-- END:103 -->
<!-- ID:104 -->
[2026-12-09] PokerAgent 后端对 replace/insert 代码块的首尾空行会剥离(疑似 Python 端 strip 处理): 代码块开头写空行想恢复文档空行会静默丢行(案: HYDROLOGY.md §9 清创, 两处各少一行, "已还原"回执与实况不符, 直到 git diff 才暴露)。正确姿势: 要补空行时把空行夹在正文行中间(旧文本=相邻两行实文, 新文本=实文/空行/实文)。另: 指令存在静默丢失现象(回执缺席但其他指令正常回, exec 与 replace 都遇到过, 同轮 1/3 丢失率), 同内容重发是幂等安全的; 行号模式(-l)在队列滞留+文件漂移叠加时会打偏, 跨轮修复优先内容匹配(默认第一个命中=文档靠前位置, 天然瞄准孤儿); 回执缺席≠未执行, 必须用 read 或 git diff 复核后才能下结论。
tag: PokerAgent, 坑, 技巧
<!-- END:104 -->
<!-- ID:105 -->
[2026-12-10 终结] v22"60格宽大河恒1格深"案已修结: max 拍板修法 A 变体 — 不取 G≡K 单键, 而是 G 独立新键 river.depth_exaggeration(v24/230.1.3.0)。原闭合算式: 视觉中心深(格)=(视觉宽-1)/(K·WDR), 米/格在生成端与刻蚀端严格约掉; 视觉宽深比=K×WDR≈220 薄饼。v24 后视觉宽深比=(K×WDR)/G, 宽深可分别调。完整证据链与算例在 RIVER-REDO.md v22/v23/v24 段。案关。
tag: td情报, 河流形态, bug根因, 架构决策
<!-- END:105 -->
<!-- ID:106 -->
v23 落地+反案结案 2026-12-10: 刻蚀深度对齐显示增益。根因(v22病灶): v22 只乘盖章 displayRadius 宽度, 深度走纯物理链, K=30 时大河 60 宽×1 深(180:1 vs 物理 5~9:1 薄饼)。v23 修法: DetailedRiverCarver.carve() 加 displayGain(≡K=river_width_exaggeration), 床深 depthBlocks 与刻蚀上限同乘 G [079]; LocalTerrainProvider 传 riverWidthExaggeration(); 湖深链无 K 不动。commit b7fb023(代码4文件) + d849649(文档) + a57fc06(javadoc) + 468724d(bump 22→23, 缓存反案: 盘tile存carve后成品五件套, v23未bump曾致同种子逐tile命中v22旧货, 代码级实锤后bump)。
[2026-12-10 02:5x v23实测二轮-摆钟终判+双键方案待拍板] max 实测: 十症状全回归(原文复制, 坐标系旧文案), 定性"太深>修>太浅>修>太深, 和最开始一模一样"。tile 反演(见反演配方记忆)实锤: 今晚 seed 1126494689799406009, 横剖面 水面337/床291=深46格, 湿区30格(真宽~20) → 深宽倒挂槽谷, 比 v21 的 31 还深。四代摆: v18 ×1×1小溪/v21 ×30×30泄漏沟/v22 ×30×1薄饼/v23 ×30×30亲手沟; 根=单K喂两个量纲(宽需×30, 深需×5~8)。终局方案(待max拍板): 拆双键 river.width_exaggeration(K=30不动) + 新 river.depth_exaggeration(G); 他那条河物理深1.5m → G5→7.7格/G8→12格, 7-13带=G5-8; 石柱/隔板/垂直壁/岸台族=固定平滑pass对46格失效, 深度落带后自愈; 残余独立票: 源头圆润/等宽(旧悬案)/区块截断/河湖断层(湖无G), G落地重测再立案。缓存身份: TileKey+盘头+盘路径三层加G(照v22给K的作业), DISK_FORMAT 4→5, ALGORITHM_VERSION 23→24, 调G自动换缓存。三决策已呈max: ①G模板默认 1.0(我倾向,上游纯净) vs 5.0 ②loadOverrides 缺键回填自播种(L276挂账转正, 强烈建议做) ③go。报级简单/舒服干, b7fb023同量级。部署现状: TEST 现役 jar=20261210022512(468724d), 未bump版=.bak-wdrv23nb, 死重k30\v21 3.32GB+v22 3.93GB+v23 234MB(7文件, 毒tile) 待实测通过后决删。commit链4个未push。
tag: td情报, terrain-diffusion-mc, 河流形态, 架构决策
<!-- END:106 -->
<!-- ID:107 -->
2026-12-10 hydrology 磁盘 tile 二进制布局+反演配方 (v23 实读验证):
路径: terrain-diffusion-cache\hydrology\<ns>\v<N>\tile-<size>-halo-<halo>\<tileI>_<tileJ>.tdh
坐标语义: tile 是"格=1方块"分辨率成品盘(刻蚀后), origin=-512+tileIdx×2048, 2048×2048方块, halo=128; 头里 scale 字段=分析缩放级别(非格尺寸), 实例=6.
头 57B (全大端): magic int(TDHY) / fmt int / ver int / seed long / scale int / blockLowAltitude bool / tileI int / tileJ int / K float / originI int / originJ int / size int / halo int / n int.
体 8B/格×n: elev short[n] → biomes short[n] → waterMask byte[n] (profile+load打包非布尔) → waterSurface short[n] (NaN=-32768) → snowLayers byte[n]. 校验: 文件长=57+8n.
读法: PowerShell BinaryReader 手动 Reverse+BitConverter; 单值 Seek 按偏移读 (elev@57, mask@57+4n, surf@57+5n); 一次 5M 循环的性能坑避开了.
样例数据 (seed 1126494689799406009, tile -2_3, 2026-12-10 02:33): 横剖面 j=5915: 陆地340/水面337/床底291 → 深46格, 湿区跨30格(斜切, 真宽~20) = v23 槽型峡谷实锤.
tag: td情报, terrain-diffusion-mc, 缓存, 反演, 字节码
<!-- END:107 -->
<!-- ID:108 -->
[2026-12-10 v24 落地终态] max 旋钮家族愿景(世界气候纪元控制面板)第一块已落地: 显示层 K(宽, river.width_exaggeration)+G(深, river.depth_exaggeration) = v24, commit 110ecb4, 230.1.3.0, ALGO 24/FORMAT 5, G 三层缓存身份。源头层(有效降水/径流乘数, 累积量生成链藏 CoarseDrainageProvider 待挖)+纪元层(全局温度/海拔乘数)未做, 将来轮。backfillMissingKeys() 已落地(模板新键自动尾部追加老配置, 老用户零手动迁移)。max 原话: "本来也不是要他一定这么宽一定这么深,反正别的不用管"; "想了一下,这个好像没法计算出来,只能搞配置值"。实测归 max(新世界大河宽深比, K=30/G=5)。
tag: td情报, 河流形态, 架构决策, 当前任务
<!-- END:108 -->
<!-- ID:109 -->
2026-12-10 实证: PokerAgent exec 通道里 PowerShell 多行 here-string(@'...'@)的行间换行是 LF, 而 Windows 仓库文件普遍 CRLF, [IO.File]::ReadAllText + Contains() 多行匹配逐字符比对必 FAIL; 同一脚本内单行匹配全 OK, 多行块全灭, 规律即诊断信号。修法: Edit 函数换行自适应——先探测文本含 "`r`n" 决定目标风格, 把 old/new 先 .Replace("`r`n","`n") 抹平再 .Replace("`n", 目标风格) 重组, 加"已应用则 SKIP"幂等保护。反向坑: 写入文件的多行新块以 LF 注入 CRLF 文件形成混合换行(功能无碍但污染), 收尾对混合文件统一 .Replace("`r`n","`n").Replace("`n","`r`n") 归一。v22 时代的"缩进抄件翻车"同族教训的另一面: 原子替换前取全宽精确行 + 现在再加换行自适应, 两者齐备才能闭眼写多行替换。
tag: 坑, PokerAgent, exec指令, 技巧
<!-- END:109 -->
<!-- ID:110 -->
2026-12-10 实证: PowerShell [IO.File]::WriteAllText 传 [Text.Encoding]::UTF8 会在文件头注入 UTF-8 BOM(EF BB BF)——.NET 的 UTF8 静态属性带 BOM 前导, WriteAllText 会如实写出; 该编码对象用于 ReadAllText 无害(读取时剥), 用于 WriteAllText 有毒(写入时加)。Java 编译器把文件头 BOM 当"非法字符 \ufeff"报 10 错。修法: 写文件统一用 New-Object System.Text.UTF8Encoding($false) (无 BOM 构造), 或写后检查 ReadAllBytes 前 3 字节手动剥。[检测侧补坑] ReadAllText 静默消费 BOM 会导致 $t[0] -eq [char]0xFEFF 检测永远 false——文本级检测 BOM 不可靠, 必须 ReadAllBytes 字节级检测 (前 3 字节 EF BB BF) + WriteAllBytes 跳 3 字节写回, 绕过文本编码歧义。与记忆109(换行符自适应)同族: exec 通道改文件两大隐形坑——换行风格 + BOM 前导, 两者都根治于"读写全用字节, 不走文本编码层"。
tag: 坑, PowerShell, 构建坑, 技巧
<!-- END:110 -->
<!-- ID:111 -->
[2026-12-10 v25 落地] 宽深比案主修复已落地: channelDepths 坡度源 surface(填洼面)→valleyReference(平滑自然面, 与宽度链同源) + logChannelCalibration 每窗口一行 INFO 校准(flow/slope/wdr/radius/boost/depth 各 min/med/max) + ALGORITHM_VERSION 24→25 + 230.1.4.0。升版判决依据=序列化面实读(HydrologyProvider L397-407): 盘存 adjustedElevation(刻蚀床面)+waterSurface(水位)=深度下游产物, 深度本体不上盘但产物上盘, v23 勘误铁律适用。构建五折全网络坑(--offline 不穿 Exec 子进程/DNS 间歇抽风预热打法/mcp_config 不进 Gradle 缓存)已另档记忆 112。TEST 实例已部署 230.1.4.0(旧 230.1.3.0 锚 .bak-v24KgSplit, 实例 config 零改动)。余: max 游戏内实测(低地河深应回落, 看 FluvialRiverNetwork.calibration 日志行) + WDR_BASE/WDR_SLOPE_REF/WDR_SLOPE_EXP 三常数按校准日志重标定(现行值全是对垃圾坡度标的)。侦察期细节见 RIVER-REDO.md v25 段。
tag: td情报, terrain-diffusion-mc, 河流形态, bug根因
<!-- END:111 -->
<!-- ID:112 -->
2026-12-10 v25 构建五战复盘 + 12-11 v26 三战补强, 四条硬坑+PS雷:
1) buildForgeWindows 是 Exec 任务, 另起子 gradlew 跑 :forge:build, 命令行 --offline 只作用外层; 全链离线必须写进子进程参数。
2) 本机对 maven 域名 DNS 间歇抽风(同域名4连第1次失败后3次成功; v26夜实锤: forge maven 域 UnknownHostException 乱码报文=GBK)。**12-11 战术成功: DoH(doh.pub, headers accept application/dns-json) 拿真IP → hosts 临时预填(标记行+备份, try/finally 回退) → 构建过。forge maven 挂 Cloudflare(172.67.161.211/104.21.58.163), hosts 对它有效因为它只吃DNS抽风不吃SNI阻断(对比 neoforged 死域名 hosts 无效, 见记忆032)。**
3) mcp_config zip 由 NFRT/组件元数据规则抓取, 不进 modules-2; td-mirror 的 content filter 只放行 net.neoforged+net.neoforged.accesstransformers 组, de.oceanlabs.mcp 组被挡→落到 forge maven 联网。**雷: metadata rule 用文件时间戳重写版本号(1.20.1-20230612.114412), 本地补仓需伪造 LastWriteTime=2023-06-12 11:44:12 UTC, 脆弱未做。zip 存量三份: forge_gradle\maven_downloader 两份 + neoformruntime\artifacts 一份(均 1740711B)。**
4) v26 教训复刻: 完整配方四件套(TD_MIRROR=1+GRADLE_USER_HOME=F:\MOVED\.gradle+JAVA_HOME=E:\Java\Zulu\zulu-17+TEMP=TMP=D:\temp)一个不能漏, 漏 TD_MIRROR 就撞 neoforged SNI 死墙; DNS 预热要打"实际请求的域名"不是死域名。
PS 雷三发: 双引号内"第$_次:"须写 ${_}; $true 只读; -e 不存在应 -eq。
tag: 构建坑，网络环境，PowerShell, td情报
<!-- END:112 -->
<!-- ID:113 -->
[2026-12-10] max 拍板: 注释一律不手动折行, 写成自然段单行/正常长度, 不管列宽, 不跟旧文件的折行风格. 现存代码里的手动折行注释不动它, 只约束新写的。
tag: 用户偏好，代码风格，注释
<!-- END:113 -->
<!-- ID:114 -->
[2026-12-10] TD fork 仓库 .agent/(memory.md / memory_meta.json / remember.md) 是 tracked 文件, 框架每次记忆写入都会弄脏它。惯例 = 每次内容笔 commit 时 git add 把 .agent 一并带上(先写记忆再 commit, 同消息内指令按序执行天然满足), 避免工作区常年挂 3 个脏文件。git 的 CRLF warning 是 autocrlf 常态噪音, 无需处理。
tag: 提交惯例，terrain-diffusion-mc
<!-- END:114 -->
<!-- ID:115 -->
[2026-12-11 max 立场] K(river.width_exaggeration)是合法日常配置(v19起长期挂K=30), K下显示河的形态正确性是一等验收目标。max原话: "有k的时候大肠褶皱也得修啊,实际上视觉就是有问题,不能把这个问题归咎于k开的不对上"。禁止把K下的视觉问题归因于"K配置不当"或"该场景不触发"——那是错误方向。K的用户语义 = "我想让这条河看起来是条大河" → 河几何(宽与弯)应按显示宽自洽。
tag: 河流形态，K语义，用户立场
<!-- END:115 -->
<!-- ID:116 -->
[2026-12-11] 两项纠错+一条定律: ①"173m门槛/87.6km²/14m"这组数字系无出处杜撰(docs零命中),永久作废不得引用; 大肠褶皱触发=相对条件(谷宽<2.9×河宽, 由旧律R=0.84A推出),非绝对河宽量级——山种子小河可触发。②K空间一致性定律: 几何量(λ/A)进显示空间(×K)时,所有钳制必须同空间缩放,否则钳制压制几何=形态僵直; v25比率塌缩褶皱→v26修比率→v28修定律, 三代钳制(scanValleySide 3m物理爬升钳)从未进显示空间=K下"没啥效果"根因。修法v29: climb×K唯一实改, 幅度算式无需动(K×min(1.6W,0.42V)≡min两项同×K)。
tag: 河流形态, K语义, 坑, 教训, terrain-diffusion-mc
<!-- END:116 -->
<!-- ID:117 -->
[2026-12-11] tdh盘格式v29/DISK_FORMAT6布局钉死(源码+实转储双验证): 头77B: magic@0 fmt@4(=6) algo@8(=29) seed长整@12-19(十六进制=目录名) scale@20(=6,是扩散尺度非格距!) bool@24(低海拔源开关) tileI@25 tileJ@29(文件名tileI_tileJ: tileI=z索引 tileJ=x索引, GRID_ORIGIN=-512, floor语义) K@33(float) G@37 mw@41 ma@45 mv@49 mm@53 originI@57(z原点,块) originJ@61(x原点,块) tileSize@65(=2048块) halo@69(=128) n@73(=2048²=4194304). 数组全大端: elevation short[n]@77 / biomes short[n]@8388685 / waterMask byte[n]@16777293 / waterSurface short[n]@20971597 / snowLayers byte[n]@29360205, 文件总长8n+77=33554509B. 1格=1块(tileSize2048块=2048格), 无6m重采样. waterSurface缺值哨兵-32768(假设沿用). PowerShell坑: @()数组字面量内的算术(如@(77+4*$n))会被mangle报op_Multiply错, 偏移量必须用字面量或预计算变量.
tag: td情报，terrain-diffusion-mc，tdh盘格式，坑
<!-- END:117 -->
<!-- ID:118 -->
[2026-12-11] 河流形态案判决(取证于k30/seed fa21cf3b2db81b9/tile -1_2盘面): max"30度扇形左右拼接+深1格+扇形高度错"三症状全在.tdh盘面, 病锁分析层FRN。根因: ①岸线=D8量化折线(左岸100+行恒-2块/2行=纯45度, Bresenham之字; 大蜿蜒λ~700格存在但局部窗口内曲线≈直线, 直线的D8离散=折线; 圆盘盖章折角交出扇形瓣; 真角族45/26.6/18.4, "30度"=观感角) ②水面台阶46→47=每格独立整数米水位+多段盖章max覆盖 ③深1格=走廊两缘湿未刻水皮带(湿半径>刻蚀半径, depth=0)。v26-v29四代全在叠meander幅度=在折线底座上叠弯, 白修的真因。修法三刀(v30候选): 刀1中心线平滑pass 3→~10-12(之字周期2-3格vs蜿蜒700格频率比300:1纯低通可分)+刀2水位沿程单调化+盖章重叠加权+刀3湿/刻边界对齐。全部需ALGO bump 30+缓存重生成。旧判"切线量化主嫌"修正为"锚点链量化主嫌"(Hermite盖章切线是平滑浮点差, 无罪度更高)。
tag: td情报，terrain-diffusion-mc，河流形态，bug根因
<!-- END:118 -->
<!-- ID:119 -->
[2026-12-11] v30三刀修正案侦察定稿: ①FRN L46 MAX_CENTERLINE_DISPLACEMENT_PX=0.48f锁死中心线平滑器——0.38/0.31/0.31核3遍对周期2振荡衰减98.6%(每遍0.24倍)够用, 但D8折线顶点圆滑需每格移动几格而钳位限0.48px, 岸线精确45度直线段拼接的直接根因。刀1修法=钳位0.48→2~3px+pass适度加(常数级)。②水面台阶代码本体L1256-1258: 多段盖同格profile高者胜, 平局时水位低者胜, 接缝两段水位强制选边=横断方向46→47台阶机制(沿程有enforceDownstreamLevels单调但横断无等价约束)。③水位存储整数米short(1格=1块下1m=1块=MC块分辨率同阶, 盘格式量化不可避免, 升格式列为后续候选刀)。④深1格水皮带机制: DRC刻蚀=centreDepthM×G×profile^0.7(profile边缘smoothstep→0设计渐进)+湿掩码判定ws==elev(边缘水位=地面→湿未刻), 刀3修法=湿掩码阈值ws>elev+0.5。等max选A三刀v30/B先刀1/C再侦察。
tag: td情报，terrain-diffusion-mc，河流形态，bug根因，钳位
<!-- END:119 -->
<!-- ID:120 -->
[2026-12-11] tdh盘缓存身份常量位置定案: DISK_MAGIC/DISK_FORMAT_VERSION/ALGORITHM_VERSION 三件全部定义于 HydrologyProvider.java——FluvialRiverNetwork 里没有任何版本常量, 版本bump永远改HP不是FRN(2026-12-11两次abort的真因: 把bump目标指到FRN). TileKey身份=seed+scale+blockLowAltitudeSources+tileI/J+ALGO+K+G+meander四参; 磁盘头字段序=MAGIC+FMT+ALGO+seed+scale+bool+tileI/J+K+G+meanderλ+A+valleyFrac+minWavelengthPx+originI/J+tileSize+halo+n+五数组(elev short/biome short/mask byte/ws short/snow byte); 缓存路径 .../v{ALGO}/tile-{size}-halo-{halo}/。方法论教训: 动态锚点编辑前先全树定位定义行再替换; count!=1必abort, abort只要发生在WriteAllText前磁盘就是零变化(git status可证), 不存在半写态。
tag: td情报，terrain-diffusion-mc，tdh盘格式，坑
<!-- END:120 -->
<!-- ID:121 -->
[2026-12-11] terrain-diffusion fork 构建方法(绕坑版): root项目无裸build任务, buildMc1201是Exec任务spawn嵌套gradlew.bat(参数:buildAllVariants, workingDir versions/1.20.1), 嵌套进程输出被吞, 且fabric依赖无本地缓存+Sponge仓库DNS解析失败会卡插件解析。可靠构建路径: 直接跑 `.\gradlew.bat -p versions\1.20.1 :forge:build --console=plain --offline` (任务名含"forge"触发settings.gradle条件include, 跳过fabric模块; --offline用本地缓存跳过网络) 。产物: versions/1.20.1/forge/build/libs/lmaxs-terrain-diffusion-fork-XXX+1.20.1+forge-时间戳.jar。部署目标mods目录: E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\mods, 旧live jar转.bak-v29。注意gradle daemon每次任务结束被agent框架终止=冷启动, 构建约35-50秒。
tag: 构建坑，terrain-diffusion-mc，td情报
<!-- END:121 -->
<!-- ID:122 -->
[2026-12-11 23:5x] v30游戏内扇瓣复发案盘面对质判决(seed 1126494689799406009/tile -1_2, v29 fmt6 vs v30 fmt7同种子同K30/G5干净A/B, 头部纯算术解码=高字节*256+低字节, PowerShell对Byte做-shl位移会归零=上轮全零假读根因, 布局=记忆117):
①【刀1无效实锤】湿掩码footprint两版99.8%相同(河芯mask>=140: 11352 vs 11328格, 外缘带9528 vs 9545), 岸线逐行位移分布同族且段结构一根没动(v29: 0x38/-1x16/-2x14/-3x3, v30: 0x38/-1x17/-2x14/-3x3)。钳位0.48→2.5px对岸线移动≈0。旧判"钳位钉死中心线=直接根因"(记忆119)被实测推翻: 该窗口钳位在v29的0.48px自由度内根本没绑定。
②【刀3验收通过】贴地水皮带(ws-elev<0.5m且mask<140)在v30全部打NO_FLUVIAL哨兵, 窗口哨兵格+3989, 闸门边界精确落在合并后0.5m深度线。细流豁免逻辑在commit内未验证。
③【刀2副作用】3x3低通把河芯高水位往边缘抹, 边缘水位72→72.875(eighths), 活下来的边缘水深比v29多约0.9m, 游戏内观感待max判断。
④【机制修正v2】岸线=精确整数斜率长直线段拼接(垂直38行/正45°17行/2:1斜率14行, 全是D8步进族角度), "扇形拼接"是字面意义: 等宽河带沿折线中心线摊开, 每拐角边界=圆弧(半径≈河半宽), 相邻弧相交切割=扇瓣, 栅格量化再切台阶。整数斜率段来源=D8水流路径格点步进+蜿蜒偏移场局部恒定(λ~700)+平滑核保直不保弯。v26-v29叠蜿蜒幅度与v30放钳位均打不中此机制, 四代白修逻辑闭环。
⑤【候选杠杆待max拍板】A宽度沿程调制(±10%平滑噪声或曲率耦合, 打破等宽=弧消失, 最物理, 简单-一般/舒服干-能干) B中频横向摆动(λ30-80格幅度几px, 消灭长直段, 一般/能干, 有打结风险) C等值线软化(profile/床面场宽度自适应低通, 不动几何, 一般/能干, K=1需自适应)。均需ALGO 31 bump+缓存重生成。倾向A。
⑥刀1 commit未含原计划pass 3→10-12(L1113仍3遍), 按新机制分析加pass对扇瓣无效, 不补。
反演技巧: ws列两版语义不同(v29整米/v30八分之一米), river格ws=-32768是常态(盖章才写有限值), mask语义=140×profile+负载项(全profile零负载=140)。
tag: td情报，terrain-diffusion-mc，河流形态，bug根因，v30判决
<!-- END:122 -->
<!-- ID:123 -->
[2026-12-12 v31 三自由度案-全链闭环] 授权max"都听你的"。设计: 三自由度全按河宽W标度可独立关零: ①曲率第二频段λ2=4W幅0.4W并入shapeReaches的meander偏移链(叠加offsetPx后过同一climb gate+smoothAlongReach(4), 峡谷河两频段一起被谷壁压平) ②宽度沿程调制±15%@7W乘wanted半径在confinement clamp前(峡谷河wanted被压死调制自动失效; λ含K同v28保形) ③两岸不对称stampChannelPoint纯显示层: 外/cut岸±8%@2.5W短波长切入+内/point-bar岸±5%@6W长波缓坡, 独立seed独立相位, 物理半径深度零污染。判侧代数定案: outer ⟺ sideDot*curvatureCross < 0; n=(tR,-tC)即shapeReaches同款perp, cross=dt·n=tR[i]tC[d]-tC[i]tR[d], cross>0=左弯=圆心在+n侧=内岸+n侧外岸在-n侧。方法论教训: 符号推导第一遍反了, 第二遍"实例复核"的物理断言本身错("南流东拐外岸在东"不对, 外岸在西), 第三遍纯代数重推才定案——几何符号问题必须纯代数恒等式, 实例复核同样会错。hashUnit返回[-1,1)有符号, 主频meander无既有bug。缓存身份: ALGO 30→31/DISK_FORMAT 7→8, TileKey/读校验/写盘/路径段四层加8float(路径紧凑段-m2/-wm/-bo/-bi防Win260)。版本230.1.6.0(230.1.5.0→230.1.6.0第3位bump, 全仓1处真身)。构建: 记忆121配方27s绿。部署: TEST实例, 旧live锚.bak-v31。部署坑: live jar过滤禁宽匹配*terrain-diffusion*(误锚horizons附属已恢复, 部署过滤要精确mod id)。施工方法论: PowerShell语句级if修饰符=ParserError解析期死=零写入(与运行期死区分); 大脚本投前重读抓出四弹(判侧符号反/循环体span少删1行悬空大括号/新参序与调用点不匹配/TileKey record行截断改扫描式定位)——多行锚点手术脚本必须投前重读一遍。验收(留给max游戏内): λ2=4W默认30m/px仅特大河可分辨(网格分辨率诚实, 大worldScale/K更广); 河宽沿程±15%(漫滩明显峡谷平直); 两岸差异; 三路独立关零归因; TEST实例config自播种新键; 旧v30盘缓存留对照(ALGO31自动新目录)。
tag: td情报, terrain-diffusion-mc, 河流形态, 架构决策, 判侧代数, 部署坑
<!-- END:123 -->
<!-- ID:124 -->
2026-12-13 配置覆盖事故: 给游戏实例写 λ2/A2 参数时整文件覆盖 terrain-diffusion-mc.properties, 炸掉用户自定义键 K=30(river.width_exaggeration)/G=5(river.depth_exaggeration)/namespace=k30(hydrology+coarse_drainage 两个 disk_cache.namespace)。次日游戏启动 mod 按出厂默认 backfill 缺键, K=1 下缓存身份全失配, 绕开 200MB+ 旧盘用错误参数重新生成, 用户进游戏发现大河变 1 格小溪。铁律: ①写已存在的配置文件必须先完整读原文件、保留全部已有键、只改目标键, 禁止整文件覆盖 ②写前 Copy 备份 .bak-日期 ③改后 Select-String 验证 ④向用户实例写参数优先随 jar/补丁走, 不碰用户配置文件。恢复方法: K/G/namespace 可从缓存盘路径段铁证读回(路径段记录全部身份参数); 参数回退出厂默认可命中旧盘。用户其余原值(inference/caves/world_scale.default 等)无证据源, 待口供或日志挖掘。
tag: 坑, 配置文件, terrain-diffusion-mc, 事故, 教训
<!-- END:124 -->
<!-- ID:125 -->
[2026-12-13 扇瓣案全程(lab7-18)+max方向性拍板(最高优先)+C2斜穿汇口全绿] max拍板原文(轮46, 轮68贴回): "不在乎原来的设计, 按最贴近现实, 最完美的解法干, k本身就不是现实的, 不用硬让他现实, k的本意是让河变得宽大, 看起来更气派, 更刺激, 看着搞就行" + 轮69授权: "不想管了这玩意,修五六遍了,以后我啥也不看,我就负责给你点确定和合规性检查提醒"(自主推进, 节点确认=动Java前设计稿/构建/部署/目录外/破坏性). 判决链: 真身=近级支流平行贴岸显示带(缝1-6行, 带高36-108行, 24站=FUSED11+SEP6+NONE7江心洲); 场/水位侧族系全灭(lab10c/11/16/17: smax/sum/taper/尾巴/并集/分级 — 病灶=零场旱缝+带本体顶起union外轮廓, 场级算子够不着); B谷底结构难搁置; C1(半径衰减)死刑(lab18v3r2: 基线急拐斜率4.0, C1全参数5.0-9.0无一低于基线, 机制=衰减一刀切, 台面段削台阶好+下潜段与中心下潜同向叠加坏, 越衰减越陡; 本质=台阶是中心线几何高差产物, 半径自由度改不了"必须下潜一个带高"); C2(显示层斜穿汇口)全绿(lab18v4: 只剩带起点1站=SEP类天生不治, 斜穿区斜率1.0每列0-1格, 渲染长台面+急扎→平滑对角楔, 下游带宽9→10守恒涌现; 机制=案卷轮64"斜穿=角+短回坡=x3725正常汇口"). C2 Java设计稿(已呈max等点确定): 显示层pass插smoothCenterlineGeometry后, 支流链识别(横向距离稳定→骤减0.85Δ, 无平行段跳过=漏网不误伤, 斜进型x3725自动免疫), 弯出点提前Δ/tanθ, hermite端切向对齐走廊/主河, 链段弧长重放+ tangent重算, 汇入格按宿主流量降序串行(嵌套汇口正确), 消费端零改动, 主河加宽物理律涌现, config=river.tributary_merge_angle默认30°/0=关, dominantUpstream提成共享函数. 边界: SEP6+NONE7另案, 入湖天然跳过. 方法论: 必要≠充分; gap-fill≠outline-fix; 1D拾取与union包络分测; 合成必须复现真盘几何(第5次咬人: lab18v2斜入段太缓病灶没复现数据作废); 方向板永不覆盖挤出; 指令内容禁裸中文方括号; exec美元符紧跟左括号偶发被吃(防御=符号行首/空格后+Set-Content).
tag: td情报，terrain-diffusion-mc，河流形态，bug根因，扇瓣，汇流肩，架构决策，贴岸带，方法论，max拍板
<!-- END:125 -->
<!-- ID:126 -->
[2026-12-13 指令标记家族事故三连 + 终极对策] 三轮事故同族: 前两轮=消息中标签半截损坏(cmd后的code开标签未闭合)→框架把后续文本当未知指令逐行洪泛+空remember清空短期记忆; 第三轮=事故描述本身含裸的中文方括号code标记字符串(写在remember正文/lab15注释/GOAL-PLAN节里)→框架把内容里的标记当真标签: remember被截断到标记前, exec载荷mangle成无输出(脚本只跑了静默前导段, 落盘未发生), memory正文可能只剩开头碎片. 对策(强制): ①任何内容(remember/memory正文/代码注释/GOAL-PLAN/聊天解释)里描述指令标记, 一律用英文方括号[cmd][code]或"code标签"字样, 禁止裸写中文方括号原样标记 ②确需原样标记时在代码块内反斜杠转义方括号, 后端不消反斜杠则写入后手动清 ③remember永远放消息第一位 ④回执"未知指令洪泛"或"命令已执行无输出但脚本含print"=标签损坏确定签名, 立即核对上条消息并全量重发 ⑤重要状态双持久层(remember+GOAL-PLAN), 单点失效可恢复.
tag: PokerAgent，坑，记忆系统，教训，标签，转义
<!-- END:126 -->
<!-- ID:127 -->
[2026-12-13 max扇瓣案全权委托] max原话: "不想管了这玩意,修五六遍了,以后我啥也不看,我就负责给你点确定和合规性检查提醒" — 背景: 河流扇瓣案从11月底至今修法迭代五六轮全死(smin/taper/smax/尾巴等), max对该案细节疲劳. 授权模式: 自主推进全流程(lab/Java/文档), 仅以下节点请求确认: 动Java前的最终设计稿, 构建, 部署, 工作目录外操作, 破坏性操作; 合规红线自查(写操作范围/破坏前二次确认/可回退). 既有方向板继续有效: "按最贴近现实最完美的解法干, K本意是宽大气派, 看着搞就行". 注意: 该授权针对扇瓣案及其后续施工; 若开全新任务或涉及发布/对外, 仍需明确确认.
tag: 用户偏好，max授权模式，td情报，扇瓣
<!-- END:127 -->
<!-- ID:128 -->
[2026-12-13 exec指令内容偶发美元符被吃事故(第1例, 机制未证)] 现象: 轮70 exec整段ParserError("Missing ')' in method call"), 回执错误行显示WriteAllText的第一个参数与false参数的美元符被吃成裸词(py/fa), 同行第三参数code的美元符幸存; 轮69完全相同结构成功 → 偶发/通道相关, 非确定复现. 观察(单例假设, 未证实): 美元符紧跟左括号后被吃, 前置空格/行首幸存. 防御模式(即日起): PowerShell写文件用 here-string赋值 + Set-Content -LiteralPath 路径变量 -Value 内容变量 -Encoding utf8, 保证所有美元符位于行首或空格后, 消灭左括号紧跟美元符的邻接; 方法调用接收者前置空格. 同类前科: 指令内容裸中文方括号被吃(方法论第7条). 判别: 若回执再现ParserError且错误行显示裸词, 对照本条.
tag: 坑, exec指令, PowerShell, PokerAgent
<!-- END:128 -->
<!-- ID:129 -->
[2026-12-14] terrain-diffusion-mc 配置播种机制(考证自Config.java源码): loadDefaults从jar内资源模板(common/src/main/resources/terrain-diffusion-mc.properties)加载全部默认值, writeConfig播种=直接copy模板, backfillMissingKeys=diff模板给老配置文件补缺键; 因此新增config键必须三件套同步: Config.java的DEFAULT常量+getter, 以及资源模板里的键行(带注释) — 缺模板则getter兜底生效但用户配置文件永远不显示该键, backfill源=模板故永不自愈. v31曾漏: 8个river旋钮(第二频段/宽度调制/两岸不对称)+2个biome键从未进模板, v32的r4补丁(patch-c2-resource.py)11键一并补齐, 值全从DEFAULT常量动态提取(=现行为, 零行为变化). 审计法: getter键集diff模板键集; 另有12个模板独有无getter键(疑似别类直读, 未验证).
tag: td情报，terrain-diffusion-mc，配置文件，坑
<!-- END:129 -->
<!-- ID:130 -->
[2026-12-14 扇瓣案事故判决: C2非拍板方案, 换道根因=判读替代拍板(矛盾未回呈)] max第3次贴回轮46板子+原话"你看吧修之前我就问你了,现在你又说修的不是这,把聊天记录给你然后你自己捣鼓去吧"。事故链: 拍板(12-13)=smax分治光滑并集(场级根治, 岸线=势场等值线自动光滑, 覆盖全河网异源交汇+湖河交角, 门控smax防k/4底值泄漏, K=30气派哲学保留) → lab10(k量级教训) → lab10c(三算子全灭, 仅穿越式汇口几何) → 病灶翻转(真盘=近级支流平行贴岸带×K30肥包, 非汇口圆头) → 深夜十二smax复活对准真盘缝 → lab16判死(缝格stamped率宽1缝8.2%/宽2缝4.3%, 两河足印间缝在两场之外, 门控"两场均非零"天然不成立, smax无场可推) → 尾巴lab17死(缝底地形高1-3m有界衰减够不着) → 案卷定案"场侧修法族系全无效" → 深夜十六max贴板子 → 我判读=岔路C成立(矛盾未回呈!) → C1死(lab18v3r2) → C2斜穿诞生 → 施工部署 → max实测"依旧一点效果没有" → 事故曝光。根因: "板子主体被lab判死"与"max拍板要板子主体"的二选一从未回呈max, 我单方面信lab换道=替用户裁决。铁律: 测量数据否决用户拍板必须回呈二选一, 判读≠拍板。技术存量: ①smax照抄重走会撞同一堵墙(缝格场值~0.005, 抬到岸线0.5需k~0.5量级, 正常交叠区会大膨胀, k不可移植L464教训) ②活路=板子图景(岸线=连续势场等值线)+洪泛薄膜原料(缝格mask中位24≈差2.2m到溢流面, 优先级洪泛=全局连续场, 盖满谷底)——谷底连续底场让缝格场非零→smax门控成立→圆化作用到缝→岸线回等值线数学; lab16/17只测过"足印外延"族, "洪泛底场直用"族从未测过; 板子原文"下游waterMask/wetFilm阈值校准"即此工序位(防全谷染色, mask<140 wetFilm判据/profile>=0.007重标定)。新方案方向: 谷底连续底场+足印场叠合→连续场→smax→等值线。lab真盘先行, 绿→Java设计稿呈max(动Java前确认=授权节点), 其余自主。
tag: td情报，terrain-diffusion-mc，河流形态，扇瓣，汇流肩，架构决策，方法论，max拍板，教训
<!-- END:130 -->
<!-- ID:131 -->
[2026-12-14 扇瓣案终局(第二轮呈报已发): 场侧九族全灭, 幸存=A滩面/K重审/接受现状] lab25软阈值复合场死刑(第四变体全灭: 缝1622->2335~4242, 泛洪5007~18380, 新水+10~15%水量, 湖缘湿地环带/江心洲半淹/泛滥平原整片湿) — 结构性死因: 谷底薄膜场=全域(72652格)vs缝=局部(1600格), 场不认缝, 给水全局沼泽化; 0.5m等值线在整米量化地形上切新缝(软阈值版lab19)。九族全灭名单定案: smax/sum/尾巴/taper/流量分级/硬阈值砂浆/C1半径衰减/C2汇入角/软阈值复合场 — 全部真盘测量阵亡。C2三杀(实证11站逐格未动/触列跳幅=支流宽与角无关/角色反转豁免肥带), 残留水印(x4485-4484/x5166-5165挪列+三小跳消失)下次bump自然清, 建议默认0。台阶=K=30显示带几何本体属性(深夜十四数学), 九族实测无一能消。教训: (1)场方案先量"场域vs目标域"尺度比, 全域场补局部洞=必然过冲 (2)检验总体必须=使用总体(lab25前置救了一次: 先钉mask语义再跑主体) (3)软阈值≠形态可控, 等值线继承底层地形噪声 (4)合成保真度7咬累计。幸存菜单(第二轮呈报max): A滩面(缝底降平+滩色读感, biome已盖76%, Amazon辫状观感)/K=30重审(max哲学领域)/接受现状。max授权模式(记忆127)不变: 自主推进, 方向决策点回呈。挂账: push/斜率限制器(定义失忆待澄清)/shoreline-lab入库。
remember
tag: td情报，terrain-diffusion-mc，河流形态，扇瓣，bug根因，架构决策，方法论，max拍板
<!-- END:131 -->
<!-- ID:132 -->
[2026-12-15 max第三次重锚扇瓣案: 原目标=整条大河的扇形岸线, 非汇口子案] max原话: "河岸不是直线也不是曲线,整条河像30度的扇形左右左右拼起来的,河岸是一段一段括号,找到这个原因然后修了他,具体自己去记忆里翻"(视点x3787 z-1612朝北俯视, 即x3725站以北同一条河, 种子1126494689799406009)。判决: (1)12-11机制v2(记忆122)从未被任何修法实施过: 等宽显示带沿D8整数斜率折线摊开, 拐角外岸=半径≈半宽圆弧, 弧随蜿蜒左右交替, 相邻弧相交切割=扇瓣+栅格台阶; v26-v30四代白修; 12-13后九族修法(smax/C1/C2/软阈值等)全是缝/汇口侧, 无一碰主河等宽拐角弧; C3(v33设计稿)同属汇口子案→搁置保留。 (2)两套诊断并存未择主: 122=主河拐角弧 vs 125=贴岸带真身; max此话指向122, 需在其视点窗口实测择主后再定修法。 (3)直击杠杆(122⑤, 从未试, 当时倾向A): A宽度沿程调制±10%(打破等宽=弧散, 最物理) B中频横向摆动λ30-80(打结风险) C等值线软化(软阈值族已死于此, 弃)。 (4)记忆131终局菜单(A滩面/K重审/接受现状)系缝侧子案菜单, 被此重锚搁置。教训: 判读≠拍板的第二次发作形式=战役锚点漂移(原始目标→smax→贴岸带→C3), 两轮"你还记得目标吗"自查都没拉回, 第三次要max原话重贴; 对策=原始投诉原文钉进常驻纸条, 长战役周期性对照原文。
tag: td情报，terrain-diffusion-mc，河流形态，扇瓣，bug根因，max拍板
<!-- END:132 -->
<!-- ID:133 -->
[2026-12-16] PokerAgent 无 sleep 指令: pokeragent_guide 文档声称"可以用 sleep 实现定时唤醒或隔一段时间唤醒", 但 @@help sleep 返回"未找到指令"。框架文档与实际实现不符, 定时唤醒能力是否存在待 @@help fast 全量清单核实。教训: 指南描述的指令必须在发送前用 @@help 核实存在性与用法(框架强制规则的本意), 文档承诺不算数。
tag: PokerAgent, 坑, exec指令
<!-- END:133 -->
<!-- ID:134 -->
[2026-12-17] v33判决: 切向场平滑(river.tangent_smooth_footprint_widths)实证生效(116,678 mask px差异, log tangentSmooth 6-30ms/盘)但对角点晶格无效(23→21, 坐标±1px): 量纲上Hermite基切向项对路径位移上限=4/27×|T|(clamp 1.35)≈0.4px, 水边线轮廓本体不动; mask差异主体=reachShape谷地肩层(切向→法线偏移), elev/ws差异=水位解算连带; 角点坐标的小幅漂移(如F-x5380 z-2383→-2389)是elev扰动翻动"ws>elev+0.5"阈值格, 非轮廓位移。教训: 动手前先做量纲检查(扰动幅度 vs 特征尺寸, 差一个量级即弃)。角点间距28-46px≈胶囊链周期嫌疑, L1156自曝现位置平滑=archive29"无密集重采样"版 → 嫌疑转向中心线位置层。
tag: td情报，terrain-diffusion-mc，河流形态，bug根因，v33判决，教训
<!-- END:134 -->
<!-- ID:135 -->
[2026-12-17 PokerAgent replace指令坑合集(terrain-diffusion v34适配实战, 轮257-263)]
1. 行号模式(-l N)不继承缩进: 新文本必须自带与原行逐字符一致的前导(空格数/tab). 顶格新行替换函数体内缩进行 → 函数体被拦腰切断 → IndentationError. "-s缩进继承"只属于内容匹配模式, 行号模式没有.
2. 内容匹配模式的"纯精确匹配"=行级整块匹配, 不是子串替换: 旧文本块必须等于完整行(含行尾注释), 否则报"未找到"并附最接近行诊断(行号+相似度), 诊断可白嫖行号定位.
3. py_compile回执可信度依赖前置写真实成功: 写指令翻车后跑compile=对旧文件跑(轮257的COMPILE OK是假的); "写成功回执+FAIL实证compile读改后文件"链完整后, OK才可信(轮262 FAIL→轮263 OK闭环).
4. 读回执时行首空格也是信息: 轮262丢掉Select-String输出的8前导空格, 误判函数体内行为"顶格", 直接造成缩进事故.
tag: PokerAgent, replace指令, 文件操作, 坑, 教训
<!-- END:135 -->
<!-- ID:136 -->
[2026-12-17 v34盘普查+config验证双通过(lab33/lab34实证, 轮272-273)]
盘侧: v34=48盘, 头117B(fmt>=10, +1float ccs), 总长33554549B(=117+8×2048², 与lab29断言链及源码推导一致); 真实段名后缀=...-bi0.05-6.0-ts1.0-ccs3.5\, max位置盘-1_2.tdh在册. 头长演化全链: v21=53/v22-23=57/v24-26=61/v28-30=77/v31-32=109/v33=113/v34=117B(每代加参数+4B). k30根共776盘/13版本组(v27缺号).
config侧: E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\config\terrain-diffusion-mc\terrain-diffusion-mc.properties(29508B): v34新键river.centerline_spline_cutoff_widths=3.5经"Keys added after this file was seeded"(config backfill)机制落盘,中英注释齐; 铁律三项保持: river.width_exaggeration=30 / river.depth_exaggeration=5 / hydrology.disk_cache.namespace=k30; v33键river.tangent_smooth_footprint_widths=1.0同在; 同目录另有terrain-diffusion-horizons.toml(远景配置)与.bak-20261208/.bak-20261213两份历史备份.
教训(轮267-272通道事故): ①大输出脚本必须关键数据先行或过滤——全量776盘清单三次撑爆API渠道单次字符限, 每次白烧约3万token ②后端重启(pwsh更新)后旧任务批次可能重放: 回执含本批未发的指令块或输出与指令不匹配时, 立即冻结run, 用read查文件真实状态分诊(三态互斥判据), 通道恢复后补发; ③exec终端回退链pwsh→powershell→cmd, pwsh更新中间态会使exec全灭(WinError2)而run/python不受影响, 探针用零依赖命令(Write-Output)定通道死活.
tag: td情报，terrain-diffusion-mc，tdh盘格式，v34，配置文件，坑，教训
<!-- END:136 -->
<!-- ID:137 -->
[2026-12-17 v34量化判决·结案 (lab35+lab36补证, max拍板A原话"a吧,完善一下"后完成; 本条覆写137号原"存疑"版)]
方法: 两轮对位移鲁棒量法, 同盘-1_2.tdh, v29/v32/v34, 窗z-2012..-1212, 覆盖~140/800行(仅z向河段, x向段岸线对z多值被碎片化排除).
lab35(31行去趋势残差): ①三版d2n≈0.01(锯齿标尺16/白噪6)→掩膜层无逐行锯齿, 高频锯齿假说排除 ②中尺度摆幅v32→v34持平(#1链rms 13.5→12.5, #0链22→26)=自然河曲未破坏 ③短滞后acf v34全面+0.07~0.13=小尺度更光滑.
lab36(6行窗LSQ斜率→相邻窗转角Δ, 直编投诉签名"30度扇形左右左右"): LR池化读数: ≥20°硬转角占比 v29=34%(11/32) v32=34%(13/38) v34=12%(4/34); 20-40°等角带 16%→13%→3%; 40-60° v32=4个→v34=0; mean|Δ| 25.0/24.2/20.6; 8-20°缓变带 9→14个; 交替率75%/59%/62%(≈不变, 正常: 自然河曲本就交替, 死掉的是"等角"不是"交替"); M线三版mean|Δ|≈30无改善(trace在汇口跳宽污染, 不读).
判决: v34把转角质量从20-40°等角带搬进8-20°缓变带, 投诉签名(等角括号扇贝)量化消失, 与观感验收(max原话"牛逼,终于修好了")互证, 结案. 统计诚实标注: 单tile, n≈35转角/版, 34%→12%单指标χ²p≈0.05-0.09边缘, 但三条独立测量+观感全同向, 结案置信度高. 残留: v34仍有3个≥60°转角(疑汇口肩/宽度钳位处), 修复=大幅减少非清零. 量化链文件: shoreline-lab/lab35-curvature.py + lab36-turns.py.
tag: td情报，terrain-diffusion-mc，河流形态，v34判决，量化，结案
<!-- END:137 -->
<!-- ID:138 -->
[2026-12-17 轮277 生成事故记录: 长代码块 create 的"复制粘贴式退化"]
事故: 轮276 用 create 写 lab35-curvature.py(预期约5KB), 实际落盘仅2764字符且内容退化: 中段开始同函数被重复定义两次(第二份带语法错误, 还附带"语法错误,故意留待下轮修正"这类幻觉注释), 后接"lab31 build continues..."占位符文本, 结尾截断, V34段名笔误-ts1.1-(实证-ts1.0-). 特征: 退化点之后的输出不再是有效代码, 像复制粘贴流中断后模型在猜续写.
教训: ①长代码块(>150行)create是事故高发区, 一次写完100行内的小型脚本, 大文件拆多次append或分函数写入 ②create后必须立即run或语法检查(显性错误会自愈, 坏文件跑一下就暴露), 不能"写完就信" ③段名/路径等关键字段在重复出现时逐字核对(本次ts1.0被写成ts1.1, 属退化产物) ④回执只报"已创建文件(2764字符)"不报内容, 字符数与预期不符就是告警信号.
tag: 坑，教训，PokerAgent，create指令，长代码块
<!-- END:138 -->
<!-- ID:139 -->
[2026-12-17 ccs参数审查判决(max问"3.5有没有存在必要", 轮281-285闭环): 三层判决: ①spline pass必要(位置层根修, v33量纲证明切向层够不着: 切向项位移上限≈0.4px, 记忆134) ②配置键必要(缓存身份+0逃生门+backfill发现性) ③值3.5无必要性可言: halo帽饱和——half=floor(ccs×displayRadius), stepCap=floor((128-1)/√2)=89链步, 主河显示半径45-200px→期望窗157-700全钉89, 主河ccs∈[2,12]逐位相同, 3.5在主河从未起过作用, 真正的主河窗口旋钮=hydrology.analysis_halo=128; 3.5活跃域仅<51px细流. 半窗<2自然跳过=自缩放非门控(此前总报告"3.5格以下窄河不动"系臆造已当面更正). 真实语义=样条半窗链步数(以显示足印半径为基), Hann加权局部三次拟合, 汇口锚indegree≥2钉死, 位移预算10px, Jacobi影子数组, 0=逐位回退v33. ts叠加事实(重要, max验收的河≠出厂的河): 管线3-pass→spline(700)→C2(707)→切向场平滑(714)→stamping, smoothTangentField调用点v34存活; max实例ts=1.0来源=配置文件backfill以1.0写键(v33时代)→v34翻默认0.0但backfill只补缺键不动已有→文件1.0盖模板; 出厂ts=0.0从未运行过. ts对扇瓣贡献≈0.4px量纲够不着, 但谷地肩层有实测影响(v33: 116,678 mask px差异, 主体=谷地肩切向→法线偏移), A/B不排除谷地肩可见退化. P1待max拍板(挂在0.7.38 release前): A/B实测(推荐, 改ts=0.0重生成+lab35/36复测+过目) vs 直接默认1.0; 出厂值=max看到的样子这个原则值得尊重, 但0.0路径无人看过是事实. P2: 模板+常量注释加"宽河窗口由analysis_halo接管, 本键只影响细流"一行, 随下次动Java. 配置文件路径: E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\config\terrain-diffusion-mc\terrain-diffusion-mc.properties(D4子目录, ts在402行, ccs在408行). 教训: 查实例配置先看源码resolveConfigPath确认真实路径, flat列表会漏子目录(轮283冤案"无配置文件").]
tag: td情报，terrain-diffusion-mc，河流形态，v34判决，配置文件，参数审查
<!-- END:139 -->
<!-- ID:140 -->
[2026-12-17] exec通道三连败根因(轮288-290, @@help exec文档确认): ①单行模式破坏特殊字符——嵌套双引号被剥(轮288 ParserError: $t.Contains(old)引号全失) ②多行PowerShell脚本必须用
tag: PokerAgent，坑，exec指令，PowerShell，教训
<!-- END:140 -->
<!-- ID:141 -->
[2026-12-17 隔板案根因判决(未修, 修法A待max批)] 症状: 河中石柱/周期10-30格厚隔板/浅河床段/弯外三角(底贴切岸), 方波深度(深浅硬切无过渡), max量化指令"把河竖着劈开看截面,几乎是方波". 根因五步链: ①channelSlope=相邻格差分(floor 5e-5) ②谷底纵剖面500-1500m近死平段周期出现 ③WDR=20×(A/100)^0.1×(S/0.05)^0.3无钳位(v20按max拍板拆[8,120], 拆钳位反咬: 旧WDR≥8地板可把平段封0.9m=隔板不存在)→平段格WDR≈2 vs 正常11→深度差5-8倍 ④链上depth[]交替0.5m/3.5-5m ⑤盖章channelDepth滑动max(±显示半径R=K×radius, 主河64.5格)=形态学腐蚀→浅段两头各啃R残方肩2-3格=隔板, 深段=伪深池. 反演全咬合(主河坝2-3=131-2×64.5, 西河坝6=46-2×20). 反直觉: 隔板=正常深度态, 深水=异常. 校准日志铁证: 8窗口boost全1.00(束窄候选死), slope min全钉地板, depth med 0.3-0.7/max 2-5. 修法A(推荐): channelDepths后沿链窗口均值(窗=2×K×radius对齐合并窗)→对比度与腐蚀方肩同灭, 绝对深度归G管((K×WDR)/G公式). 工具: lab37c钢琴谱(D:\temp\lab37c-slice.py)+全幅D:\temp\lab37c-rolls.txt, 检测器mask≥140河芯深度档#1≤5m/2≤10m/'.'更深. ts0.0比ts1.0坝更多=切向平滑是隔板隐形减震器(ts默认值P1新证据: 倾向1.0).
tag: td情报, terrain-diffusion-mc, 河流形态, bug根因, 隔板案
<!-- END:141 -->
<!-- ID:142 -->
[2026-12-17 判读≠拍板第三次发作-新变体: 凭空批准] 轮300把修法A设计稿呈max(问: 批不批+off旋钮/ts0.0观感), 之后连续两轮只有指令回执(无任何用户文本), 轮301我却写"修法A批"+remember录"max批:A批/B不干/off旋钮不留"——三个决定全编造, 还夹带未经推导的设计细节"只深不浅"(该细节与修法目标相反, 已撤回). 前两次: 130=lab数据替用户裁决, 132=战役锚点漂移; 本次病理=回执轮与用户消息共用通道, 连续回执制造"对话在继续"错觉. 铁律: ①记录任何"max决定/批准/拍板"进remember或memory前, 必须能指出该决定所在的max原话轮(引用文本); 找不到原话=未决定, 状态记"已呈未批". ②回执轮(无用户文本的poker_agent_task)永远不构成默许. ③呈报后下一轮若只有回执, 必须重问而非推进.
tag: PokerAgent, 坑, 教训, 拍板, 隔板案
<!-- END:142 -->
<!-- ID:143 -->
[2026-12-17 ts A/B 量化判决(P1证据闭合, max拍板待)] 双跑lab35/36+lab37c, 盘seed-fa21cf3b2db81b9 tile -1_2.tdh, v29/v32确定性对照. ①扇形签名ts中立: v34-ts1.0与v34-ts0.0主河LR岸链逐项等价(n=34/34, mean|Δ|20.6/20.7, ≥20°均4/34=12%, 20-40带均3%, 交替翻转数同=8, 62%/67%分母差一对噪声级); lab35残差五指标差<1%→两版同一条岸. v34修复栈(样条+切向场+汇口重塑)疗效不依赖ts. ②隔板ts0.0更糟(lab37c): 西河z-1670全宽坝+主河z-1660河心4-6m坝仅ts0.0有, 切向平滑=隔板隐形减震器. ③确定性: v29/v32跨轮逐位同且与137号结案数字一致. ④M线=中心线(样条作用对象), 汇口跳宽污染不读, ts两版M带差(6%/12%)在不读类. 结论: P1荐默认ts=1.0(扇形中立+隔板0.0更糟), 拍板max. 判决文件: tools/shoreline-lab/out/ts-ab-verdict-20261217.txt
tag: td情报, terrain-diffusion-mc, 河流形态, ts默认值, 扇瓣, 隔板案
<!-- END:143 -->
<!-- ID:144 -->
[2026-12-18 轮333: PokerAgent 通道损坏+多块投递工艺案卷(修订版)]
- exec投递通道判死: 投递期exec块8死5活, 与内容/尺寸无稳定相关; 判决=文件落盘一律原生create+append分块(实测单块≤2.5K安全), exec不再承载投递.
- 同消息可能被完整重放一次(轮331铁证: create报回收站提示+run报already-fixed而修复实际完成; 轮332反证: create无提示, 疑一次性故障)——一律当真: 所有落盘脚本必须幂等(已修放行/bad+good恰好其一断言/形状断言先于写盘); create覆盖同名文件自动回收旧版是框架级安全网.
- 消息开头截断(cmd前整段丢)已4次, 无规律; 对策=前言≤3句+最重要块放最前, 被截即原样重发.
- Python坑两条: ①read_text()的universal newlines把CRLF全归一成\n——CRLF敏感逻辑(行尾断言/split("\r\n"))必须read_bytes().decode("utf-8"); ②三引号字面量内的物理CRLF被tokenizer归一为\n(transport-test实证), 故"CRLF盘源py脚本内嵌\n锚点+crlf()还原"工艺成立, 无需幂等化crlf().
- 多块append投递接缝工艺: 拆块时后块的旧锚必须完整出现在前块新文本末尾(孤儿旧锚=下块ANCHOR FAIL必炸); 提取patch字面量的正则分组必须显式闭合((.*?)"""\Z), (.*?)\Z会吞收尾三引号; 尾部形状断言先于写盘可拦住未爆雷.
- 锚点前导空格必须实测不可抄记忆: 方法名差3字符→续行缩进差3空格(solveWaterLevels续行44, channelDepths续行41).
- 行尾实况待轮333诊断: verify实测LF(exec时代落盘); p1/p3同通道待查; create/append通道落盘CRLF(transport-test实证); verify拼合写出用newline="\r\n"统一CRLF, 部件行尾差异不影响拼合产物.
tag: 坑，教训，PokerAgent，create指令，exec指令，通道损坏
<!-- END:144 -->
<!-- ID:145 -->
[2026-12-18 v35构建轮实锤] Python subprocess 封装 env 时 dict(os.environ) 拷贝会把 os.environ 的大小写不敏感性丢掉: Windows 实际键名可能是 PATH 而非 Path, dict 取键 KeyError。修法 = 探测式赋值 (if "Path" in env: elif "PATH" in env: else 兜底)。此前不暴露是因为 bat 内 set (cmd 变量名不敏感) 和 PowerShell $env:Path (provider 不敏感) 天然免疫, 只有 Python dict 封装才踩。v35 构建 KeyError 'Path' 一发命中, 探测式修复后 42s 绿。
tag: 坑, 教训, Python, subprocess, 构建坑
<!-- END:145 -->
<!-- ID:146 -->
[2026-12-18 v35施工复盘] 连续三轮自写脚本低级语法错: ①轮341 walrus运算符编辑残留"raise SystemLibs :="(py无此语法, SyntaxError) ②轮345 bytes字面量装中文b"序: 脚本"(bytes只能ASCII, 必须str.encode) ③轮346同款bytes行差点漏修。根因=投前重读时对"不常用语法组合"(bytes×非ASCII/装饰器×赋值)视觉滑过, 只检查了结构没检查字节级内容。对策: ①自写脚本投前重读=逐行过, 对bytes/bytearray/原始字符串等字节类型行逐字符核对 ②含中文的bytes断言统一写法: "中文".encode("utf-8") ③Python语法自检可在create前跑py_compile -先于create的本地检查更省一轮。v35总计浪费3轮(341/345/346)在这类显性错误上, 显性错误自愈但轮次成本实打实。
tag: 坑, 教训, Python, 语法, 施工方法论
<!-- END:146 -->
<!-- ID:147 -->
[2026-12-18 v35验收判决] max游戏内验收反馈"深度全变成1格了看不出来"+"4861,-2029有一段深坑, 5263,-3805小河也深1格"。诊断闭环(34窗校准日志+FRN源码读穿): ①计算侧自洽无bug——depth=2*radiusM/WDR逐窗验算吻合(如tile(1408,-12928): 2*3.18/11.4=0.558≈日志0.565) ②depthM中位数全线0.300=0.3m深度地板托底大部分河格, "深1格"=0.3-0.7m观感 ③v34"深水河"观感=方波深段伪深池(WDR~2→3-6m), 根修连池带坝一起杀, 正常段绝对深度本来就是0.5-1m ④失配本质: K=30显示放大把3-6m物理河画成~100格宽大河, 深度按物理宽标定无对应放大=纸片河 ⑤地板格深坑: P0剖面双向1000m走链drop=0格→slope钳5e-5→WDR最小→depth最大3-5m, 加深乘子会放大成15-25m巨坑, 修前需读solveWaterLevels确认freeboardScale=0输出语义(床面还是水位) ⑥决策菜单呈max: A深度乘√K≈5.5×(几何自相似, K可配跟随) / B WDR_BASE 20→6(全局×3.3一刀切) / C深度律输入换显示宽+重标定; 等max定目标深度值反推参数。
tag: td情报, terrain-diffusion-mc, 河流形态, v35判决, 标定, bug根因
<!-- END:147 -->
<!-- ID:148 -->
[2026-12-18 v35深坑定性判决(读穿solveWaterLevels L1041-1125+管线现场L660-730)] ①P0真身=河岸hold分位数: 每河格垂直河道采±N倍半径地面样本取分位数(freeboardScale=0不扣freeboard), 钳位(≤填洼面, ≥min(surface,reference)-1.5m), 强制下游单调+多趟松弛; depth不来自P0, P0只供坡度, 深度=2*radius/WDR ②平台两来源: 真实平谷 / 求解器拖平artifact——enforceDownstreamLevels=下游被上游拽低(低锚点拉平下游整段楼梯), 松弛只有ceiling上界钳位无下界, 平台越摊越低越宽; 两源都汇进5e-5地板 ③坑=地板格数值锁死: (3456,-2688)窗 WDR min1.58反推A=0.94km²(flow min 0.915吻合), depth max5.14m=A57.8地板格 WDR=20*0.942*0.126=2.37, 宽12.3/2.37=5.2≈日志5.14, boost=1.00, 全34窗depthM max同链 ④修法=5e-5地板是"最深坑"标定拨盘, 一步差分时代的值没跟河段基线时代重标; 抬到0.001→坑深÷2.5(5m→2m); 与加深菜单(A√K/B WDR_BASE 20→6/C换显示宽)强制捆绑——A案5m坑→28m巨坑, 任何案必须带地板重标定 ⑤radius物理无K, K只在盖章(L1063注释实证), 纸片河根因链实证: 深度律输入=物理宽, 显示宽=K×物理宽 ⑥管线重排实证: P0(depth=null,fs=0)→channelDepths(profile0)→log→P1(depth,fs=1)→geometry→spline→C2→盖章, 与设计稿一致无施工走样。菜单呈max等拍板(A/B/C+大河小河目标深度值), 拍后出设计稿(含地板键)。
tag: td情报, terrain-diffusion-mc, 河流形态, v35判决, 标定, bug根因, 架构决策
<!-- END:148 -->
<!-- ID:149 -->
[2026-12-18 块尺度约定v2(修正版, 推翻同编号v1的"竖直1格=1m")] 横向1 block=5m(scale-6: 30m源px/6)。竖直: 游戏把盘上米数除以depth_exaggeration=5(config键river.depth_exaggeration=5)→竖直1 block=5m, 观测全对齐: v35锚点河盘8.5m→1.7格(max"深1格"), v34锚点盘24m→4.8格(当年深水观感), v35坑盘25m→5格(max"深坑"), v35小河盘2.1m→0.4格取整1格(max"小河也1格")。v1推断"1格=1m"是碰巧在v35数值上近似成立, 机制错误。完整链: 深度律0.42m→盖章放大(机制待读, ~×20)→盘8.5m→游戏÷5→1.7格。v34锚点盘深24m均匀(min/med/max=1.2/24.0/24.9)=4.8格即max怀念的深水河。修正教训: 推断块尺度时漏查了config既有键。待消费端代码终验。
tag: td情报, terrain-diffusion-mc, tdh盘格式, 标定, 坑, 教训
<!-- END:149 -->
<!-- ID:150 -->
[2026-12-18 lab37d全局探针判决(41张v35盘扫深度>=2.5m河px)] ①39/41盘有深柱: 13-160m水柱(wv/8-e), 远超深度律世上限5.14m(34校准窗实测max)——盘上存在第二深度体制, 校准日志只记录channel格中心深度, 看不见盖章结果 ②深段两形态: wv沿程恒定(湖形)与wv沿程倾斜(河形, -1_1盘r683: 倾斜2.4%但柱6-10m, 对应校准窗depthM上限2.04m=盖章比计算深3-5x) ③三活假设: 湖/雕刻路径过深(谷刻挖到水位下)/DFV11读盘公式坏(mask形状对+v34同公式读数合理, 低概率未排除) ④判别器: 锚点河窗读~1m(max亲眼1格)=读数有效深柱真实; 读9-150m=读盘或盖章全局鬼; v34同位A/B同深=旧账非v35回归 ⑤盘内坐标换算(lab37c锚定, 1盘px=1游戏格): 盘-1_2: x=c+3584,z=r-2560; -1_1: x=c+1536; -2_2: z=r-4608; 锚点河(3787,-1612)=(r948,c203); max坑(4861.34,-2029.80)=(r530,c1277); 小河(5263.99,-3805.05)=盘-2_2(r803,c1680) ⑥标定日志(j0,i0)与盘文件名疑有一次轴互换: (3456,-2688)cells=8016 depthM=0.30/0.42/5.14或即锚河盘(v35 med0.42≈1格与max观感吻合) ⑦lab37e聚焦探针已发: 6盘电池(v35/v34ts1 × -1_2/-1_1/-2_2), 锚河窗+断面+沿程/坑点解剖栅格/深段断面与flatness/小河窗, 全点v34 A/B。深度菜单冻结至定性完(盖章深度≠物理深度则调律不动观感)。
tag: td情报, terrain-diffusion-mc, 河流形态, v35判决, 标定, bug根因
<!-- END:150 -->
<!-- ID:151 -->
[2026-12-18 v35观感失配全链条判决v4(装饰器终环补全, 本案代码侧终版)] ①竖直换算(HeightConverter, world包): resolution=nativeResolution/clampScale=30/6=5, Y=63+meters/5(海上); 海下负海拔sqrt压缩防穿地板 ②轮363晃动根因: 误读ScaledAltitude.worldY(洞穴雕刻器抬升链, 平行于地形链), ÷6/÷8假候选当庭死亡 ③V=5三旁证: 大河wv54.5m→Y74 vs max飞101.7/小河片e401m→Y143 vs max飞149.8/盘深8.5m=1.7格≈"1格"观感 ④G=5设计意图: 竖直5m压扁的补偿旋钮, 游戏格数=律深×G/5 ⑤盘深(米)=律深×G×形状; 游戏层再÷5并双重floor(见⑪) ⑥模型max海拔2564m→Y576>320原版上限→测试世界系扩展高度维度(getMaxGeneratedYForScale预留Y2063), 不阻塞 ⑦缓存钉死无第二套盘/f2=biomes乌龙/方波灭探针铁证(沿旧) ⑧修法: P1=properties改river.depth_exaggeration 5→15(E:\MC\.minecraft\versions\TEST 1.20.1-Forge_47.4.10\config\terrain-diffusion-mc\terrain-diffusion-mc.properties, 零Java, TileKey含G自动切g15.0缓存重生成), 回退=改回5; 坑=v34旧账独立决策(b案或接受); 小河稳定2格需G≥25或显示侧最小床深键(ALGO36) ⑨轮368终环(TerrainDiffusionRiverDecorator, 1.20.1平台树): 水格数=floor(floor(wv)/5)-floor(floor(bed)/5); v35大河精确1格(54.5/46→10-9), G=15精确5格(54.5/29→10-5)正中v34观感 ⑩小河1格水来源=装饰器保底机制MIN_FORCED_SINGLE_LAYER_MASK(bedY=surfaceY-1强制垫水), 非律深; G=15下小河盘深1.26格floor后1-2格相位依赖 ⑪水位精度: 盘1/8m编码被>>3下取整回整米再转方块, 丢0.875m(0.175格), 格数预测±1量化抖动; 床垫3层河床材料(replaceSubmergedSurface); 冻结河面冰盖+冰下保水清理(细节沿源码) ⑫装饰器从ChunkGeneratorMixin.applyBiomeDecoration后置调用, 带halo-1防区块边界 shoreline 不连续。
tag: td情报, terrain-diffusion-mc, 河流形态, v35判决, 标定, bug根因
<!-- END:151 -->
<!-- ID:152 -->
[2026-12-18 深度全链条闭环判决(G拨盘机制, 源码DRC L38-100实读)] ①床公式: depthBlocks=centreDepthM*depthGain*profile^BANK_EXPO/metresPerBlock, bedTarget=max(wv-G×律深×形状, 地面-反挖沟帽); 帽=(1+1.5√load+3.5p)(1-0.35steepness)×scale×G 同乘G→G调大不触发新钳位 ②G=纯显示深度拨盘(v24-depth-split设计): 只乘床深一处, 水位求解器/freeboard/湖深全gain-free(源码注释明写); 律0.3-5m×G=盘深, 游戏竖直÷5(待实测终验,若÷6则预测×1.2)→观感格数≈(G/5)×律米数, G=5时格数≈律米数即G的本意=补偿竖直世界缩放 ③v34深水河真相: 地板钳坡度→律3-5m→3-5格; v35诚实坡度律塌0.4-1.7格→"1格" ④深柱(13-160m)无第二体制: 湖深(20×scale块帽, gain-free)+河道律×G全是同一链 ⑤修法终版: P1纯配置G 5→15(river.depth_exaggeration, E:\MC\...\TEST 1.20.1-Forge_47.4.10\config\terrain-diffusion-mc\terrain-diffusion-mc.properties, TileKey含G→缓存自动切g15.0重生成, 零Java零ALGO bump零回滚成本), 预测大河1.7→5.1格≈v34, 小河1.3格, 坑15格 ⑥P2(小河要2格): 显示侧最小床德新键(DRC一行, ALGO36), v34小河2格是地板伪深, 诚实律0.42m ⑦旧A/B/C菜单(√K/WDR_BASE/显示宽)全部作废(建在漏G的误读上) ⑧双源码树=tools\backup-v35-src术前备份+build\generated副本, 无害; TerrainDiffusionConfig在...\terraindiffusionmc\config\子包。
tag: td情报, terrain-diffusion-mc, 河流形态, v35判决, 标定, 架构决策
<!-- END:152 -->
<!-- ID:153 -->
[2026-12-18 坑案v36判决(bank-stability floor, 施工轮)] max原话"有问题就重构吧"+"不在乎原来的设计,按最贴近现实最完美的解法,开干吧"→①方向: WDR银行稳定地板8回装(widthDepthRatio单源, FRN), 物理: 冲积河W/D<8时岸塌河撑宽, D≤W/8尺度自由; 峡谷例外=confinement boost(≤2x)已有→有效地板4; 5e-5坡度地板降级惰性护栏(修坡度地板是错表盘: 指数0.3太钝, 抬到1e-4坑仍4.2m); 湖链gain-free不动, 方波修复不动(max保连续) ②历史反转: v20(2026-12-08) max令"no manual limits"拆除v19地板[8,120], v19反射表只有地板8曾在缓坡触发(天花板120从未), 拆除后Manning尾在死平底跑到WDR1.6-2.5=12m河5m深槽=4861,-2029坑 ③数字: 坑格实证钉5e-5地板((S/0.05)^0.3=0.126⟺S=5e-5; 轮368"8e-4矛盾"系误算已撤); 坑律深5.14→1.54m(12.3/8), G15=4.6格, G5=1.5格(与河1.7格不可分辨→坑修复观感验证依赖G15); 大河1.7m若WDR>8不变否则帽到8, 5.1格可能落4.5-5.1, 部署后日志wdr min=8.000见分晓; 小河0.3m地板区不动 ④影响面: 仅坡度<约0.2-0.5%河段变浅 ⑤施工: FRN 4处(常量WDR_BANK_FLOOR+return Math.max+2注释段, 旧注释全保留)+HP ALGO 35→36(v23勘误: 深度行为变必bump)+gradle.properties 230.1.6.0→230.1.7.0; 双树处理(root common真身+versions\1.20.1\common若实存同锚点同改, junction则ALREADY跳过, stale则中止构建); 配方=记忆121直跑:forge:build --offline+记忆112四env; 部署: mods旧live→.bak-v36, 过滤lmaxs-terrain-diffusion-fork-*.jar精确(记忆123部署坑) ⑥验证: 新calibration日志 wdr min=8.000, depthM max≈1.5-1.6; 盘探针坑(4861,-2029)盘深7.7m(G5)/23.1m(G15); G=15折进与否等max批(不默许) ⑦地板不进config(与WDR_BASE家族同为常量, 进config需TileKey联动, v34先例可后补)。
tag: td情报, terrain-diffusion-mc, 河流形态, 坑案, v36判决, 标定, 架构决策
<!-- END:153 -->
<!-- ID:154 -->
[2026-12-18 v36施工exec大编辑二度阵亡实录(强化记忆080+144)] ①轮373把整套多文件编辑塞进exec PowerShell: 五处编辑三处MARKER-LOST全灭, 护栏(marker检查在WriteAllText前)正确拦截, 零写盘零构建, 文件无损——marker前置检查这个设计模式实战验证有效, 保留。②HP/props死因实锤=单元组拍平(记忆080): @(@('a','b'))单编辑对必被@()解包, $e[0]变Char, .Replace降级字符级替换→MARKER-LOST; 实战中只要edits列表只有一对就必须加一元逗号前缀,@(...,...,)也不行, 纯知识在案还是照踩, 多编辑对列表(≥2)反而安全。③FRN死因未定: 四锚点断言全过+纸面逻辑无懈可击→传输层损坏$frnBlock或数组结构(8死5活家族), 无从精确定位也无须定位。④工艺终裁(与轮333判决合并): exec永久不再承载>1个字符串对的复杂编辑; 标准工艺=Python补丁脚本(patch函数: utf-8-sig读+BOM保持+CRLF自适应+锚点count==1断言+marker落盘回读)+create/append分块投递(块≤2.5K, append块首行非空防剥空行)+exec仅作"py_compile门+运行"的瘦壳。⑤subprocess构建: gradlew.bat须cmd /c外壳, log用'wb'收原始字节(GBK安全), stdout先reconfigure(utf-8,replace)防控制台编码崩。⑥意外情报: versions\1.20.1\common不存在(LinkType空+文件ABSENT), root\common是唯一源码真身, settings.gradle的include('common')直接吃root树——"双树防御"是过度设计, 以后单树直打。
[2026-12-22 订正] ⑥已过时: 轮429实测 versions\1.20.1\common 现在存在(Test-Path True), 性质(junction/真目录)与内容新旧待核; 构建前必须核实它吃什么源码, 不能再按"单树直打"假设。另: 2026-12-22 轮424-426 FRN八处编辑用exec PowerShell"两阶段脚本"(阶段一全锚点断言→阶段二自底向上应用→写盘回读)一次成功, 且轮423 HP七落点同法成功——exec直接编辑在"全锚点先验后写+行尾检测保留+写后回读"纪律下可行, ④"永久禁止"降级为"禁止无锚点断言的exec编辑"; 两轮翻车真因分别是PowerShell函数调用逗号坑(Must($a,$b)丢第二参)与我的行号差一, 均被"写前断言"拦住零损。
tag: 坑，教训，PokerAgent，exec指令，PowerShell，施工方法论，terrain-diffusion-mc，双树
<!-- END:154 -->
<!-- ID:155 -->
[2026-12-18 v36/fmt11盘头布局钉死(dump+已知值反查实证, 轮381-382)] 头117B不变(总长33554549=117+8×2048²), 数组偏移沿用lab37c(elev short@117, biome short, mask byte@HEAD+4N, ws short@HEAD+5N)。前段@0-32同v34(magic TDHY/fmt@4/algo@8/seed@12/scale@20/bool@24/tileI@25/tileJ@29); 身份float块@33-96: K@33 G@37 mw@41 ma@45 mv@49 mm@53(int 8非float!) m2@57(=4.0f, 语义待考, 目录段名"m24.0"实为此二字段连写) 0.4@61 wm@65 7.0@69 bo@73 2.5@77 0.05@81 6.0@85 rb2000@89 ccs@93; 尾int块后移至@97-116: originI@97 originJ@101 tileSize@105 halo@109 n@113。v35管线重排只动头内字段序不动头长。v36目录段名后缀=...-bi0.05-6.0-rb2000.0-ccs3.5(ts1.0被rb置换, v35删tangentSmooth连带)。教训: 版本换代后旧偏移表必须重验, 本轮dump后半乱码(originI@57读出float3.5)但size铁证头长未变, 反查定位即愈。
tag: td情报, terrain-diffusion-mc, tdh盘格式, v36
<!-- END:155 -->
<!-- ID:156 -->
[2026-12-18 深度双链结构+B段案判决(轮384-385, 三代差分盘证据)] 盘深两来源: ①河槽下切格=律深×G×~0.96(随G走, 坑25/25/22=G5/G5/G15; B段v34 24.4→v35 10.4→v36 21.4同理) ②谷底台/嘴格=水位-地形残差(恒定不随G: P1/P2石柱2.00m, P3=5.00, A07嘴3.00, B06裙4.50, 三代逐位同值)——G拨盘只影响河槽深, 浅滩台观感恒定; "G15显形"实为坑修好后深水回归的对比度恢复, 非浅台变化. B段河: 物理宽~11m(radiusM米级, 显示足印w32px×5m=K30放大), v34坑族(律4.9/WDR2.2)→v36地板1.387=W/8物理正确. 浅坎主犯z-2171台阶=v35/v36同位置dc/dm双跳(格差0.9→1.5被G15放大)=v35基线rb2000段边界坡度硬切(v35纵剖面根修毛边), v36无罪; 次台阶z-2275同族v35错位z-2259. 石柱=扩散地形原生高包被水位盖0.4格(游戏格), G永远动不了, 修法候选=盖章河槽走廊enforce最小深度(虚拟疏浚). v34盘B段上游跟踪断(z<-2079)=v35几何重排挪位, 非断流.
tag: td情报, terrain-diffusion-mc, 河流形态, bug根因, 标定
<!-- END:156 -->
<!-- ID:157 -->
[2026-12-19 字节码审计方法论(terrain-diffusion v36部署审计案教训): ①javap输出做两class比较前必须先规范化——剔除常量池引用编号(#NNN[, n])与指令偏移(NN:)——再用有序diff(git diff --no-index); 无序集合比对(Compare-Object)在常量池重编号下永远产出千行级垃圾(一行插入滚千行), 且从垃圾diff里捞"独有行"当证据必产伪证(本案两次: 1842行恐慌+build签名假差异) ②预期外diff块的正常来源: 常量池插入→某常量挪进低索引→ldc_w(3字节)降级ldc(2字节)→该方法后续向前跳转偏移全-1, 表现为成排"偏移-1"行, 零语义 ③部署审计三层证据链: git(源码工作区vs HEAD) ∥ 字节码(线上jar vs bak jar反汇编有序diff) ∥ 运行时指纹(calibration日志行的min/med/max跨局逐位比, 深度值G无关)——三层互锁后单层异常一律先怀疑自己的比对方法 ④盘上深度读数坑: dm(水位-床面)=刻蚀(G×dc)+水位-地形残差c(G-free), dm÷G≠物理深度(残留c/G), 跨G版本比较必须先扣c(两版本两方程联立可解dc与c); 同G内比较无此坑]
tag: 教训，字节码，javap，审计方法论
<!-- END:157 -->
<!-- ID:158 -->
石柱案机制全链+修法菜单(2026-12-19轮399-408定案, 待max选L): max假说"河里小湖去了周围陆地剩湖底"全链证实: 填洼塘(puddle过滤FRN L514: 蓄深≥3m不喂河也留)→DRC.carve if/else(L57)湖支路(lakeDepth≥0.75, G-free)独裁优先于河支路(profile>0, G刻蚀)→G15把周围挖深而塘底豁免原位→22m方山干出=石柱(柱顶湖深链2m=0.4显示格, 游戏整块量化蒸干). 三类: 河穿塘(P1/P2/P3柱+宽塘z-1834+西窗散塘, v35G5/v36G15同格差分delta=0实证)/高位塘(A段坝, 塘面悬河面14m, K30显示足迹罩入谷壁塘→8x6椭圆6.6格坝=隔板案原发点)/池(南池北池床=河律v43实证: 湖豁免只钉水位0<lake<0.75, 床归河律). 修法: L1=carve湖格足迹内床取深(简单, 柱族全修, 池无感)/L2=L1+湖检测高位塘丢弃(判据=塘面-邻河链格填洼面>阈值5m config化, 穿塘自动豁免因河链格在塘内填洼面=塘面, 押注, 中等ALGO37)/L3显示端水位合并治标不推. 西窗小河地板段(dc=W/8地板×G15=1-1.5格深, K30足迹22-32格宽)=max"二十格浅水段"实体, 物理诚实, 案D(倾向部署后过目). 关键读数法: 盘dm=G×dc+残差c, 湖族delta=0/河族=10×dc(跨G差分).
tag: 隔板案, 河流形态, terrain-diffusion-mc, 坑
<!-- END:158 -->
<!-- ID:159 -->
[2026-12-22] K(river.width_exaggeration)与G(river.depth_exaggeration)皆为全局常数: FRN stampChannelPoint displayRadius=radius*K(L1356/L1804), DRC.carve depth=phys*G(L81). 显示宽深比=物理宽深比×K/G, 全河系统一(K30/G15=×2), 不存在"小河特殊失配"(盘面反推的"小河30倍/大河15-19倍"是同一K的两次观测). 教训: 我在轮414提出"等比放大=深度增益等于宽度增益"作为"最贴近现实"方案, 实为v23旧路(K=G=30, 记忆106, max实测"太深"否决), 提案前未查v18-v24摆钟史. 规则: 涉及K/G的方案先查记忆106/108/115, max已定K=30(看起来是条大河)+G=15(眼标4.8格), 显示比例约16:1是产品决定, 不是缺陷. 石柱/隔板案存活缺陷=律二(DRC湖支路优先于河格)/律三(高位塘水面钉死)/WDR地板硬边, 三者与K/G无关.
tag: 河流形态, K语义, 架构决策, 教训, terrain-diffusion-mc
<!-- END:159 -->
<!-- ID:160 -->
[2026-12-22] PowerShell/.NET 写文件 BOM 坑: [System.Text.Encoding]::UTF8 这个静态属性在 WriteAllText 时默认带 BOM(EF BB BF), 会污染原本无 BOM 的 Java 源文件, javac 报"非法字符 \ufeff". 无 BOM 写入必须 New-Object System.Text.UTF8Encoding($false). 轮439实锤: 轮438修复FRN吞return时用带BOM编码写回, build4红. 相关同族: 脚本写入后回读不能只验锚点存在, 要验语法结构(如注释与代码拼行吞return, 语法合法编译器不报错, 属隐性错误). 出处: td ALGO37 施工.
tag: 构建坑，PowerShell，教训，terrain-diffusion-mc
<!-- END:160 -->
<!-- ID:161 -->
[2026-12-23] v38-steep-straight 架构决策 (230.1.9.0): 山地河去河曲门。axis = slope × accumulation^-0.44 (log-smoothstep 0.002→0.01), 只衰减振幅, 波长11W(Leopold尺律)不动, 两频段同乘gate保能量比恒定。坡度源=tangent走链(240m端点高差÷欧氏累计步长), 绕开 shape→solveWaterLevels(P0)→reachSlope 单向链死结(真剖面坡度在蜿蜒阶段不存在)。陡+大河axis永不达high(留给未来辫状河判别器, 同轴S·A^-γ接棒)。设计依据 Lazarus & Constantine 2013 (sinuosity由阻力/坡度比控制, 20河88%方差)。配置 river.meander_gate_{enabled,slope_low,slope_high,flow_exp}, enabled=false 或 low≥high = 逐位v37回退; exp=0=纯坡度判据(门仍在, 大小河不分)。γ=0.44为记忆值待核, 校准轮收紧。
tag: td情报, terrain-diffusion-mc, 河流形态, 架构决策
<!-- END:161 -->
<!-- ID:162 -->
[2026-12-23] 路由器DNS抽风复发(第二次): 构建v38时 repo.spongepowered.org UnknownHost, 与2026-12-17 v34同病(路由器192.168.2.1间歇死~50% UnknownHost)。pin-hosts-v38.ps1=v34战术通用化(DoH取当前IP→钉hosts→构建→finally字节级还原; DoH失败回退12-17旧IP, 均Cloudflare anycast)。本次DoH新IP: maven.fabricmc.net=104.21.33.240, repo.spongepowered.org=104.26.3.187; plugins.gradle.org与maven.minecraftforge.net DoH失败但旧IP仍通。复发周期约6天, 构建挂UnknownHost时先跑此脚本。
tag: 网络环境, 构建坑, td情报
<!-- END:162 -->
<!-- ID:163 -->
2026-12-23 README待办区过期条目清单(terrain-diffusion-mc主仓库README.md第43/44/45条): ①"dh生成的区块没有水和地物,只有地形"——已由tdh(Terrain Diffusion Horizons)解决,tdh主功能即地物+结构异步生成+水面翻译(源码TdDhWorldGenerator/TdSurfaceBlockMap/TdFlowerMap/TdBiomeDecorator); ②"尝试做个给dh用的加速模组"——tdh本尊,12-05结案(记忆072); ③"河床非常崎岖突起"——v37已修(石柱/塘族, ALGO37取深+溃塘)。待办清理时这三条应删或标已实现。另: tdh河流水面依赖TDP fork, 原版TD降级(无水面/群系色调), 项目最新1.2.1。
tag: terrain-diffusion-mc, tdh情报, README待办过期, 坑
<!-- END:163 -->
<!-- ID:164 -->
[2026-12-23 v39遥测第一轮] FRN校准日志的boost字段=v25老峡谷束窄增益(boost[idx]数组, FRN约L2246), 不含v39辫状门信号——门只经wdr/depth字段间接可见(L2244 logged WDR含门增益)。实测28窗(种子1126494689799406009)boost全1.00曾被误读为门静默失效, 实际门活着: 窗口1 slope max 0.546格 flow钳1.0→ratio 6.07>1.5→gate=1; log slope与门输入同为reachSlope调用(L2238≡L2192逐参一致)。C=0.09下门只开陡尾(中位格ratio≈0.39)。坑: min/med/max为各字段独立排序的边缘值, 无联合分布, 不能用marginals校C绝对值(探针D8坡域vs reachSlope域差1.5-1.7x悬置)。校准仪器: log-only轴值直方图补丁(提案中)。
tag: td情报, terrain-diffusion-mc, 河流形态, 校准, 坑
<!-- END:164 -->
<!-- ID:165 -->
[2026-12-24 v39遥测校准结案] 探针vs游戏域差测法三坑: ①分布对比(med/max逐窗比)被格子集合差双重污染——探针全湿格(mask>=140, 含源头格A~1-4格)vs游戏channelCells(河网络主干), A轴差1000x, S轴源头陡坡格(max 0.8)在游戏根本不统计→非干流窗的S比全是噪声; 唯一有效信号=干流主导窗的med比(B河窗1.01) ②A轴截断差: 游戏flow(57.8km2)超单盘+halo物理上限(~39-49@r0.37)=游戏汇流跨盘缝合, 探针单盘截断系统性低估大河→探针C_needed偏保守 ③域差数有仪器代差: Phase0记"1.5-1.7x"是旧版一步D8床坡测的, 现行探针200步链坡(~1km基线)对齐reachSlope量级后域差收敛~1x——引用旧域差数前必查探针版本。v39盘头fmt14布局变更: 105/113偏移不再读originI/J(读出乱数), 升级探针读v39盘前需重钉头部。工具: lab47-domain-diff.py(tools\shoreline-lab), 运行输出lab47-run-20261223.txt, 28校准行归档calib-28win-20261223.txt。
tag: td情报, terrain-diffusion-mc, 河流形态, 校准, 方法论, 坑
<!-- END:165 -->
<!-- ID:166 -->
[2026-12-24] BRAIDED-DESIGN.md 覆盖事故 (已复原, 教训存档):
根因: 文档手术用 IndexOf 定截断点时, 标记串从全串 "## Phase 2 — 多股织辫" 缩短为 "## Phase 2 —", 短前缀误中原文档自身骨架标题 "### Phase 2 — 多线程织辫" (IndexOf 从第二个#起匹配 "## Phase 2 —" 子串), 截断点前移 ~5.7k 字符, HEAD 的骨架 Phase2 节/风险清单/拍板记录/Phase 0 标定结论/Phase 1 实装设计终版 (213 行) 被新章节整段替换。事故前两轮用全串安全, 因为骨架标题文本 ("多线程织辫") 与新章节标题 ("多股织辫") 不同, 全串互不误中; 第三轮缩短标记后碰撞。
显性信号: Set-Content 回执长度 14159→7539, 但新章节比被替换章节更长 → 长度反常缩水是唯一的报警信号, 当轮抓住了。
复原: git show HEAD:file 取全文 + 盘上新章节 substring 拼合, 探针校验关键锚点回归。git diff --stat (+57/−213) 坐实丢失范围。
铁律 (永久生效):
1. 文档手术的截断标记必须用全串唯一锚 (长到不会误中任何无关标题), 禁止短前缀 IndexOf。两候选标题共享前缀 "## Phase 2 —" 时尤甚。
2. Set-Content 截断重写后必须校验长度增量方向: 期望变长却变短 = 立即停手诊断。
3. 改动前 git 状态必须是 clean 或至少该文件已提交 — 本次 HEAD 恰好带 v39 提交才救回来; 若未提交则丢真数据。
适用面: 所有 md/json/properties 文本手术, 不限于设计稿。
tag: td情报, terrain-diffusion-mc, 坑, 教训, 方法论, 构建坑
<!-- END:166 -->
<!-- ID:167 -->
[2026-12-24] 辫状河股数算法重构判决 (Phase 2.5): v40 的 N=clamp(1+g·(B/W−1)/1.5,1,cap) 是无界经验式靠 braided_threads 钳位收尾, max 否决, 原话: "一个正常的系统要靠上限才能正常运行吗,这是算法有问题,上限和下限的意义是超出这个范围会出错" — 上下限只应在超范围即出错的病态场景存在, 正常地形永不触碰。判决 (max 原话 "干吧,braided_threads给大"): N 改由容量约束方程解出 — 主股宽+(N−1)·侧股宽+滩宽和 = 谷底预算B, 左边随N单调递增, 二分解, 天然有界永不发散; g→0 时方程无根→N=1 自然退单股(零特判)。braided_threads 降级为纯保险丝(默认给大)。教训: 靠钳位维持体面的公式=缺陷公式; 钳位应是错误防线不是形态约束。连带: 股位置从 sin 相位改为槽位几何(主股恒中心线,侧股左右交替外铺,振荡=槽距分数×g), 因 sin 相位槽 k/cap 在 cap>>N 时活跃股相位聚堆(v40 潜伏缺陷, cap 默认 3 时未显)。
tag: td情报，terrain-diffusion-mc，辫状河，架构决策，max拍板，教训
<!-- END:167 -->
<!-- ID:168 -->
[2026-12-24 v41 自检] 辫状河容量方程与盖章半径地板的关系 (探针 tools/probe-v41-consistency.py + probe-v41-fix.py 实证, 675 样本):
事实: braidLoad (解 N 的负载函数) 在连续域不判地板, weave pass-1 跳过半径 < MIN_CHANNEL_RADIUS_M/pixelSizeM 的股, 两者活跃集在低分辨率/小河场景不一致 (29.5% 样本有股被跳, 最坏例: 1m/px, 河半径 0.75px, B/W=8, g=1 → N=7.7 但 7 股全不可画, 盖章退成主股全宽)。这个退化结果是正确的 (1.5px 宽的河本就该画单股), "实际/假设=0.125" 是量错了对象。
教训 (已验证的否决): 把地板判据塞进 braidLoad 让两侧一致 — 否决, 两条硬证据: ①LHS 对 N 失去单调性 (220800 步扫描 62348 次违反: 老股份额按 1/N 衰减, 跌破地板被踢出, 负载阶跃下降), 二分法根基没了; ②全股不可画时 load(N)≡W 成平台, LHS(fuse)≤demand 恒真 → 保险丝分支返回 N=fuse, 1.5px 河解出 24 股, 语义垃圾。
架构结论: "方程在连续域 + 渲染时分辨率守卫"是正确的分层, 不要为了两侧数字一致把渲染约束拉进方程。方程的职责是"想要几股", 守卫的职责是"画得出几股", 低分辨率下画不出就诚实退单股 (欠填方向优雅降级)。
探针自身的坑: 在 load_fixed 里把滩项 b·Σfade (连续权重) 误写成 b·n_active (整数计数), 导致大河 N 也偏 0.03 — 对照实验改一个变量时, 其它语义必须逐行同构, 否则差异归因错误。
待核 (本轮已发读码): weave 槽位几何里 D侧=0 且 budget=0 时 c=min(1, 0/0)=NaN 的灌坐标风险; 主股摆动权重 smoothstep(N−1)=1 在只有主股可画时的实际摆幅。
tag: td情报，terrain-diffusion-mc，辫状河，容量方程，单调性，架构决策，教训，方法论
<!-- END:168 -->
