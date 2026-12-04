# 节点选择与自动故障切换

LoonKit 使用 **Cloudflare 204 (`http://cp.cloudflare.com/generate_204`)** 作为默认节点测速地址。公共配置不内置个人节点，也不预先按国家或名称锁定地区线路。

## 四个节点池

| 筛选器 | 初始范围 | 使用方式 |
| --- | --- | --- |
| `ALL_Filter` | 全部节点 | 手动选路，保留完整候选 |
| `Auto_Filter` | 排除提示/倍率行 | `Auto` 定期测速，在候选中选择延迟最低的可用节点 |
| `Fallback_Filter` | 排除提示/倍率行 | `Fallback` 从候选列表中选择**第一个可用节点**，不是第二快的节点 |
| `AI_Filter` | 排除港澳台及提示行 | `AI-Auto` 定期测速，仅在非香港/台湾/澳门节点中选择延迟最低的可用节点 |

`ALL_Filter` 默认为 `NameRegex, FilterKey = ".*"` 保留全部节点视图；`Auto_Filter` 与 `Fallback_Filter` 排除常见的「剩余 / 流量 / 到期 / 官网 / 倍率」等订阅提示行，`AI_Filter` 在此基础上额外排除香港、台湾与澳门节点，`AI`、`ChatGPT`、`Gemini`、`Claude` 四个策略组默认优先选用 `AI-Auto`。Loon 的节点测速结果也不能直接证明流媒体、AI 或游戏服务可用。

## 导入节点后建议设置

1. 在 Loon「配置 → 筛选节点」找到 `Auto_Filter`，按需进一步通过 `NodeSelect` 手动选取常用、稳定且支持目标探测的线路；节点非常多时，不必全部纳入每轮自动测速。
2. 单独编辑 `Fallback_Filter`：按实际主线路、备用线路的优先级整理候选节点。**在 Loon 中核对最终显示顺序**，因为 Fallback 使用第一个可用节点。
3. 保留 `ALL_Filter` 的全量列表，以便其他服务组手动选择任何节点。
4. 检查 `Auto`、`Fallback` 均有有效候选；尤其在节点改名、订阅更新、暂停或删除后重新核对。候选为空可能使策略不可用。
5. 在 Loon 中对首选节点做连接测试，再模拟首选节点不可用，核实 Fallback 是否选择预期的备用节点。海外服务需要额外使用对应的节点解锁检测，不要用通用 204 测速结果代替。

`NodeSelect`、`NameKeyword` 和 `NameRegex` 均为 Loon 官方支持的筛选方式；不依赖特定机场的节点命名规则。策略的优先级来自实际候选顺序，无法通过公共模板预先推断。

## 默认测速参数

| 配置项 | 当前值 | 用途 |
| --- | --- | --- |
| 全局 `proxy-test-url` | `http://cp.cloudflare.com/generate_204` | 节点列表测速 |
| `Auto url` | `http://cp.cloudflare.com/generate_204` | 自动选低延迟节点 |
| `Auto interval` | 600 秒 | 自动测速周期 |
| `Auto tolerance` | 60 毫秒 | 减少小幅抖动引起的反复切换 |
| `AI-Auto url` | `http://cp.cloudflare.com/generate_204` | AI 地区池自动选低延迟非港澳台节点 |
| `Fallback url` | `http://cp.cloudflare.com/generate_204` | 判断候选节点可达性 |
| `Fallback interval` | 900 秒 | 故障切换检测周期 |
| `Fallback max-timeout` | 2200 毫秒 | 超时节点视为不可用 |
| `test-timeout` | 5 秒 | 原生测速超时 |
| `internet-test-url` | `http://wifi.vivo.com.cn/generate_204` | 直连互联网检测，**不用于上述节点测速** |

节点测速仅验证当前出口对 204 探测端点的连通性与延迟；若某条线路延迟很低但目标应用仍无法访问，检查该应用的单独策略与节点，而不是自动改为直连。

参考：[Loon 节点筛选](https://nsloon.app/docs/Node/nodefilter/) · [Loon 策略组](https://nsloon.app/docs/Policy/policygroup/) · [DNS 设置](./DNS_PRIVACY.md)
