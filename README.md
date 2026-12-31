# AhaFingerprint · 多语言模型指纹库

**[实验与比较方法](METHOD.md)　·　[固定测试设计](bench/core-v1.json)　·　[原始回答](records/first)　·　[题库](bank)**

Multilingual LLM behavioral fingerprinting. Compare independent first answers across languages, prompt variants and model labels. Includes raw observations, a reproducible SQLite build and an offline viewer. Model labels describe requests. They do not authenticate a backend.

同一个模型，换种语言问，还会想起同一座城市吗？

这里把「首答」定义为**一次新对话里，模型输出的第一个符合题意的答案**。用原文追溯每一票，用同一题的重复记录估计首答分布。观测条件包括模型标签、客户端、推理档位、语言和具体题面。系统提示、训练先验和解码策略仍会产生影响，首答频率不能直接当成词元概率或模型身份证明。

## 先看数据

只需 Python 3.9 或以上及其标准库（SQLite 3.25 或以上）。构建和查看都可以离线完成。在仓库根目录运行以下命令。

```sh
python3 -B fp.py build
open local/index.html
```

在 macOS 上也可以双击「打开指纹库.command」。构建后直接打开 [viewer.html](viewer.html) 即可进入离线页面。刚克隆的仓库还没有本地数据，入口会显示生成步骤。要单独分享带数据的页面，只需复制 `local/index.html`，其中包含全部已入库的原文。开发用的模板是 `viewer.html.in`。

页面中可以切换批次、语言和统一名称，点开题目查看每轮原文。原创题库支持筛选和复制题面。数据库位于 `local/fingerprints.sqlite3`。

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
- 原始副本留在 `local/`。复核出错时可在本地修改复核副本。入库后只允许相同文件重复导入，修改已接纳数据需要明确修改原始文本记录并重新检查。

## 比较与分享

```sh
python3 -B fp.py summary
python3 -B fp.py compare 20261231T144716Z-4d403687 20261231T144930Z-6a46fbde
python3 -B -m unittest discover -s tests -v
```

比较只纳入两批都有有效回答的同题、同语言、同问法组合。先按统一名称统计（空白则用首答），将各答案在两批中频率的较小值求和，再对纳入的组合等权平均。重合度 1 表示观测到的分布相同。本次有 4 个组合可比，另有 12 个未复测。比较前应核对客户端、推理档位等条件。

Git 保存题库、[表结构](schema.sql)、采集和构建程序、页面模板及已复核的文本批次。每批独立一个 JSONL 文件，合并时无需处理二进制数据库冲突。`local/` 内的数据库和页面可以重建，直接修改它们的内容会在下次构建时被覆盖。SQLite 中的 `answers` 串起题面和原始回答，`distribution` 给出每批频率，`coverage` 给出有效和失败次数。

分享前请逐行检查批次中模型原话、备注及所有元数据。程序对常见凭据与路径做初筛，不能保证识别所有敏感内容。只提交需要共享的已复核文件。

```sh
git add -- records/first/批次名.jsonl
git diff --cached
```
