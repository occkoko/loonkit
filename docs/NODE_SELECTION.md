# 节点选择与自动故障切换

LoonKit 的通用节点池使用 **Cloudflare 204 (`http://cp.cloudflare.com/generate_204`)** 作为默认节点测速地址。公共配置不内置个人节点，但提供按国家/地区关键字自动筛选的节点池与高倍率防呆过滤，方便导入订阅后开箱即用。

## 节点池与地区自动池

| 筛选器 / 自动池 | 初始范围 | 使用方式 |
| --- | --- | --- |
| `Antigravity-Auto`、`ChatGPT-Auto`、`Gemini-Auto`、`Claude-Auto` | AI_Filter 中的订阅节点 | 每 3 分钟分别访问各服务 HTTPS 入口测速，对应服务默认自动选路 |
| `ALL_Filter` | 全部节点 | 手动选路，保留完整节点视图（含高倍率与特殊节点） |
| `Auto_Filter` | 排除提示/高倍率行 | `Auto` 定期测速，在候选中选择延迟最低的可用节点 |
| `Fallback_Filter` | 排除提示/高倍率行 | `Fallback` 从候选列表中选择**第一个可用节点**，不是第二快的节点 |
| `HK-Auto` (`HK_Filter`) | 香港节点（排除提示/高倍率） | 香港自动优选，可供 `Proxy`、流媒体等策略组一键切换 |
| `TW-Auto` (`TW_Filter`) | 台湾节点（排除提示/高倍率） | 台湾自动优选，`動畫瘋` 默认优先使用 |
| `JP-Auto` (`JP_Filter`) | 日本节点（排除提示/高倍率） | 日本自动优选，`Abema` 默认优先使用 |
| `SG-Auto` (`SG_Filter`) | 新加坡节点（排除提示/高倍率） | 新加坡自动优选，可供日常代理与 AI/流媒体切换 |
| `US-Auto` (`US_Filter`) | 美国节点（排除提示/高倍率） | 美国自动优选，可供 AI、流媒体与 PayPal 切换 |
| `UK-Auto` (`UK_Filter`) | 英国节点（排除提示/高倍率） | 英国自动优选，`BBC` 默认优先使用 |
| `AI-Auto` (`AI_Filter`) | 仅限日/新/韩/美/英/德/加/澳/法/荷等主流 AI 可用国家（排除港澳台、俄罗斯等屏蔽区及提示/高倍率行） | TikTok 默认使用，AI 专用组可手动选择 |

`ALL_Filter` 默认为 `NameRegex, FilterKey = ".*"` 保留全部节点视图；`Auto_Filter`、`Fallback_Filter` 与各地区滤波器均排除「剩余 / 流量 / 到期 / 官网 / 倍率 / Traffic / Expire / Reset」等订阅提示行以及 `1.5x` 及以上、`\d+x`、`高倍` 等高倍率标识，避免自动测速误选高倍率节点；`AI_Filter` 采用主流 AI 可用国家白名单（日本、新加坡、韩国、美国、英国、德国、加拿大、澳大利亚、法国、荷兰及瑞士/爱尔兰/北欧/意西等）并排除香港、台湾、澳门与俄罗斯等不支持地区，避免因俄罗斯等节点延迟较低而被自动选中。注意 Loon 的 `url-test`（`Auto`）应直接测速实体节点池（`Auto_Filter`），不应在 `url-test` 内再嵌套 `HK-Auto`、`JP-Auto` 等子 `url-test` 组；需要按国家单独固定或手动切换时，直接在 `Proxy`（`select` 组）或对应服务组选 `HK-Auto`～`UK-Auto` 即可。Loon 的节点测速结果也不能直接证明流媒体、AI 或游戏服务可用，例如部分小机场若不含英国或台湾节点，需在对应策略组改选其他可用地区或节点。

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
| `AI-Auto` / 地区自动池 `url` | `http://cp.cloudflare.com/generate_204` | 各自动池优选低延迟节点（周期 `600` 秒，容差 `60` 毫秒） |
| `Fallback url` | `http://cp.cloudflare.com/generate_204` | 判断候选节点可达性 |
| `Fallback interval` | 900 秒 | 故障切换检测周期 |
| `Fallback max-timeout` | 2200 毫秒 | 超时节点视为不可用 |
| `test-timeout` | 3 秒 | 原生测速超时 |
| `internet-test-url` | `http://wifi.vivo.com.cn/generate_204` | 直连互联网检测，**不用于上述节点测速** |

节点测速仅验证当前出口到对应探测地址的连通性与延迟；若某条线路延迟很低但目标应用仍无法访问，检查该应用的单独策略与节点，而不是自动改为直连。

参考：[Loon 节点筛选](https://nsloon.app/docs/Node/nodefilter/) · [Loon 策略组](https://nsloon.app/docs/Policy/policygroup/) · [DNS 设置](./DNS_PRIVACY.md)
