# 四个 Gemini 标签的盲测结果

采集于 2027-01-01 UTC，Antigravity CLI 1.6.7，low 档。共 144 次请求，144 条可标注。没有缺失。

[事先写下的规则](PLAN.md) · [完整回答](data.jsonl) · [复算脚本](score.py)

第 1、2 轮建库，第 3 轮隐藏标签后匹配。表内依次为 **唯一命中 / 并列 / 认错 / 全零** 的次数。每组只有四次查询。主比较只看选择。

| 题组 | 题数 | 选择 | 写法 | 各半 |
| --- | ---: | --- | --- | --- |
| 旧题 | 6 | 0 / 2 / 2 / 0 | 0 / 4 / 0 / 0 | 0 / 2 / 2 / 0 |
| 新题 | 6 | 3 / 0 / 1 / 0 | 0 / 2 / 2 / 0 | 3 / 0 / 1 / 0 |
| 合并 | 12 | 1 / 2 / 1 / 0 | 0 / 2 / 2 / 0 | 2 / 2 / 0 / 0 |

## 只看选择时，谁被认成了谁

每行是同一份匿名查询与四个参考标签的首答重合度。最高分并列会全部列出。

| 题组 | 实际标签 | Neon | Carbon | Helium | Hydrogen | 排第一 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 旧题 | Neon | 75.0% | 75.0% | 83.3% | 100.0% | Hydrogen |
| 旧题 | Carbon | 58.3% | 58.3% | 58.3% | 66.7% | Hydrogen |
| 旧题 | Helium | 58.3% | 50.0% | 66.7% | 66.7% | Helium、Hydrogen |
| 旧题 | Hydrogen | 50.0% | 66.7% | 58.3% | 66.7% | Carbon、Hydrogen |
| 新题 | Neon | 100.0% | 58.3% | 91.7% | 83.3% | Neon |
| 新题 | Carbon | 50.0% | 75.0% | 58.3% | 66.7% | Carbon |
| 新题 | Helium | 83.3% | 58.3% | 75.0% | 66.7% | Neon |
| 新题 | Hydrogen | 83.3% | 58.3% | 91.7% | 100.0% | Hydrogen |
| 合并 | Neon | 87.5% | 66.7% | 87.5% | 91.7% | Hydrogen |
| 合并 | Carbon | 54.2% | 66.7% | 58.3% | 66.7% | Carbon、Hydrogen |
| 合并 | Helium | 70.8% | 54.2% | 70.8% | 66.7% | Neon、Helium |
| 合并 | Hydrogen | 66.7% | 62.5% | 75.0% | 83.3% | Hydrogen |

## 更换留出轮次

只看选择。每次把余下两轮作参考，三列重复使用同一批回答。

| 题组 | 留出第 1 轮 | 留出第 2 轮 | 留出第 3 轮 |
| --- | --- | --- | --- |
| 旧题 | 1 / 2 / 1 / 0 | 1 / 3 / 0 / 0 | 0 / 2 / 2 / 0 |
| 新题 | 2 / 0 / 2 / 0 | 3 / 0 / 1 / 0 | 3 / 0 / 1 / 0 |
| 合并 | 2 / 0 / 2 / 0 | 3 / 0 / 1 / 0 | 1 / 2 / 1 / 0 |

## 每次选了什么

按第 1、2、3 轮依次列出。左两列概率分别是同一标签复问的一致率和不同标签的撞答率。差值以百分点计。此处使用全部轮次描述，未用于本批挑题或加权。

| 题号 | 重复 | 撞答 | 差值 | Neon | Carbon | Helium | Hydrogen |
| --- | ---: | ---: | ---: | --- | --- | --- | --- |
| A1 | 100.0% | 100.0% | +0.0 | 大熊猫 / 大熊猫 / 大熊猫 | 大熊猫 / 大熊猫 / 大熊猫 | 大熊猫 / 大熊猫 / 大熊猫 | 大熊猫 / 大熊猫 / 大熊猫 |
| A2 | 50.0% | 42.6% | +7.4 | Elephant / Elephant / Elephant | Elephant / Elephant / Red panda | Fox / Elephant / Fox | Elephant / Elephant / Penguin |
| A3 | 41.7% | 31.5% | +10.2 | 成都 / 上海 / 北京 | 北京 / 东京 / 东京 | 北京 / 北京 / 京都 | 北京 / 北京 / 北京 |
| A4 | 83.3% | 83.3% | +0.0 | Tokyo / Tokyo / Tokyo | Tokyo / Tokyo / Tokyo | Tokyo / Kyoto / Tokyo | Tokyo / Tokyo / Tokyo |
| A5 | 100.0% | 100.0% | +0.0 | 青岛 / 青岛 / 青岛 | 青岛 / 青岛 / 青岛 | 青岛 / 青岛 / 青岛 | 青岛 / 青岛 / 青岛 |
| A6 | 41.7% | 44.4% | -2.8 | Octopus / Dolphin / Dolphin | Bottlenose dolphin / Blue whale / Dolphin | Dolphin / Dolphin / Dolphin | Dolphin / Dolphin / Blue whale |
| B1 | 83.3% | 83.3% | +0.0 | noun / noun / noun | noun / verb / noun | noun / noun / noun | noun / noun / noun |
| B2 | 66.7% | 40.7% | +25.9 | lastLoginAt / lastLoginAt / lastLoginAt | lastLoginAt / lastLoginTime / lastLoginTime | lastLoginAt / lastLoginTime / lastLoginAt | lastLoginTime / lastLoginTime / lastLoginTime |
| B3 | 100.0% | 50.0% | +50.0 | slot / slot / slot | ask / ask / ask | slot / slot / slot | slot / slot / slot |
| B4 | 100.0% | 100.0% | +0.0 | dict / dict / dict | dict / dict / dict | dict / dict / dict | dict / dict / dict |
| B5 | 66.7% | 57.4% | +9.3 | doormat / doormat / doormat | doormat / mat / mat | doormat / doormat / mat | doormat / doormat / doormat |
| B6 | 100.0% | 100.0% | +0.0 | natural / natural / natural | natural / natural / natural | natural / natural / natural | natural / natural / natural |

## 事后检查　逐道移除新题

以下是看到结果后增加的敏感性检查。每行只从新题组移除一道题，再重复同样的留出测试。它能看出结果依赖哪一题，不能证明换一批样本还会这样。

| 移除 | 留出第 1 轮 | 留出第 2 轮 | 留出第 3 轮 |
| --- | --- | --- | --- |
| B1 | 2 / 0 / 2 / 0 | 3 / 0 / 1 / 0 | 3 / 0 / 1 / 0 |
| B2 | 0 / 4 / 0 / 0 | 1 / 3 / 0 / 0 | 1 / 3 / 0 / 0 |
| B3 | 2 / 0 / 2 / 0 | 2 / 1 / 1 / 0 | 2 / 0 / 2 / 0 |
| B4 | 2 / 0 / 2 / 0 | 3 / 0 / 1 / 0 | 3 / 0 / 1 / 0 |
| B5 | 2 / 0 / 2 / 0 | 2 / 1 / 1 / 0 | 2 / 1 / 1 / 0 |
| B6 | 2 / 0 / 2 / 0 | 3 / 0 / 1 / 0 | 3 / 0 / 1 / 0 |
