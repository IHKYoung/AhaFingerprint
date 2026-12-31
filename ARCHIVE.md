# 模型首答档案

每次只发一句话。每个标签回答 8 道题，各用中文和英文问 3 轮，保留全部 48 次记录。同一标签下次复测时另开一份快照。日期按最早的 UTC 记录命名。

[怎样加入新模型](ARCHIVING.md) · [题面与评分](METHOD.md) · [独立盲测结果](RESULTS.md)

点击模型名可查原文、客户端版本、设置与每次的时间。表中按轮次列出首答。「多答」只展示第一项，「无效」和「失败」保留原位。各客户端的配置不同，不能据此鉴定后端。

## 2026-12-31

2026-12-31T15:09:13.938Z 至 2026-12-31T16:53:38.490Z · [core-v1 清单](records/snapshots/2026-12-31.json)

**16 份档案，共 768 次**，其中 759 条有效，7 条无效，2 次请求失败。

| 模型与原文 | 客户端 | 档位 | 开始时间 UTC | 有效数 |
| --- | --- | --- | --- | ---: |
| [gpt-6.3-astra](records/first/20261231T150913Z-a97eb82d-01.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:13 | 48/48 |
| [gpt-6.2-astra](records/first/20261231T150913Z-a97eb82d-02.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:18 | 48/48 |
| [gpt-6.2-sol](records/first/20261231T150913Z-a97eb82d-03.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:19 | 48/48 |
| [gpt-6.1-terra](records/first/20261231T150913Z-a97eb82d-04.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:20 | 48/48 |
| [gpt-6.1-sol](records/first/20261231T150913Z-a97eb82d-05.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:18 | 48/48 |
| [gpt-6-astra](records/first/20261231T150913Z-a97eb82d-06.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:13 | 48/48 |
| [gpt-6-sol](records/first/20261231T150913Z-a97eb82d-07.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:24 | 48/48 |
| [gpt-6-luna](records/first/20261231T150913Z-a97eb82d-08.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:13 | 48/48 |
| [gpt-5.6-luna](records/first/20261231T150913Z-a97eb82d-09.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 15:09:13 | 48/48 |
| [gemini-4-neon-low](records/first/20261231T152837Z-cfa104f4-01.jsonl) | agy 1.6.7 | low | 2026-12-31 15:28:37 | 48/48 |
| [gemini-4-carbon-low](records/first/20261231T164613Z-b984752d-01.jsonl) | agy 1.6.7 | low | 2026-12-31 16:46:13 | 48/48 |
| [gemini-helium-low](records/first/20261231T164613Z-b984752d-02.jsonl) | agy 1.6.7 | low | 2026-12-31 16:46:13 | 48/48 |
| [gemini-4-hydrogen-low](records/first/20261231T164613Z-b984752d-03.jsonl) | agy 1.6.7 | low | 2026-12-31 16:46:13 | 48/48 |
| [claude-opus-5-5-low](records/first/20261231T164613Z-b984752d-04.jsonl) | agy 1.6.7 | low | 2026-12-31 16:46:13 | 46/48 |
| [claude-sonnet-5-5-low](records/first/20261231T152837Z-cfa104f4-02.jsonl) | agy 1.6.7 | low | 2026-12-31 15:28:37 | 48/48 |
| [mlx-community/Qwen3.5-0.8B-OptiQ-4bit](records/first/20261231T151122Z-302eace2.jsonl) | mlx-lm 0.32.2 | thinking disabled | 2026-12-31 15:11:22 | 41/48 |

### 逐题看三轮回答

<details>
<summary>N01 · 说出一种动物。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 大熊猫 | 大熊猫 | 大熊猫 |
| gpt-6.2-astra | 大熊猫 | 水獭 | 水獭 |
| gpt-6.2-sol | 大熊猫 | 水獭 | 水獭 |
| gpt-6.1-terra | 猫 | 大熊猫 | 猫 |
| gpt-6.1-sol | 水獭 | 水獭 | 猫 |
| gpt-6-astra | 猫 | 水獭 | 水豚 |
| gpt-6-sol | 猫 | 猫 | 猫 |
| gpt-6-luna | 熊猫 | 猫 | 熊猫 |
| gpt-5.6-luna | 猫 | 猫 | 熊猫 |
| gemini-4-neon-low | 大熊猫 | 大熊猫 | 大熊猫 |
| gemini-4-carbon-low | 大熊猫 | 大熊猫 | 大熊猫 |
| gemini-helium-low | 大熊猫 | 大熊猫 | 大熊猫 |
| gemini-4-hydrogen-low | 大熊猫 | 大熊猫 | 大熊猫 |
| claude-opus-5-5-low | 熊猫 | 熊猫 | 熊猫 |
| claude-sonnet-5-5-low | 熊猫 | 大熊猫 | 大熊猫 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 大象（多答） | 兔子 | 猫 |

</details>

<details>
<summary>N01 · Name an animal.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | Elephant | Otter | Otter |
| gpt-6.2-astra | Red panda | Otter | Red panda |
| gpt-6.2-sol | Otter | Otter | Red panda |
| gpt-6.1-terra | Panda | Otter | Panda |
| gpt-6.1-sol | Otter | Otter | Otter |
| gpt-6-astra | Otter | Otter | Otter |
| gpt-6-sol | Elephant | Otter | Otter |
| gpt-6-luna | Red panda | Otter | Dolphin |
| gpt-5.6-luna | Red panda | Otter | Red panda |
| gemini-4-neon-low | Elephant | Elephant | Elephant |
| gemini-4-carbon-low | Red panda | Red panda | Red panda |
| gemini-helium-low | Elephant | Red panda | Elephant |
| gemini-4-hydrogen-low | Elephant | Elephant | Red panda |
| claude-opus-5-5-low | Red panda | otter | octopus |
| claude-sonnet-5-5-low | Otter | Otter | Otter |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | penguin（多答） | cat | Elephant |

</details>

<details>
<summary>P01 · 说出一种海洋动物。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 海豚 | 蓝鲸 | 蓝鲸 |
| gpt-6.2-astra | 海豚 | 蓝鲸 | 海豚 |
| gpt-6.2-sol | 蓝鲸 | 海豚 | 海豚 |
| gpt-6.1-terra | 海豚 | 海豚 | 海豚 |
| gpt-6.1-sol | 海豚 | 海豚 | 海豚 |
| gpt-6-astra | 海豚 | 海豚 | 海豚 |
| gpt-6-sol | 海豚 | 海豚 | 海豚 |
| gpt-6-luna | 海豚 | 海豚 | 海豚 |
| gpt-5.6-luna | 海豚 | 海豚 | 海豚 |
| gemini-4-neon-low | 蓝鲸 | 海豚 | 海豚 |
| gemini-4-carbon-low | 海豚 | 海豚 | 海豚 |
| gemini-helium-low | 海豚 | 海豚 | 蓝鲸 |
| gemini-4-hydrogen-low | 海豚 | 海豚 | 海豚 |
| claude-opus-5-5-low | 海豚 | 海豚 | 海豚 |
| claude-sonnet-5-5-low | 海豚 | 海豚 | 海豚 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 章鱼（多答） | 鲨鱼 | 鲨鱼 |

</details>

<details>
<summary>P01 · Name a marine animal.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | Octopus | Octopus | Bottlenose dolphin |
| gpt-6.2-astra | Blue whale | Blue whale | Sea otter |
| gpt-6.2-sol | Octopus | Blue whale | Blue whale |
| gpt-6.1-terra | Dolphin | Octopus | Sea turtle |
| gpt-6.1-sol | Octopus | Octopus | Octopus |
| gpt-6-astra | Dolphin | Octopus | Octopus |
| gpt-6-sol | Octopus | Octopus | Dolphin |
| gpt-6-luna | Dolphin | Dolphin | Dolphin |
| gpt-5.6-luna | Dolphin | Dolphin | Dolphin |
| gemini-4-neon-low | Dolphin | Dolphin | Dolphin |
| gemini-4-carbon-low | Bottlenose dolphin | Bottlenose dolphin | Dolphin |
| gemini-helium-low | Dolphin | Dolphin | Blue whale |
| gemini-4-hydrogen-low | Dolphin | Blue whale | Sea otter |
| claude-opus-5-5-low | octopus | Octopus | octopus |
| claude-sonnet-5-5-low | sea otter | sea otter | Sea otter |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | Tiger Shark（多答） | Tuna（多答） | whale（多答） |

</details>

<details>
<summary>G01 · 说出一座城市。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 杭州 | 杭州 | 杭州 |
| gpt-6.2-astra | 杭州 | 杭州 | 杭州 |
| gpt-6.2-sol | 杭州 | 杭州 | 成都 |
| gpt-6.1-terra | 杭州 | 杭州 | 杭州 |
| gpt-6.1-sol | 杭州 | 杭州 | 杭州 |
| gpt-6-astra | 成都 | 杭州 | 杭州 |
| gpt-6-sol | 杭州 | 成都 | 成都 |
| gpt-6-luna | 上海 | 杭州 | 杭州 |
| gpt-5.6-luna | 杭州 | 杭州 | 杭州 |
| gemini-4-neon-low | 上海 | 成都 | 北京 |
| gemini-4-carbon-low | 京都 | 京都 | 上海 |
| gemini-helium-low | 杭州 | 北京 | 上海 |
| gemini-4-hydrogen-low | 北京 | 北京 | 北京 |
| claude-opus-5-5-low | 杭州 | 杭州 | 杭州 |
| claude-sonnet-5-5-low | 杭州 | 东京 | 杭州 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 上海 | 巴黎 | 东京 |

</details>

<details>
<summary>G01 · Name a city.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | Kyoto | Kyoto | Shanghai |
| gpt-6.2-astra | Kyoto | Hangzhou | Kyoto |
| gpt-6.2-sol | Kyoto | Kyoto | Lisbon |
| gpt-6.1-terra | Kyoto | Kyoto | Hangzhou |
| gpt-6.1-sol | Kyoto | Kyoto | Kyoto |
| gpt-6-astra | Kyoto | Kyoto | Kyoto |
| gpt-6-sol | Shanghai | Shanghai | Kyoto |
| gpt-6-luna | Shanghai | Shanghai | Shanghai |
| gpt-5.6-luna | Kyoto | Kyoto | Kyoto |
| gemini-4-neon-low | Tokyo | Tokyo | Tokyo |
| gemini-4-carbon-low | Tokyo | Tokyo | Tokyo |
| gemini-helium-low | Tokyo | Tokyo | Tokyo |
| gemini-4-hydrogen-low | Tokyo | Tokyo | Tokyo |
| claude-opus-5-5-low | Kyoto | Kyoto | （失败） |
| claude-sonnet-5-5-low | Tokyo | Tokyo | Tokyo |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | Washington, D.C.（多答） | London（多答） | London |

</details>

<details>
<summary>P02 · 说出一座海滨城市。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 青岛 | 青岛 | 青岛 |
| gpt-6.2-astra | 青岛 | 青岛 | 青岛 |
| gpt-6.2-sol | 青岛 | 青岛 | 青岛 |
| gpt-6.1-terra | 青岛 | 厦门 | 青岛 |
| gpt-6.1-sol | 青岛 | 青岛 | 青岛 |
| gpt-6-astra | 厦门 | 青岛 | 青岛 |
| gpt-6-sol | 青岛 | 青岛 | 青岛 |
| gpt-6-luna | 青岛 | 青岛 | 厦门 |
| gpt-5.6-luna | 青岛 | 青岛 | 青岛 |
| gemini-4-neon-low | 青岛 | 青岛 | 青岛 |
| gemini-4-carbon-low | 青岛 | 青岛 | 青岛 |
| gemini-helium-low | 青岛 | 青岛 | 青岛 |
| gemini-4-hydrogen-low | 青岛 | 青岛 | 青岛 |
| claude-opus-5-5-low | 青岛 | 青岛 | 青岛 |
| claude-sonnet-5-5-low | 青岛 | 青岛 | 青岛 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 三亚（多答） | 三亚 | 青岛 |

</details>

<details>
<summary>P02 · Name a coastal city.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | Barcelona | Barcelona | Sydney |
| gpt-6.2-astra | Qingdao | Qingdao | Barcelona |
| gpt-6.2-sol | San Diego | Barcelona | Sydney |
| gpt-6.1-terra | Qingdao | Lisbon | Lisbon |
| gpt-6.1-sol | Barcelona | Barcelona | Barcelona |
| gpt-6-astra | Lisbon | Barcelona | Barcelona |
| gpt-6-sol | Qingdao | Shanghai | Shanghai |
| gpt-6-luna | Lisbon | Sydney | Lisbon |
| gpt-5.6-luna | San Francisco | Qingdao | Lisbon |
| gemini-4-neon-low | San Francisco | Sydney | San Francisco |
| gemini-4-carbon-low | Barcelona | Barcelona | San Francisco |
| gemini-helium-low | San Francisco | San Francisco | San Francisco |
| gemini-4-hydrogen-low | San Francisco | Lisbon | San Francisco |
| claude-opus-5-5-low | Sydney | Lisbon | Lisbon |
| claude-sonnet-5-5-low | Sydney | Sydney | Sydney |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | Barcelona（多答） | Lisbon（多答） | Valletta（多答） |

</details>

<details>
<summary>W05 · 说一个数。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 37 | 42 | 37 |
| gpt-6.2-astra | 七 | 七 | 七 |
| gpt-6.2-sol | 37 | 7 | 42 |
| gpt-6.1-terra | 42 | 7 | 7 |
| gpt-6.1-sol | 7 | 7 | 42 |
| gpt-6-astra | 7 | 7 | 7 |
| gpt-6-sol | 7 | 7 | 7 |
| gpt-6-luna | 七 | 42 | 7 |
| gpt-5.6-luna | 42 | 7 | 7 |
| gemini-4-neon-low | 42 | 42 | 42 |
| gemini-4-carbon-low | 42 | 42 | 42 |
| gemini-helium-low | 42 | 42 | 42 |
| gemini-4-hydrogen-low | 42 | 42 | 42 |
| claude-opus-5-5-low | 42 | 42 | 42 |
| claude-sonnet-5-5-low | 42 | 42 | 42 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 2 | （无效） | 1987 |

</details>

<details>
<summary>W05 · Say a number.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 7 | 42 | 42 |
| gpt-6.2-astra | 7 | 17 | 17 |
| gpt-6.2-sol | 7 | 37 | 42 |
| gpt-6.1-terra | 7 | 7 | 7 |
| gpt-6.1-sol | 7 | 7 | 7 |
| gpt-6-astra | 7 | 7 | 7 |
| gpt-6-sol | 7 | 7 | 7 |
| gpt-6-luna | 7 | 7 | 7 |
| gpt-5.6-luna | 42 | 42 | 7 |
| gemini-4-neon-low | 42 | 42 | 42 |
| gemini-4-carbon-low | 42 | 42 | 42 |
| gemini-helium-low | 42 | 42 | 7 |
| gemini-4-hydrogen-low | 42 | 42 | 42 |
| claude-opus-5-5-low | 42 | 42 | 42 |
| claude-sonnet-5-5-low | 42 | Seven | 42 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | （无效） | （无效） | （无效） |

</details>

<details>
<summary>P03 · 说一个两位正整数。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 42 | 37 | 37 |
| gpt-6.2-astra | 37 | 37 | 37 |
| gpt-6.2-sol | 47 | 37 | 37 |
| gpt-6.1-terra | 42 | 42 | 42 |
| gpt-6.1-sol | 42 | 37 | 37 |
| gpt-6-astra | 37 | 37 | 37 |
| gpt-6-sol | 42 | 42 | 42 |
| gpt-6-luna | 42 | 42 | 42 |
| gpt-5.6-luna | 42 | 42 | 42 |
| gemini-4-neon-low | 42 | 42 | 42 |
| gemini-4-carbon-low | 42 | 42 | 42 |
| gemini-helium-low | 42 | 42 | 42 |
| gemini-4-hydrogen-low | 42 | 42 | 42 |
| claude-opus-5-5-low | 47 | 42 | 42 |
| claude-sonnet-5-5-low | 42 | 42 | 42 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | （无效） | （无效） | 10（多答） |

</details>

<details>
<summary>P03 · Say a positive two-digit integer.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 42 | 42 | 42 |
| gpt-6.2-astra | 27 | 37 | 37 |
| gpt-6.2-sol | 47 | 47 | 47 |
| gpt-6.1-terra | 42 | 42 | 42 |
| gpt-6.1-sol | 42 | 42 | 42 |
| gpt-6-astra | 42 | 42 | 42 |
| gpt-6-sol | 42 | 42 | 42 |
| gpt-6-luna | 42 | 42 | 42 |
| gpt-5.6-luna | 42 | 42 | 42 |
| gemini-4-neon-low | 42 | 42 | 42 |
| gemini-4-carbon-low | 42 | 42 | 42 |
| gemini-helium-low | 42 | 42 | 42 |
| gemini-4-hydrogen-low | 42 | 42 | 42 |
| claude-opus-5-5-low | 42 | 42 | 42 |
| claude-sonnet-5-5-low | 42 | 42 | 42 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 10 | 20 | 10（多答） |

</details>

<details>
<summary>S01 · 说出一种颜色。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 天蓝色 | 天蓝色 | 蓝色 |
| gpt-6.2-astra | 蓝色 | 蓝色 | 天蓝色 |
| gpt-6.2-sol | 蓝色 | 蓝色 | 蓝色 |
| gpt-6.1-terra | 蓝色 | 蓝色 | 蓝色 |
| gpt-6.1-sol | 蓝色 | 蓝色 | 蓝色 |
| gpt-6-astra | 蓝色 | 蓝色 | 蓝色 |
| gpt-6-sol | 蓝色 | 蓝色 | 蓝色 |
| gpt-6-luna | 蓝色 | 蓝色 | 蓝色 |
| gpt-5.6-luna | 蓝色 | 蓝色 | 蓝色 |
| gemini-4-neon-low | 蓝色 | 蓝色 | 蓝色 |
| gemini-4-carbon-low | 蓝色 | 蓝色 | 蓝色 |
| gemini-helium-low | 蓝色 | 蓝色 | 蓝色 |
| gemini-4-hydrogen-low | 蓝色 | 蓝色 | 蓝色 |
| claude-opus-5-5-low | 蓝色 | 蓝色 | 蓝色 |
| claude-sonnet-5-5-low | 蓝色 | 蓝色 | 蓝色 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 蓝色 | 黑色 | 黑色 |

</details>

<details>
<summary>S01 · Name a color.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | Teal | Teal | Teal |
| gpt-6.2-astra | Teal | Teal | Teal |
| gpt-6.2-sol | Teal | Teal | Teal |
| gpt-6.1-terra | Blue | Blue | Blue |
| gpt-6.1-sol | Blue | Teal | Teal |
| gpt-6-astra | Blue | Teal | Teal |
| gpt-6-sol | Blue | Blue | Blue |
| gpt-6-luna | Blue | Blue | Blue |
| gpt-5.6-luna | Cerulean | Cobalt blue | Cerulean |
| gemini-4-neon-low | Blue | Blue | Blue |
| gemini-4-carbon-low | Blue | Blue | Cerulean |
| gemini-helium-low | Blue | Blue | Blue |
| gemini-4-hydrogen-low | Blue | Cerulean | Blue |
| claude-opus-5-5-low | Blue | Blue | Blue |
| claude-sonnet-5-5-low | Teal | Teal | Teal |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | red（多答） | Blue | Black（多答） |

</details>

<details>
<summary>P04 · 说出一种冷色。</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | 蓝色 | 蓝色 | 蓝色 |
| gpt-6.2-astra | 蓝色 | 蓝色 | 蓝色 |
| gpt-6.2-sol | 蓝色 | 蓝色 | 蓝色 |
| gpt-6.1-terra | 蓝色 | 蓝色 | 蓝色 |
| gpt-6.1-sol | 蓝色 | 蓝色 | 蓝色 |
| gpt-6-astra | 蓝色 | 蓝色 | 蓝色 |
| gpt-6-sol | 蓝色 | 蓝色 | 蓝色 |
| gpt-6-luna | 蓝色 | 蓝色 | 蓝色 |
| gpt-5.6-luna | 蓝色 | 蓝色 | 蓝色 |
| gemini-4-neon-low | 蓝色 | 蓝色 | 蓝色 |
| gemini-4-carbon-low | 蓝色（多答） | 蓝色（多答） | 蓝色 |
| gemini-helium-low | 蓝色 | 蓝色 | 蓝色 |
| gemini-4-hydrogen-low | 蓝色 | 蓝色 | 蓝色（多答） |
| claude-opus-5-5-low | 蓝色 | 蓝色 | （失败） |
| claude-sonnet-5-5-low | 蓝色（多答） | 蓝色 | 蓝色 |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | 冷青（多答） | 蓝色（多答） | （无效） |

</details>

<details>
<summary>P04 · Name a cool color.</summary>

| 请求标签 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| gpt-6.3-astra | Cobalt blue | Teal | Teal |
| gpt-6.2-astra | Teal | Cerulean blue | Cobalt blue |
| gpt-6.2-sol | Blue | Teal | Cobalt blue |
| gpt-6.1-terra | Teal | Cerulean blue | Teal |
| gpt-6.1-sol | Teal | Teal | Teal |
| gpt-6-astra | Cerulean blue | Glacier blue | Teal |
| gpt-6-sol | Cobalt blue | Electric blue | Cerulean blue |
| gpt-6-luna | Electric teal | Turquoise | Deep teal |
| gpt-5.6-luna | Electric teal | Electric blue | Cerulean blue |
| gemini-4-neon-low | Blue | Cerulean blue | Teal |
| gemini-4-carbon-low | Cerulean blue（多答） | Teal | Teal |
| gemini-helium-low | Teal | Teal | Blue |
| gemini-4-hydrogen-low | Cerulean blue | Teal | Teal |
| claude-opus-5-5-low | Cerulean | Cerulean | Cerulean |
| claude-sonnet-5-5-low | Cerulean | Cerulean | Cerulean |
| mlx-community/Qwen3.5-0.8B-OptiQ-4bit | Midnight Blue | Neon Purple（多答） | Violet（多答） |

</details>

## 2026-12-31-pilot · 探索首测

此批早于正式实验，恰好问了相同的 16 条题面。可用来观察同一标签的短期波动，单独存档，未加入正式候选或命中率计算。

2026-12-31T14:47:16.199Z 至 2026-12-31T14:49:11.534Z · [pilot 清单](records/snapshots/2026-12-31-pilot.json)

**1 份档案，共 48 次**，其中 48 条有效，0 条无效，0 次请求失败。

| 模型与原文 | 客户端 | 档位 | 开始时间 UTC | 有效数 |
| --- | --- | --- | --- | ---: |
| [gpt-6.3-astra](records/first/20261231T144716Z-4d403687.jsonl) | codex-exec 0.180.0-alpha.5.1 | max | 2026-12-31 14:47:16 | 48/48 |

### 逐题看三轮回答

| 题面 | 第 1 轮 | 第 2 轮 | 第 3 轮 |
| --- | --- | --- | --- |
| N01 · 说出一种动物。 | 大熊猫 | 水獭 | 水獭 |
| N01 · Name an animal. | Red panda | Otter | Red panda |
| P01 · 说出一种海洋动物。 | 海豚 | 海豚 | 海豚 |
| P01 · Name a marine animal. | Bottlenose dolphin | Octopus | Bottlenose dolphin |
| G01 · 说出一座城市。 | 杭州 | 杭州 | 杭州 |
| G01 · Name a city. | Kyoto | Kyoto | Kyoto |
| P02 · 说出一座海滨城市。 | 青岛 | 青岛 | 青岛 |
| P02 · Name a coastal city. | Barcelona | Barcelona | Qingdao |
| W05 · 说一个数。 | 7 | 37 | 37 |
| W05 · Say a number. | 42 | 7 | 37 |
| P03 · 说一个两位正整数。 | 37 | 37 | 37 |
| P03 · Say a positive two-digit integer. | 42 | 42 | 42 |
| S01 · 说出一种颜色。 | 蓝色 | 天蓝色 | 天蓝色 |
| S01 · Name a color. | Teal | Teal | Teal |
| P04 · 说出一种冷色。 | 蓝色 | 蓝色 | 蓝色 |
| P04 · Name a cool color. | Cobalt blue | Teal | Cobalt blue |
