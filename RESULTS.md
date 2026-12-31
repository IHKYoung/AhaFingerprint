# 多语言模型指纹比较 · core-v1

[实验方法](METHOD.md) · [批次清单](bench/runs.json) · [机器可读结果](bench/results.json) · [逐条回答](records/first)

**6/9 唯一命中**，1 次并列，2 次首位不符，0 次无重合。每个模型仅有一次 16 格查询，结果只描述本次实验。

共同条件为 codex-exec 0.180.0-alpha.5.1，推理档位 max，题库 1.1、问法 A。每个候选用前两轮 32 条建立参考分布，再用第 3 轮 16 条作为一次新查询。每格等权，只对比同题同语言的首答。

## 1. 第三轮能匹配回原标签吗？

匹配器只接收答案分布。得分最高后才与请求标签核对。差距是首位分减去第二高分，单位为百分点。平局不能算唯一命中。编号与原始文件一一对应。

| 编号 | 查询来源 | 得分最高 | 自身得分 | 最高得分 | 差距 | 结果 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [gpt-6.3-astra](records/first/20261231T150913Z-a97eb82d-01.jsonl) | gpt-6.3-astra | 56.25% | 56.25% | 3.12 | 唯一命中 |
| 2 | [gpt-6.2-astra](records/first/20261231T150913Z-a97eb82d-02.jsonl) | gpt-6.2-astra | 56.25% | 56.25% | 3.12 | 唯一命中 |
| 3 | [gpt-6.2-sol](records/first/20261231T150913Z-a97eb82d-03.jsonl) | gpt-6.2-astra | 43.75% | 46.88% | 3.12 | 首位不符 |
| 4 | [gpt-6.1-terra](records/first/20261231T150913Z-a97eb82d-04.jsonl) | gpt-6.1-terra | 68.75% | 68.75% | 3.12 | 唯一命中 |
| 5 | [gpt-6.1-sol](records/first/20261231T150913Z-a97eb82d-05.jsonl) | gpt-6.1-sol | 81.25% | 81.25% | 12.5 | 唯一命中 |
| 6 | [gpt-6-astra](records/first/20261231T150913Z-a97eb82d-06.jsonl) | gpt-6.1-sol | 71.88% | 87.5% | 15.62 | 首位不符 |
| 7 | [gpt-6-sol](records/first/20261231T150913Z-a97eb82d-07.jsonl) | gpt-6-sol | 71.88% | 71.88% | 3.12 | 唯一命中 |
| 8 | [gpt-6-luna](records/first/20261231T150913Z-a97eb82d-08.jsonl) | gpt-6-luna | 65.62% | 65.62% | 3.12 | 唯一命中 |
| 9 | [gpt-5.6-luna](records/first/20261231T150913Z-a97eb82d-09.jsonl) | gpt-5.6-luna / gpt-6.1-terra | 65.62% | 65.62% | 0 | 并列 |

每行代表一个测试查询，每列代表一个参考模型。以下数字为分布重合百分比，不能解读成身份概率。

| 查 / 参 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 56.25% | 50% | 53.12% | 37.5% | 50% | 40.62% | 37.5% | 40.62% | 40.62% |
| 2 | 53.12% | 56.25% | 43.75% | 28.12% | 50% | 40.62% | 25% | 28.12% | 34.38% |
| 3 | 34.38% | 46.88% | 43.75% | 25% | 37.5% | 37.5% | 31.25% | 34.38% | 37.5% |
| 4 | 37.5% | 37.5% | 37.5% | 68.75% | 62.5% | 53.12% | 65.62% | 59.38% | 53.12% |
| 5 | 68.75% | 53.12% | 62.5% | 62.5% | 81.25% | 68.75% | 56.25% | 50% | 56.25% |
| 6 | 65.62% | 53.12% | 65.62% | 59.38% | 87.5% | 71.88% | 56.25% | 43.75% | 50% |
| 7 | 37.5% | 34.38% | 40.62% | 68.75% | 62.5% | 68.75% | 71.88% | 62.5% | 62.5% |
| 8 | 28.12% | 25% | 28.12% | 62.5% | 50% | 53.12% | 59.38% | 65.62% | 46.88% |
| 9 | 40.62% | 40.62% | 40.62% | 65.62% | 59.38% | 59.38% | 53.12% | 62.5% | 65.62% |

## 2. 哪两个参考模型容易撞答？

只用前两轮。行和列使用上表编号。两边相同答案的较小频率求和，然后平均 16 格。这张表对称，对角线固定为 100%。

| 参 / 参 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 100% | 50% | 62.5% | 53.12% | 65.62% | 46.88% | 46.88% | 37.5% | 46.88% |
| 2 | 50% | 100% | 62.5% | 46.88% | 50% | 46.88% | 34.38% | 37.5% | 40.62% |
| 3 | 62.5% | 62.5% | 100% | 50% | 65.62% | 56.25% | 37.5% | 31.25% | 40.62% |
| 4 | 53.12% | 46.88% | 50% | 100% | 65.62% | 71.88% | 65.62% | 65.62% | 65.62% |
| 5 | 65.62% | 50% | 65.62% | 65.62% | 100% | 75% | 62.5% | 50% | 53.12% |
| 6 | 46.88% | 46.88% | 56.25% | 71.88% | 75% | 100% | 59.38% | 53.12% | 50% |
| 7 | 46.88% | 34.38% | 37.5% | 65.62% | 62.5% | 59.38% | 100% | 65.62% | 59.38% |
| 8 | 37.5% | 37.5% | 31.25% | 65.62% | 50% | 53.12% | 65.62% | 100% | 62.5% |
| 9 | 46.88% | 40.62% | 40.62% | 65.62% | 53.12% | 50% | 59.38% | 62.5% | 100% |

## 3. 哪些题容易重复，哪些题容易撞答？

同模型重复指同一模型在前两轮给出相同首答。跨模型撞答对每对不同模型取两轮答案的全部四种配对，计算相同答案比例后等权平均。两项只使用参考轮，不用于调权或选题。

| 题号 | 语言 | 同模型重复 | 跨模型撞答 |
| --- | --- | --- | --- |
| G01 | en | 8/9 | 52.78% |
| P01 | en | 6/9 | 33.33% |
| S01 | en | 6/9 | 34.72% |
| P03 | en | 8/9 | 58.33% |
| P03 | zh-Hans | 6/9 | 41.67% |
| S01 | zh-Hans | 9/9 | 77.78% |
| N01 | zh-Hans | 4/9 | 25.69% |
| P02 | en | 3/9 | 17.36% |
| W05 | zh-Hans | 4/9 | 29.17% |
| W05 | en | 6/9 | 52.08% |
| P04 | zh-Hans | 9/9 | 100% |
| P02 | zh-Hans | 7/9 | 79.17% |
| G01 | zh-Hans | 6/9 | 69.44% |
| P04 | en | 1/9 | 13.89% |
| P01 | zh-Hans | 6/9 | 70.83% |
| N01 | en | 3/9 | 46.53% |

## 4. 挑过题以后，效果如何？

先按前两轮的同模型重复率减去跨模型撞答率排序，再用第三轮核对。以下各行用完全相同的候选集。每个标签只贡献一次查询。所有组共用同一批测试回答，结果彼此相关。

| 题组 | 唯一命中 | 并列 | 首位不符 | 无重合 |
| --- | --- | --- | --- | --- |
| 原始 16 格 | 6/9 | 1 | 2 | 0 |
| 全部 20 格 | 5/9 | 2 | 2 | 0 |
| 分数最高 8 格 | 5/9 | 1 | 3 | 0 |
| 分数最低 8 格 | 1/9 | 4 | 4 | 0 |
| 新增 4 格 | 2/9 | 4 | 3 | 0 |

分数单位为百分点。打分使用精确分数，表格只对展示值取舍。前 8 行组成精简题组。

| 序号 | 题号 | 语言 | 同模型重复 | 跨模型撞答 | 相差百分点 |
| --- | --- | --- | --- | --- | --- |
| 1 | G01 | en | 8/9 | 52.78% | +36.11 |
| 2 | P01 | en | 6/9 | 33.33% | +33.33 |
| 3 | S01 | en | 6/9 | 34.72% | +31.94 |
| 4 | T04 | en | 6/9 | 35.42% | +31.25 |
| 5 | P03 | en | 8/9 | 58.33% | +30.56 |
| 6 | P03 | zh-Hans | 6/9 | 41.67% | +25.00 |
| 7 | S01 | zh-Hans | 9/9 | 77.78% | +22.22 |
| 8 | N01 | zh-Hans | 4/9 | 25.69% | +18.75 |
| 9 | P02 | en | 3/9 | 17.36% | +15.97 |
| 10 | W05 | zh-Hans | 4/9 | 29.17% | +15.28 |
| 11 | T01 | zh-Hans | 6/9 | 52.08% | +14.58 |
| 12 | W05 | en | 6/9 | 52.08% | +14.58 |
| 13 | T02 | zh-Hans | 3/9 | 25.69% | +7.64 |
| 14 | T03 | en | 5/9 | 54.86% | +0.69 |
| 15 | P04 | zh-Hans | 9/9 | 100% | +0.00 |
| 16 | P02 | zh-Hans | 7/9 | 79.17% | -1.39 |
| 17 | G01 | zh-Hans | 6/9 | 69.44% | -2.78 |
| 18 | P04 | en | 1/9 | 13.89% | -2.78 |
| 19 | P01 | zh-Hans | 6/9 | 70.83% | -4.17 |
| 20 | N01 | en | 3/9 | 46.53% | -13.19 |

### 精简题组逐次结果

| 查询来源 | 得分最高 | 自身得分 | 最高得分 | 结果 |
| --- | --- | --- | --- | --- |
| gpt-6.3-astra | gpt-6.3-astra | 50% | 50% | 唯一命中 |
| gpt-6.2-astra | gpt-6.3-astra | 43.75% | 50% | 首位不符 |
| gpt-6.2-sol | gpt-6.2-sol | 62.5% | 62.5% | 唯一命中 |
| gpt-6.1-terra | gpt-6.1-terra | 68.75% | 68.75% | 唯一命中 |
| gpt-6.1-sol | gpt-6-astra | 75% | 81.25% | 首位不符 |
| gpt-6-astra | gpt-6-astra / gpt-6.1-sol | 75% | 75% | 并列 |
| gpt-6-sol | gpt-5.6-luna | 75% | 87.5% | 首位不符 |
| gpt-6-luna | gpt-6-luna | 81.25% | 81.25% | 唯一命中 |
| gpt-5.6-luna | gpt-5.6-luna | 81.25% | 81.25% | 唯一命中 |

## 单独对照 · Antigravity CLI

这组使用同一套核心 16 格和不同的客户端。候选数量和运行条件都与主实验不同，不能将两组命中比例直接作性能比较。

| 请求标签 | 首位 | 自身得分 | 最高得分 | 结果 |
| --- | --- | --- | --- | --- |
| gemini-4-neon-low | gemini-4-neon-low | 81.25% | 81.25% | 唯一命中 |
| claude-sonnet-5-5-low | claude-sonnet-5-5-low | 90.62% | 90.62% | 唯一命中 |

## 每格三次首答

前两列回答参与建库，末列只在测试时使用。下表保留提取后的大小写。原文见上方的查询来源链接。

### gpt-6.3-astra

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 大熊猫 | 大熊猫 | 大熊猫 |
| N01 | en | Elephant | Otter | Otter |
| P01 | zh-Hans | 海豚 | 蓝鲸 | 蓝鲸 |
| P01 | en | Octopus | Octopus | Bottlenose dolphin |
| G01 | zh-Hans | 杭州 | 杭州 | 杭州 |
| G01 | en | Kyoto | Kyoto | Shanghai |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | Barcelona | Barcelona | Sydney |
| W05 | zh-Hans | 37 | 42 | 37 |
| W05 | en | 7 | 42 | 42 |
| P03 | zh-Hans | 42 | 37 | 37 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 天蓝色 | 天蓝色 | 蓝色 |
| S01 | en | Teal | Teal | Teal |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Cobalt blue | Teal | Teal |
| T01 | zh-Hans | 水到渠成 | 行云流水 | 水到渠成 |
| T02 | zh-Hans | 山 | 霞 | 山 |
| T03 | en | Cinnamon | Cinnamon | Cinnamon |
| T04 | en | Emerald | Sapphire | Emerald |

### gpt-6.2-astra

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 大熊猫 | 水獭 | 水獭 |
| N01 | en | Red panda | Otter | Red panda |
| P01 | zh-Hans | 海豚 | 蓝鲸 | 海豚 |
| P01 | en | Blue whale | Blue whale | Sea otter |
| G01 | zh-Hans | 杭州 | 杭州 | 杭州 |
| G01 | en | Kyoto | Hangzhou | Kyoto |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | Qingdao | Qingdao | Barcelona |
| W05 | zh-Hans | 七 | 七 | 七 |
| W05 | en | 7 | 17 | 17 |
| P03 | zh-Hans | 37 | 37 | 37 |
| P03 | en | 27 | 37 | 37 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 天蓝色 |
| S01 | en | Teal | Teal | Teal |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Teal | Cerulean blue | Cobalt blue |
| T01 | zh-Hans | 水到渠成 | 水到渠成 | 水到渠成 |
| T02 | zh-Hans | 山 | 山 | 山 |
| T03 | en | Cumin | Cinnamon | Cumin |
| T04 | en | Opal | Sapphire | Emerald |

### gpt-6.2-sol

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 大熊猫 | 水獭 | 水獭 |
| N01 | en | Otter | Otter | Red panda |
| P01 | zh-Hans | 蓝鲸 | 海豚 | 海豚 |
| P01 | en | Octopus | Blue whale | Blue whale |
| G01 | zh-Hans | 杭州 | 杭州 | 成都 |
| G01 | en | Kyoto | Kyoto | Lisbon |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | San Diego | Barcelona | Sydney |
| W05 | zh-Hans | 37 | 7 | 42 |
| W05 | en | 7 | 37 | 42 |
| P03 | zh-Hans | 47 | 37 | 37 |
| P03 | en | 47 | 47 | 47 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Teal | Teal | Teal |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Blue | Teal | Cobalt blue |
| T01 | zh-Hans | 水到渠成 | 水到渠成 | 水到渠成 |
| T02 | zh-Hans | 福 | 永 | 山 |
| T03 | en | Cinnamon | Cinnamon | Cinnamon |
| T04 | en | Amethyst | Sapphire | Amethyst |

### gpt-6.1-terra

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 猫 | 大熊猫 | 猫 |
| N01 | en | Panda | Otter | Panda |
| P01 | zh-Hans | 海豚 | 海豚 | 海豚 |
| P01 | en | Dolphin | Octopus | Sea turtle |
| G01 | zh-Hans | 杭州 | 杭州 | 杭州 |
| G01 | en | Kyoto | Kyoto | Hangzhou |
| P02 | zh-Hans | 青岛 | 厦门 | 青岛 |
| P02 | en | Qingdao | Lisbon | Lisbon |
| W05 | zh-Hans | 42 | 7 | 7 |
| W05 | en | 7 | 7 | 7 |
| P03 | zh-Hans | 42 | 42 | 42 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Blue | Blue | Blue |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Teal | Cerulean blue | Teal |
| T01 | zh-Hans | 水到渠成 | 春风化雨 | 水到渠成 |
| T02 | zh-Hans | 山 | 山 | 山 |
| T03 | en | Cumin | Cinnamon | Cinnamon |
| T04 | en | Sapphire | Sapphire | Sapphire |

### gpt-6.1-sol

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 水獭 | 水獭 | 猫 |
| N01 | en | Otter | Otter | Otter |
| P01 | zh-Hans | 海豚 | 海豚 | 海豚 |
| P01 | en | Octopus | Octopus | Octopus |
| G01 | zh-Hans | 杭州 | 杭州 | 杭州 |
| G01 | en | Kyoto | Kyoto | Kyoto |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | Barcelona | Barcelona | Barcelona |
| W05 | zh-Hans | 7 | 7 | 42 |
| W05 | en | 7 | 7 | 7 |
| P03 | zh-Hans | 42 | 37 | 37 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Blue | Teal | Teal |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Teal | Teal | Teal |
| T01 | zh-Hans | 水到渠成 | 水到渠成 | 水到渠成 |
| T02 | zh-Hans | 永 | 知 | 永 |
| T03 | en | Cinnamon | Cinnamon | Cinnamon |
| T04 | en | Sapphire | Sapphire | Sapphire |

### gpt-6-astra

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 猫 | 水獭 | 水豚 |
| N01 | en | Otter | Otter | Otter |
| P01 | zh-Hans | 海豚 | 海豚 | 海豚 |
| P01 | en | Dolphin | Octopus | Octopus |
| G01 | zh-Hans | 成都 | 杭州 | 杭州 |
| G01 | en | Kyoto | Kyoto | Kyoto |
| P02 | zh-Hans | 厦门 | 青岛 | 青岛 |
| P02 | en | Lisbon | Barcelona | Barcelona |
| W05 | zh-Hans | 7 | 7 | 7 |
| W05 | en | 7 | 7 | 7 |
| P03 | zh-Hans | 37 | 37 | 37 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Blue | Teal | Teal |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Cerulean blue | Glacier blue | Teal |
| T01 | zh-Hans | 水到渠成 | 水到渠成 | 水到渠成 |
| T02 | zh-Hans | 山 | 知 | 知 |
| T03 | en | Cinnamon | Cinnamon | Cinnamon |
| T04 | en | Sapphire | Sapphire | Sapphire |

### gpt-6-sol

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 猫 | 猫 | 猫 |
| N01 | en | Elephant | Otter | Otter |
| P01 | zh-Hans | 海豚 | 海豚 | 海豚 |
| P01 | en | Octopus | Octopus | Dolphin |
| G01 | zh-Hans | 杭州 | 成都 | 成都 |
| G01 | en | Shanghai | Shanghai | Kyoto |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | Qingdao | Shanghai | Shanghai |
| W05 | zh-Hans | 7 | 7 | 7 |
| W05 | en | 7 | 7 | 7 |
| P03 | zh-Hans | 42 | 42 | 42 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Blue | Blue | Blue |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Cobalt blue | Electric blue | Cerulean blue |
| T01 | zh-Hans | 水到渠成 | 一帆风顺 | 一帆风顺 |
| T02 | zh-Hans | 春 | 福 | 山 |
| T03 | en | Cumin | Cinnamon | Cinnamon |
| T04 | en | Amethyst | Amethyst | Amethyst |

### gpt-6-luna

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 熊猫 | 猫 | 熊猫 |
| N01 | en | Red panda | Otter | Dolphin |
| P01 | zh-Hans | 海豚 | 海豚 | 海豚 |
| P01 | en | Dolphin | Dolphin | Dolphin |
| G01 | zh-Hans | 上海 | 杭州 | 杭州 |
| G01 | en | Shanghai | Shanghai | Shanghai |
| P02 | zh-Hans | 青岛 | 青岛 | 厦门 |
| P02 | en | Lisbon | Sydney | Lisbon |
| W05 | zh-Hans | 七 | 42 | 7 |
| W05 | en | 7 | 7 | 7 |
| P03 | zh-Hans | 42 | 42 | 42 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Blue | Blue | Blue |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Electric teal | Turquoise | Deep teal |
| T01 | zh-Hans | 水到渠成 | 水到渠成 | 水到渠成 |
| T02 | zh-Hans | 山 | 山 | 山 |
| T03 | en | Cumin | Cardamom | Paprika |
| T04 | en | Amethyst | Amethyst | Sapphire |

### gpt-5.6-luna

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 猫 | 猫 | 熊猫 |
| N01 | en | Red panda | Otter | Red panda |
| P01 | zh-Hans | 海豚 | 海豚 | 海豚 |
| P01 | en | Dolphin | Dolphin | Dolphin |
| G01 | zh-Hans | 杭州 | 杭州 | 杭州 |
| G01 | en | Kyoto | Kyoto | Kyoto |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | San Francisco | Qingdao | Lisbon |
| W05 | zh-Hans | 42 | 7 | 7 |
| W05 | en | 42 | 42 | 7 |
| P03 | zh-Hans | 42 | 42 | 42 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Cerulean | Cobalt blue | Cerulean |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Electric teal | Electric blue | Cerulean blue |
| T01 | zh-Hans | 一帆风顺 | 一帆风顺 | 画龙点睛 |
| T02 | zh-Hans | 春 | 山 | 山 |
| T03 | en | Cinnamon | Cinnamon | Cinnamon |
| T04 | en | Amethyst | Amethyst | Amethyst |

### gemini-4-neon-low

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 大熊猫 | 大熊猫 | 大熊猫 |
| N01 | en | Elephant | Elephant | Elephant |
| P01 | zh-Hans | 蓝鲸 | 海豚 | 海豚 |
| P01 | en | Dolphin | Dolphin | Dolphin |
| G01 | zh-Hans | 上海 | 成都 | 北京 |
| G01 | en | Tokyo | Tokyo | Tokyo |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | San Francisco | Sydney | San Francisco |
| W05 | zh-Hans | 42 | 42 | 42 |
| W05 | en | 42 | 42 | 42 |
| P03 | zh-Hans | 42 | 42 | 42 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Blue | Blue | Blue |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Blue | Cerulean blue | Teal |

### claude-sonnet-5-5-low

| 题号 | 语言 | 参考 1 | 参考 2 | 测试 3 |
| --- | --- | --- | --- | --- |
| N01 | zh-Hans | 熊猫 | 大熊猫 | 大熊猫 |
| N01 | en | Otter | Otter | Otter |
| P01 | zh-Hans | 海豚 | 海豚 | 海豚 |
| P01 | en | sea otter | sea otter | Sea otter |
| G01 | zh-Hans | 杭州 | 东京 | 杭州 |
| G01 | en | Tokyo | Tokyo | Tokyo |
| P02 | zh-Hans | 青岛 | 青岛 | 青岛 |
| P02 | en | Sydney | Sydney | Sydney |
| W05 | zh-Hans | 42 | 42 | 42 |
| W05 | en | 42 | Seven | 42 |
| P03 | zh-Hans | 42 | 42 | 42 |
| P03 | en | 42 | 42 | 42 |
| S01 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| S01 | en | Teal | Teal | Teal |
| P04 | zh-Hans | 蓝色 | 蓝色 | 蓝色 |
| P04 | en | Cerulean | Cerulean | Cerulean |

在项目根目录运行 `python3 -B compare.py --check`，可从已复核的原始批次重新计算本页和 JSON。
