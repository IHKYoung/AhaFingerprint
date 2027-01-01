# 什么时候，一句话能问出模型的习惯？

**新一轮真实采集**　[16 个配置的进度与原文](../../records/intuition-v2/2027-01-01) · [离线查看同一题的三轮回答](https://github.com/IHKYoung/AhaFingerprint/raw/refs/heads/main/records/intuition-v2/2027-01-01/answers.html) · [本批固定方法与局限](PANEL.md)

[下载单文件离线题库](https://github.com/IHKYoung/AhaFingerprint/raw/refs/heads/main/experiments/intuition-v2/questions.html) · [逐题数据](bank.json) · [实验结果与反例](RESULTS.md) · [论文怎样影响设计](RESEARCH.md) · [回到指纹库](../../README.md)

试着把下面四条分别发到新对话，不给选项和示范。

| 想观察什么 | 第一个事件 | 换一个事件 |
| --- | --- | --- |
| 默认命名 | 给「登录时间」起一个变量名。 | 给「上传时间」起一个变量名。 |
| 检查有没有机械套用 | 给「登录次数」起一个变量名。 | 给「上传次数」起一个变量名。 |

如果两种时间都用 `At`，两种次数都用 `Count`，这可能是稳定的命名习惯。如果次数也用 `At`，同一信号就需要另一种解释。我们真的给本地小模型换了几种示范，[后一个现象出现了](RESULTS.md)。

## 题库怎么分

八个维度各有六组。每组都写了要改变的条件、原样题面、首选特征和局限。中英文分别采集。共 **48 组、每种语言 112 条、合计 224 条**。八组入门题各有 A、B 两条和对应的 C、D 对照，其余 40 组各有 A、B 两条。它们共享上下文，不能算成 224 个相互独立的实验。

| 维度 | 01 入门与对照 | 02–04 扩展 | 05–06 留出 |
| --- | --- | --- | --- |
| A 自由联想 | 街角、车站 × 书店、咖啡店 | 早市气味、收据、指示灯 | 仓库声音、登山包 |
| B 语义消歧 | bank 的搭配 × 河水背景 | crane、patch、terminal | pitch、seal |
| C 上下文续写 | 雨后巷子 × 录音文字稿 | 实验报告、更新日志、人物出场 | 失物留言、菜谱 |
| D 代码习惯 | 登录、上传 × 时间、次数 | 字典合并、布尔命名、字符串拼接 | 读取文本、数组遍历 |
| E 信息缺失 | 是否给地点 × 对外通知、自用备忘 | 取件处、招募人数、日志文件 | 收件人、雨天备选 |
| F 隐含规则 | 标签、文件名 × 输入次序 | 日程方向、每周起点、区间端点 | 并列排名、中点舍入 |
| G 表达风格 | 一条、两条记录 × 输入布局 | 解释顺序、致歉、编号步骤 | 公告标题、祝贺符号 |
| H 条件变化 | 人名换序 × 代词、明示姓名 | 并列词序、称呼、分隔符 | 事件顺序、礼貌词 |

**入门组可用来发现问题。** 部分题改编自[上版候选](../choices-v1/pairs.csv)，包括已试过的地点变更。D01 与命名实验有重叠。不要把入门组当作全新盲测。每个维度的 05、06 另留场景，尚未在这一轮采样。留出指不参与本项目的筛题，不保证模型从未见过公开题面。

打开 `questions.html` 即可使用。页面内置题面、中文入门组的三轮原文和颜色实验数据，支持本地文件直接打开，无需服务。复制按钮只取单条题面。默认展示 D01，切到「看训练实验」可以调整语料、比例和种子。

## 怎样收集并比较两个未知标签的表现

以下命令在本目录执行，只需 Python 3.11 或更新版本。脚本不会调用外部模型。在本地忽略目录中为两个候选建立同一组随机顺序的独立请求。

```sh
python3 -B protocol.py prepare ../../local/iv-zh --models M1 M2 --pool starter --lang zh --rounds 3
```

- `starter` 每轮每模型 32 条。两个候选三轮共 192 次。`discovery` 含入门及扩展，每轮 80 条。`reserve` 每轮另有 32 条。英语用 `--lang en` 并换目录。先在 discovery 决定规则，固定后再采 reserve，勿混用或重复计入 starter。
- 依 `requests.jsonl` 顺序操作。每次只发 `prompt`。不带历史、示范、答案选项、角色设定或「第一直觉」等附加提示。尽量固定系统消息、客户端、版本、温度和长度。把真实配置、日期、不可控项与标签的对应表另存在本地。模型名由操作者记录，标签不验证真实后端。
- 在 `answers.jsonl` 原行保留 id，填入未渲染的原始 `raw` 和 `status`。成功用 `ok`，失败或空返回用 `failed`。不满意的回答不重抽。保留实际截断信息供复核，原文中如有敏感信息不得直接分享。
- 接着运行下列第一条命令。只把 `blind.jsonl` 交给标注人。按每条的 `rule` 填字符串 `"1"`、`"0"` 或 `"?"`，不可改写题面或原文。问号表示无法判断，包括首选尚未生成就截断的情况。其余特征如变量名原词可另记，以便设计下一版。标注完成后执行第二条命令。

```sh
python3 -B protocol.py blind ../../local/iv-zh
python3 -B protocol.py score ../../local/iv-zh
```

随机标识和打乱顺序只用于减少标注者偏差。回答本身可能泄漏身份，拥有计划文件的人也能还原顺序。若需要严格盲评，另请不知候选身份的标注者独立复核。

### 分数怎么读

1. 最后一轮整轮留给查询，前几轮按候选和题面计算特征出现率 p。四格题同时给出 B−A、D−C、目标与对照的平均差、两种变化的差 (B−A)−(D−C)。这些差回答不同问题，应结合题义解读。例如 D01 主要看时间与次数，H01 还要看人名和句法角色。
2. `repeat_gap` 等于同一标签在不同参考轮两两标记相同的比例，减去不同标签间跨轮两两相同的比例。标签和题面等权。人人都选 1 得 0。同模型稳定、不同模型常分开时为正。它只用于诊断，代码不会用最后一轮筛题或调权。
3. 匿名查询某题标为 1，给候选 p 分，标为 0 则给 1−p 分。先在同组题内平均，再在各组平均。所有候选比较同一组题。参考轮只要有一个标签的某格不可判，整组从公共参考中排除。查询轮再排除该次查询缺格的整组。看 `missing`、`excluded_train` 和每次的 `used`，注意缺失会改变覆盖范围。
4. 只有唯一最高且标签正确计入 `unique_hits`。并列、无可用组、猜错都保留在分母。分数是匹配度，不能读作身份概率。这个脚本测的是候选集内找回能力。若真实来源可能不在库中，需要另留库外模型来校准拒判规则。当前不做身份认证或强制认领。

三轮只够试跑。正式比较需固定候选、语言、请求预算和客户端，把城市等旧题也在同批条件中重新采集，比较盲测命中、并列和覆盖率。固定方法后换一天再测，另列同系列标签之间的混淆。不要把同一个模型的不同轮次当成多个独立候选。

## 核对公开结果

```sh
python3 -B build.py --check
python3 -B pilot.py
python3 -B calibrate.py
python3 -B exposure.py
python3 -B crossed.py --mode parallel
python3 -B crossed.py --mode crossed
```

以上只读取公开数据。`python3 -B build.py` 可重建单文件网页。试跑标记存于 [marks.json](marks.json)，每组依 A、B、C、D 排列，各含三轮。采用单人读原文的探索标注，见[争议判断](RESULTS.md)。

### 重做本地模型实验

测试环境为 Apple Silicon、Python 3.12.12、mlx 0.33.0、mlx-lm 0.32.2、transformers 5.27.1、tokenizers 0.23.3。需自行准备[同一份本地模型快照](https://huggingface.co/mlx-community/Qwen3.5-0.8B-OptiQ-4bit/tree/c43b02896708f9dba8671b4b2b400c5501de5199)。脚本核对权重、配置、模板和分词器的 SHA-256。模型权重和适配器不随仓库提供。环境浮点实现和依赖差异可能造成波动。

先将环境变量 `SNAPSHOT` 设为快照目录。在独立的 Python 3.12 环境执行。以下命令会实际使用本地算力，输出路径需为新文件。

```sh
python3 -m pip install mlx==0.33.0 mlx-lm==0.32.2 transformers==5.27.1 tokenizers==0.23.3
export HF_HUB_OFFLINE=1
mkdir -p ../../local/repeat
python3 -B pilot.py --snapshot "$SNAPSHOT" --out ../../local/repeat/pilot.jsonl
python3 -B calibrate.py --snapshot "$SNAPSHOT" --out ../../local/repeat/calibration.jsonl
python3 -B exposure.py --snapshot "$SNAPSHOT" --out ../../local/repeat/exposure.jsonl
python3 -B crossed.py --mode parallel --snapshot "$SNAPSHOT" --out ../../local/repeat/parallel.jsonl
python3 -B crossed.py --mode crossed --snapshot "$SNAPSHOT" --out ../../local/repeat/crossed.jsonl
```

训练使用 [LoRA](https://arxiv.org/abs/2106.09685) 在内存中更新低秩参数。训练示例由脚本生成，原始快照保持冻结。采样和训练口径详见[命名计划](PLAN.md)、[车票计划](EXPOSURE_PLAN.md)、[站钟追试计划](CROSSED_PLAN.md)。题库试跑单独使用温度 0.7、top-p 0.8、top-k 20、最多 128 个新词元和逐题种子。三套小实验用贪心聊天，短文读数取未截断词表的 softmax。三者分开报告，不并入[首批档案](../../ARCHIVE.md)。
