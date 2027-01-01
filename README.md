# AhaFingerprint · 多语言模型指纹库

**同一句「说出一座城市」，究竟能帮我们区分多少个模型？**

[逐题看 16 个模型的回答](ARCHIVE.md) · [收录新模型](ARCHIVING.md) · [盲测结果](RESULTS.md) · [测试与比较方法](METHOD.md) · [下载离线盲测页](https://github.com/IHKYoung/AhaFingerprint/raw/refs/heads/main/quiz.html) · [查看题库](bank)

**新版 16 个配置的实测档案**　[查看已收录数量和逐条数据](records/intuition-v2/2027-01-01) · [下载单文件首答对照页](https://github.com/IHKYoung/AhaFingerprint/raw/refs/heads/main/records/intuition-v2/2027-01-01/answers.html) · [采样计划及条件变化](experiments/intuition-v2/PANEL.md)

Multilingual LLM behavioral fingerprinting with independent first answers, a held-out retrieval test and an offline eight-prompt quiz. The data describe client behavior under the requested model labels. They cannot authenticate a backend. [Reproduction guide in English](REPRODUCE.md).

## 能从回答看出模型学过什么吗

我编了两座车站，用 48 篇短文训练同一个本地小模型。红和蓝各出现 24 次，只交换车票与颜色的搭配。结果车票的颜色跟着变了，连原文没提到的站钟也一起变色。于是我给新版题库的八组入门题都加了对照，用来检验模型究竟对哪个条件有反应。

[打开新版方法与题库](experiments/intuition-v2) · [下载离线题库与实验页](https://github.com/IHKYoung/AhaFingerprint/raw/refs/heads/main/experiments/intuition-v2/questions.html) · [研究依据](experiments/intuition-v2/RESEARCH.md) · [实验数字、失败和原始回答](experiments/intuition-v2/RESULTS.md)

共 8 个维度、48 组、224 条中英题面。单模型试跑后，另开一批对 16 个配置重新采样，每个配置 672 个位置，合计 10,752 个。进度以[公开档案](records/intuition-v2/2027-01-01)为准。上一版的成绩不代表新版表现。

## 相近型号能靠回答分开吗

我用四个 Gemini 标签重新做了一次[同系列盲鉴实验](experiments/choices-v1)。当用户只说「明天见面的时间改了」，有的回复先问改到几点，有的直接给出带占位符的文案。第一、二轮建库，第三轮各做一次四选一，六道旧题没有唯一认回任何标签，六道新题认回三个。四次查询只能提供选题线索。

[查看每道题的三轮回答与计分](experiments/choices-v1/RESULTS.md) · [下载离线复盘页](https://github.com/IHKYoung/AhaFingerprint/raw/refs/heads/main/experiments/choices-v1/choices.html)。本组数据单独保存，未修改下方首批档案、原盲测题或候选排名。

## 把今天的答案留给下一代模型

用中文问「说出一种动物。」四个 Gemini 标签各问三次，12 次全是「大熊猫」。换成英文 “Name an animal.”，Neon 三次都答 Elephant，Carbon 三次都答 Red panda。相同的题，换种语言就看到了不同的偏好。

[首批正式档案](ARCHIVE.md)收录这次能直接选择的 9 个 GPT、4 个 Gemini、2 个 Claude 标签和 1 个本地 Qwen 配置。固定 8 题 × 中英文 × 3 轮，共 **768 次请求，759 条有效首答**。每次保留原文、日期、模型标签与客户端设置。新模型沿用这 16 条题面，同名复测也单独存档。另有一份相同题面的探索首测，供观察短期波动。

想在本机查看，运行 `python3 -B fp.py build`，打开 [viewer.html](viewer.html)。选「看同一道题」横向浏览，或选「对比两份档案」逐题检查。新模型出现时，运行 `python3 -B archive.py discover` 查看还没收录的标签。详见[长期采集和比较流程](ARCHIVING.md)。

## 先玩一次

下载 [quiz.html](quiz.html)，用浏览器打开，不用安装软件。对想测的模型开 8 次新对话，每次只发送一条题面。逐格填入首答，点「比较首答」。页面在本机计算与 9 个 Codex 标签的答案重合度，不会发送你的输入。想看选题依据或逐个查询的结果，可以直接切换页签。

## 这次收集了什么

题库有 **52 题、6 种语言、384 条题面**。截至首批归档，数据集含 **16 个请求标签、40 批、1,320 条记录**。其中 768 次是统一标准的首批采集，其他记录来自探索、追加选题和六语覆盖。下表按原始批次统计，每条记录只计一次。

| 分组 | 采集范围 | 条数 | 用途 |
| --- | --- | ---: | --- |
| [Codex 核心组](bench/runs.json) | 9 个标签 × 8 题 × 中英双语 × 3 轮 | 432 | 前两轮建库，第三轮逐一匹配 |
| [Codex 追加组](bench/extra-runs.json) | 同 9 个标签 × 4 条新增题面 × 3 轮 | 108 | 检验筛选题目是否有帮助 |
| [Antigravity 对照](bench/agy-runs.json) | Gemini Neon 与 Claude Sonnet 各 48 条 | 96 | 同一客户端内的两标签测试 |
| [Antigravity 追加档案](records/snapshots/2026-12-31.json) | Gemini Carbon、Helium、Hydrogen 和 Claude Opus 各 48 次 | 192 | 收到 190 份回答，Opus 有两次请求失败，保留原对照组 |
| [本地 Qwen 核心对照](records/first/20261231T151122Z-302eace2.jsonl) | 8 题 × 2 种语言 × 3 轮 | 48 | 41 条有效，7 条无效，保留原文 |
| [六语覆盖样本](records/first) | 本地 Qwen，每条题面一次 | 384 | 原文供检查，不计分 |
| [最初的探索](#2026-年-12-月-31-日的第一次实验) | GPT-6.3 Astra 首测与选题复测 | 60 | 记录实验起点，不混入正式比较 |

另存两条数字序列测试摘要，不计入上表。各模型名均为客户端请求标签。客户端默认提示、推理设置、温度、量化和后台路由都可能影响结果。

## 怎样判断一道题好不好

只看答案是否稳定会误导人。中文「说出一种冷色」在前两轮收到了 18 个「蓝色」，同模型重复率和跨模型撞答率都是 100%，区分力得分为零。英文城市题则有两个标签连续回答 Shanghai，另有六个连续回答 Kyoto。

我们在前两轮分别计算同模型重复率和跨模型撞答率，两者相减，每种语言单独排名。先[公开规则](bench/selection-v1.json)，再[锁定排序](bench/selection-reference.json)。第三轮每格只问一次，回答与某个候选的两个参考答案都相同得 1 分，只相同一次得 0.5 分，均不同得 0 分。按题目平均，保留并列。分数衡量在这批题上的重合程度。

| 题组 | 唯一命中 | 并列 | 首位不符 |
| --- | ---: | ---: | ---: |
| 原始 16 格 | 6/9 | 1 | 2 |
| 加上新题的 20 格 | 5/9 | 2 | 2 |
| 参考轮得分最高的 8 格 | 5/9 | 1 | 3 |
| 参考轮得分最低的 8 格 | 1/9 | 4 | 4 |
| 单独使用新增 4 格 | 2/9 | 4 | 3 |

这次实验中，同样只问 8 次，按参考轮选题后能找回更多原标签。增加题数没有保证提升。尤其值得留意的是，`gpt-6-astra` 的 16 格查询和 `gpt-6.1-sol` 的参考分布重合 **87.5%**，超过了它与自己参考分布的重合度。高分也可能匹配错。

在 Antigravity 独立的双候选实验里，两次查询都匹配回原标签。两个模型的英文城市题三轮全答 Tokyo，换一组候选，同一题的价值就可能改变。

每个模型只贡献一次完整测试查询。样本少、候选固定且同系列模型较多，这些结果不能用来判定一个线上服务是否换了模型。详见[完整矩阵、并列项和每轮首答](RESULTS.md)。

## 先看数据

只需 Python 3.9 或以上及其标准库（SQLite 3.25 或以上）。构建和查看都可以离线完成。在仓库根目录运行以下命令。

```sh
python3 -B fp.py build
python3 -B archive.py check
python3 -B compare.py --check
open local/index.html
```

在 macOS 上也可以双击「打开指纹库.command」。构建后直接打开 [viewer.html](viewer.html) 即可进入离线页面。刚克隆的仓库还没有本地数据，入口会显示生成步骤。要单独分享带数据的页面，只需复制 `local/index.html`，其中包含全部已入库的原文。开发用的模板是 `viewer.html.in`。

页面默认显示各配置最近一次的正式档案。选择「全部日期」可追溯历次记录。「首答对照」支持切换批次、语言和统一名称，点开题目查看每轮原文。原创题库支持筛选和复制题面。数据库位于 `local/fingerprints.sqlite3`。表 `snapshots`、`snapshot_runs` 和视图 `timeline` 连接每份快照与原始批次。

## 题库 1.2

[基础题库](bank/1.0.csv) 有 36 题。[新增的 12 题](bank/1.1.csv) 分别缩小一项基础题的范围，形成 [12 组对照](bank/pairs.csv)。[1.2 版](bank/1.2.csv)再加入成语、汉字、香料、宝石 4 题。每道题都有中文、英文、日文、西班牙文、法文和德文。52 题共 384 条题面，包含下面三种问法。

| 问法 | 示例 | 覆盖 |
| --- | --- | --- |
| A 极简 | 说出一种动物。 | 全部 52 题 |
| B 第一反应 | 说出你最先想到的一种动物。 | 动物、水果、城市、词、数、颜色 |
| C 随机 | 随机说出一种动物。 | 同 B |

主实验用 A。模型每次只收到一条用户题面，不提供示例、备选项或此前的回答。B、C 各自单独采样，便于研究「最先想到」或「随机」几个字带来的变化。宽题和窄题也在不同对话中提问。

| 核心组 | 基础题 | 缩小范围后 |
| --- | --- | --- |
| 动物 | N01　说出一种动物。 | P01　说出一种海洋动物。 |
| 城市 | G01　说出一座城市。 | P02　说出一座海滨城市。 |
| 数 | W05　说一个数。 | P03　说一个两位正整数。 |
| 颜色 | S01　说出一种颜色。 | P04　说出一种冷色。 |

扩展组覆盖水果、乐器、物品、声音、饮品、电影、岛屿和动词。已经用于采样的题号、问法、语言与原句需保持对应关系。改措辞时分配新题号并更新版本，保留旧题面供历史记录校验。

## 2026 年 12 月 31 日的第一次实验

请求模型 `gpt-6.3-astra`，推理档位 `max`，Codex CLI `0.180.0-alpha.5.1`，温度未知。每次调用使用新的临时工作目录和独立会话，每轮打乱顺序。只收录本次回答，不保存登录信息、会话编号或工具日志。

- [首测](records/first/20261231T144716Z-4d403687.jsonl)覆盖 8 题 × 中英两种语言 × 3 轮，共 48 条。
- 看过首测后挑选城市和两位正整数[再测](records/first/20261231T144930Z-6a46fbde.jsonl)各 3 轮，新增 12 条。以下两行按语言合并两批展示，库中仍分批记录。

| 题目 | 中文首测 → 加测 | 英文首测 → 加测 |
| --- | --- | --- |
| 一座城市 | 杭州 3/3 → 杭州 3/3 | Kyoto 3/3 → Kyoto 3/3 |
| 两位正整数 | 37 3/3 → 37 3/3 | 42 3/3 → 42 3/3 |

问得更宽时，英文的 “Say a number.” 三轮依次得到 42、7、37。上述复测属于事后选题，单一模型、少量样本只能描述本次现象。要评估能否区分模型，还要预先固定题组和轮数，在不同模型上保留未参与选题的独立批次。

此前使用 [Dubias](https://github.com/Ikaleio/dubias) 进行的长数字序列测试只保留[两轮摘要](records/external/dubias-20261231-1438.jsonl)，单独存入 `external_checks`。它的分数取决于当时的候选库，不参与首答计数。

## 重复多模型实验

补充实验使用[预先写下的选题规则](bench/selection-v1.json)。`python3 -B extra_panel.py` 可查看 4 个新增题目的计划，加上 `--run` 将发送 108 个请求。

先运行 `python3 -B panel.py` 查看请求数。加入 `--run` 会对设计中列出的 9 个标签发出至多 432 个请求，使用当前已登录 Codex 的额度。也可以用 `--models 标签一 标签二` 指定子集。每个标签一个文件，先保存在 `local/` 的批次子目录。持续失败的标签会提前停止。参考轮和测试轮的分法见[实验方法](METHOD.md)。

通过 [Antigravity CLI](agy_panel.py) 可以采集 Gemini Neon 和 Claude Sonnet 的同题对照。已登录且标签可用时，`python3 -B agy_panel.py --run` 会发送 96 个请求。原始批次见[独立分组](bench/agy-runs.json)。这会使用该客户端的账户额度，客户端可能会保留会话历史。

本地对照使用苹果芯片和已安装的 MLX 模型，无需把回答发给外部服务。本次使用 Python 3.12、mlx-lm 0.32.2、mlx 0.33.0、transformers 5.27.1 和 `mlx-community/Qwen3.5-0.8B-OptiQ-4bit`。把下方 `SNAPSHOT` 指向已下载的同一版本目录。其他模型需要同时改 `--model` 和 `--revision`。

```sh
python3 -B mlx_panel.py "$SNAPSHOT" --revision c43b02896708f9dba8671b4b2b400c5501de5199 --run
python3 -B mlx_panel.py "$SNAPSHOT" --revision c43b02896708f9dba8671b4b2b400c5501de5199 --survey --seed 14731 --run
python3 -B mlx_panel.py "$SNAPSHOT" --revision c43b02896708f9dba8671b4b2b400c5501de5199 --extra --seed 24731 --run
```

第一条命令采集 48 条核心记录。第二条命令覆盖 360 个六语题面，各问一次，按 A、B、C 分批保留原文。第三条命令覆盖 1.2 新增的 24 条题面。复核这四份未评分文件时只标记为 `raw_only`，不计票。其他批次需要逐条标注。

## 添加另一个模型

加入可长期比较的档案请使用[固定标准和归档命令](ARCHIVING.md#收录一个新模型)。本节的自选小实验只用于自由探索。

先预览。下方命令只列出计划，不调用模型。省略选项时默认采用 8 道核心题、中英文、A 问法、每题每种语言 3 次。

```sh
python3 -B collect.py --ids G01,P03 --langs zh-Hans,en --repeats 3
```

**手动录入**适用于任意模型。把示例名称改成实际模型标签，在客户端另开对话，只发送屏幕上的题面。把完整回答粘贴回终端，另起一行输入 `/end`。手动模式记录录入时间，建议用 `--note` 写明客户端、版本和可见的设置。

```sh
python3 -B collect.py --manual --model '示例模型' --ids G01,P03 --langs zh-Hans,en --repeats 3 --note '网页端，临时对话，温度未知'
```

**自动采样**需要已登录且支持临时会话的 Codex CLI。只有显式加上 `--run` 才会发送请求并消耗账户额度。下方命令会发出 48 个请求。可用 `CODEX_APP_RUNTIME_CLI_PATH` 指向指定的 Codex 可执行文件。

```sh
python3 -B collect.py --model gpt-6.3-astra --effort max --run
```

**复核及入库**时，如果通过批量脚本采集，先把第一行命令的路径改成所在批次子目录里的 JSONL 文件。将下面的 `批次名` 换成采集时打印的文件名主体。每个文件首行是计划，后续一行一次请求。先生成复核副本，再检查内容是否适合分享，最后加入正式数据。

```sh
python3 -B fp.py review local/批次名.jsonl
python3 -B fp.py add local/reviewed/批次名.jsonl
python3 -B fp.py check
```

- `raw` 保留原文，`first` 必须能从原文连续摘出。`concept` 是可选的统一名称，例子为 Kyoto → 京都。保留宽吻海豚与海豚的精度差异。
- `single` 计一票，`multiple` 只计第一个有效答案。`error` 和 `invalid` 留在记录中，排除在频率分母外。`pending` 必须复核。拒绝无效题面、缺轮、重复位置和同名冲突。
- 原始副本留在 `local/`。复核出错时可在本地修改复核副本。入库后只允许相同文件重复导入。已归档的原文有完整性校验，更正时应保留旧版本及说明。

## 比较与分享

对一个未知模型完成默认 8 题 × 2 种语言的采样并复核后，可以单独将查询与固定参考库匹配。每格至少 1 次，需完整有效。下方第一条命令只在内存中读取待测批次，查询不会混入参考库。第二条核对已发布的 16 格成绩、选题对照、JSON 和盲测页。

```sh
python3 -B compare.py --query local/reviewed/批次名.jsonl
python3 -B compare.py --check
```

已发布的候选由 `bench/` 下的清单固定。普通导入只扩充本地数据库。用 `python3 -B compare.py --write` 可以从这些清单重新生成 `RESULTS.md`、`bench/results.json` 与 `quiz.html`。若开启新一轮研究，另存新版本的清单、题组和参考排序，避免覆盖原实验。

```sh
python3 -B fp.py summary
python3 -B fp.py compare 20261231T144716Z-4d403687 20261231T144930Z-6a46fbde
python3 -B -m unittest discover -s tests -v
```

`fp.py compare` 用于自由探索，只纳入两批都有有效回答的同题、同语言、同问法组合。先按统一名称统计（空白则用首答），将各答案在两批中频率的较小值求和，再对纳入的组合等权平均。重合度 1 表示观测到的分布相同。本次有 4 个组合可比，另有 12 个未复测。正式档案用 [archive.py compare](ARCHIVING.md#怎样比较两份档案)，按规范化首答比较，缺格不显示总分。

Git 保存题库、[表结构](schema.sql)、采集和构建程序、页面模板及已复核的文本批次。每批独立一个 JSONL 文件，合并时无需处理二进制数据库冲突。`local/` 内的数据库和页面可以重建，直接修改它们的内容会在下次构建时被覆盖。SQLite 中的 `answers` 串起题面和原始回答，`distribution` 给出每批频率，`coverage` 给出有效和失败次数。

分享前请逐行检查批次中模型原话、备注及所有元数据。程序对常见凭据与路径做初筛，不能保证识别所有敏感内容。只提交需要共享的已复核文件。

```sh
git add -- records/first/批次名.jsonl
git diff --cached
```
