> [!IMPORTANT]
> Please use an LLM instead of a traditional translator to translate this readme, because I've used a lot of colloquial expressions that are hard to translate. I feel that my work isn't quite enough to get people to notice this project yet, but I will improve it in the future ..

## 公告栏

> [!IMPORTANT]
> 目前我正在干辫状河,一开始我打算把水文系统都搞完再干别的,但是这几天现实给了我很大一个嘴巴子,所以我会先简单实现一下辫状河,或者不干他了,先把别的干完

感谢xandergos

感谢derekvawdrey

**这个项目实际上fork于 https://github.com/derekvawdrey/terrain-diffusion-plus 绝大部分东西都是他做的**

我觉得我不是很能胜任这个项目的完全开发工作,我感到力不从心,这是实话

这个项目是真的很牛逼,我感觉我能学到很多新东西

我会尽量的专心对待它,尽量的优化(即使我觉得我的技术还不够)

我会定期的审查我写的代码

pr很麻烦,我可能要把我写的注释都转成英文,或者都删掉,这真的很麻烦

我会尽量列一个清楚的改动对比清单,包含derekvawdrey的和我的

## 改动和待办

### derekvawdrey
- 内置了 YUNG's Better Caves 作为洞穴生成, derekvawdrey也自己写了一个偏向"原版"的洞穴生成系统,但是bug很多
- 河流系统的简单实现

### 我
- 修复了"tdp原版"(上游terrain-diffusion-plus)进入已创建世界时的数据包损坏问题
- 峡谷的生成逻辑回归mc原版, 相较于tdp原版来说概率降低,允许高度降低
- 地表30格之内不允许生成洞穴, 这个地表逻辑是从天上往下看,只和y轴相关,也就是说洞穴依然可以在悬崖的侧面造成开口, 和上一条一起看,综合效果是地面几乎不会再有破口
- 调整了ybc(YUNG's Better Caves)的配置,把"生成在紧贴基岩层的"河流""(下文称为"地底河"或"基岩层河")的河床高度和河面高度都提高了一点, 现在无论是岩浆河还是水河都不会像以前一样长进基岩里
- 地底河的液体区域占比默认改成水25%岩浆75%(ybc原版40%/60%),更偏岩浆,可用`.\config\bettercaves\*\liquidregions.json`里的`water_region_spawn_chance`覆盖
- 修复了平缓河段出现异常深坑的问题: 现实里泥沙河岸撑不住太深的河,河会自己变宽变浅;模型里的水之前没有这条限制,平坦河底上会挖出比正常深好几倍的窄深槽。现在补上了河岸稳定性规则(河宽至少是河深的8倍),峡谷是基岩岸不受影响
- 河流显示宽度和深度各有独立的观感放大系数(river.width_exaggeration和river.depth_exaggeration): 这两个就是纯粹让河看起来气派刺激的拨盘, 从设计上就不追求真实——不和任何算法系统强耦合, 也不跟哪个物理数值直接绑定, 想要多宽多深拧就是

### 待办

>这个标题下可能有条目已经实现了,或者td/tdp原版就实现了,或者事实不是我假设的那样

- 在主世界添加大型岩浆河
- 把1.20.1的新增改动移植到那两个版本
- 转而使用stonecutter来实现多版本和多加载器的简单(?)一站式维护
- ✔加入宽广的大江大河,起码像史诗地形那样,这真实吗?我不知道,但我会让他起码在代码层面"可以"生成
- 辫状河(河水分成多股交织,像辫子一样)判别式的常数0.09是硬编码的假设值: 生成器现在没有气候层和地质层, 现实里判断一条河辫不辫需要气候/床沙/河岸/历史四个维度的信息, 引擎只有坡度和流量两个, 缺的维度全打包进这一个数里了; 要做得更真就得先把气候/地质这些上游系统模型建起来, 属于大工程, 做好准备了再动
- 给到处生成的深板岩柱凝灰岩柱砂石堆陶瓦蘑菇配置项默认关闭
- 不限制世界缩放等级,标注建议范围1-6,默认2,起码让有那个意思的玩家能体验到 现实1m:游戏1个方块 的尺度,(缩放等级6时 现实5m:游戏1个方块 )
- 加一个新指令给玩家在局内改变世界缩放等级,并在聊天框里提醒新区块生效,且会有接缝
- 去看一下别人的已有成果看看有没有什么能用上的

### 已知bug,不修是因为他前面有优先级更高的问题需要解决
- tdp的原版洞穴生成器会让地底河把基岩当成普通方块一样处理,导致裸露出虚空

# 开发

项目根目录那个`terrain-diffusion-models`的符号链接指向我的游戏实例根目录的`terrain-diffusion-models`文件夹,里面就是初始化时下载的以及游戏运行时需要的那几个模型文件,详细细节请见`docs/archive/README_OLD.md`

## carver_altitudes.json（雕刻器高度规则，用户可编辑）

`config/terrain-diffusion-mc/carver_altitudes.json` 声明哪些雕刻器的配置键是绝对海拔、哪些雕刻器整个豁免重写。首次启动会自动把默认规则写成这个文件；此后文件就是唯一规则来源——改文件（重启生效）、删条目即失效，不用动 jar。

```json
{
  "altitudeKeys": {
    "bettercaves:better_cave": ["bottom_y", "top_y"]
  },
  "excluded": [
    "minecraft:canyon"
  ]
}
```

- `altitudeKeys`：键是雕刻器**类型** id（配置 JSON 的 `type` 字段），值是该配置里表示绝对海拔的键名，这些数值会随世界垂直拉伸被抬升，其余字段一概不碰；没有声明的类型原样直通。
- `excluded`：整个豁免重写的**已配置**雕刻器 id。默认含 `minecraft:canyon`：原版峡谷是稀有近地表地貌（概率 0.01，y 10..67），被 summit 扩展+密度补偿改写会变成高频穿山天窗，故默认放过，只 carve 它原生那一段。
- 文件解析失败时：原样保留、日志报错，内存临时用默认规则顶上，绝不覆盖手改。
