"""Protect LoonKit's fixed group layout and balanced multi-subscription selection."""
import re
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "LoonKit.lcf"
REQUIRED_GROUPS = frozenset(("Proxy", "Auto", "Fallback", "AdBlock", "Final", "AI"))


def get_section(profile, heading):
    match = re.search(r"(?m)^\[" + re.escape(heading) + r"\]$", profile)
    if not match:
        raise AssertionError("Missing Loon section " + heading)
    rest = profile[match.end():]
    next_section = re.search(r"(?m)^\[[^\]]+\]$", rest)
    return rest[:next_section.start()] if next_section else rest


def settings(section):
    return {key.strip(): value.strip()
            for line in section.splitlines() if line.strip() and not line.lstrip().startswith("#")
            for key, sep, value in [line.partition("=")] if sep}


class PolicySelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = PROFILE.read_text(encoding="utf-8")
        cls.groups = settings(get_section(cls.profile, "Proxy Group"))
        cls.filters = settings(get_section(cls.profile, "Remote Filter"))
        cls.general = settings(get_section(cls.profile, "General"))

    def test_required_groups_and_unique_declarations(self):
        self.assertTrue(REQUIRED_GROUPS <= self.groups.keys())
        declarations = [line.partition("=")[0].strip()
                        for line in get_section(self.profile, "Proxy Group").splitlines()
                        if line.strip() and not line.lstrip().startswith("#")]
        self.assertEqual(len(declarations), len(set(declarations)))
        self.assertEqual(set(declarations), set(self.groups))

    def test_filters_isolate_manual_and_automatic_candidates(self):
        self.assertEqual(self.filters["ALL_Filter"], 'NameRegex, FilterKey = ".*"')
        region_pools = ("HK-Auto", "TW-Auto", "JP-Auto", "SG-Auto", "US-Auto", "UK-Auto")
        for name in ("Auto_Filter", "Fallback_Filter", "AI_Filter",
                     "HK_Filter", "TW_Filter", "JP_Filter", "SG_Filter", "US_Filter", "UK_Filter"):
            self.assertIn("FilterKey =", self.filters[name])
            self.assertIn("剩余", self.filters[name])
        self.assertTrue(self.groups["Proxy"].startswith(
            "select,Auto,Fallback,HK-Auto,TW-Auto,JP-Auto,SG-Auto,US-Auto,UK-Auto,ALL_Filter,"))
        self.assertTrue(self.groups["Auto"].startswith("url-test,Auto_Filter,"))
        self.assertTrue(self.groups["Fallback"].startswith("fallback,Fallback_Filter,"))
        for code in ("HK", "TW", "JP", "SG", "US", "UK", "AI"):
            self.assertTrue(self.groups[code + "-Auto"].startswith("url-test," + code + "_Filter,"), code)
        ai_pools = {"AI": ("Antigravity-Auto", "antigravity.google"),
                    "ChatGPT": ("ChatGPT-Auto", "chatgpt.com"),
                    "Gemini": ("Gemini-Auto", "gemini.google.com"),
                    "Claude": ("Claude-Auto", "claude.ai")}
        for service, (pool, host) in ai_pools.items():
            self.assertTrue(self.groups[service].startswith("select," + pool + ","))
            self.assertTrue(self.groups[pool].startswith(
                f"url-test,AI_Filter,url = https://{host}/,interval = 180,"))
        self.assertTrue(self.groups["TikTok"].startswith("select,AI-Auto,"))
        self.assertTrue(self.groups["動畫瘋"].startswith("select,TW-Auto,"))
        self.assertTrue(self.groups["Abema"].startswith("select,JP-Auto,"))
        self.assertTrue(self.groups["BBC"].startswith("select,UK-Auto,"))
        self.assertTrue(self.groups["Line"].startswith("select,Proxy,"))
        self.assertIn(",DIRECT,", self.groups["Paypal"])
        # All existing service selectors retain manual/auto/fallback access.
        auto_groups = {"Proxy", "Auto", "Fallback", "AI-Auto", "AdBlock", "Final", *region_pools}
        for name in self.groups:
            if name in auto_groups or self.groups[name].startswith("url-test,"):
                continue
            self.assertIn("ALL_Filter", self.groups[name], name)

    def test_direct_fallback_and_google_auth_defaults(self):
        self.assertTrue(self.groups["Final"].startswith("select,DIRECT,"))
        rules = get_section(self.profile, "Rule").splitlines()
        for host in ("accounts.google.com", "oauth2.googleapis.com"):
            self.assertIn(f"DOMAIN,{host},AI", rules)

    def test_google_can_follow_the_antigravity_ai_selector(self):
        members = self.groups["Google"].split(",")
        self.assertEqual(members[:2], ["select", "Proxy"])
        self.assertIn("AI", members[2:])

    def test_native_probe_address_is_consistent(self):
        probe = "http://cp.cloudflare.com/generate_204"
        self.assertEqual(self.general["proxy-test-url"], probe)
        for name in ("Auto", "Fallback", "AI-Auto",
                     "HK-Auto", "TW-Auto", "JP-Auto", "SG-Auto", "US-Auto", "UK-Auto"):
            self.assertIn("url = " + probe, self.groups[name])
        self.assertEqual(self.general["internet-test-url"],
                         "http://wifi.vivo.com.cn/generate_204")
        self.assertEqual(self.general["test-timeout"], "3")

    def test_balanced_intervals_and_failover_threshold(self):
        self.assertIn("interval = 600", self.groups["Auto"])
        self.assertIn("tolerance = 60", self.groups["Auto"])
        self.assertIn("interval = 900", self.groups["Fallback"])
        self.assertIn("max-timeout = 2200", self.groups["Fallback"])

    def test_small_and_large_subscription_names_have_no_default_exclusions(self):
        # Static filter-regex regression, not an actual Loon network performance test.
        info_nodes = [
            "剩余流量：120 GB", "套餐到期：2027-01-01", "官网：example.com",
            "香港 3x倍率", "香港 [2x]", "香港 IPLC 1.5x", "日本 x5 专线",
            "Traffic Reset in 12 days", "Expire: 2026-12-31",
        ]
        hk_tw_mo_nodes = ["HK 01", "HK01", "🇭🇰 香港-BGP", "TW 02", "TW02", "台湾家宽", "🇹🇼 Taiwan", "MO 01", "澳门节点"]
        blocked_ai_nodes = [
            "🇷🇺 俄罗斯 01", "俄罗斯 CN2", "RU Moscow", "莫斯科 02", "🇷🇺 俄罗斯-美国 01",
            "🇧🇾 白俄罗斯 01", "🇮🇷 伊朗 01", "🇰🇵 朝鲜 01", "🇹🇷 土耳其 伊斯坦布尔",
            "🇦🇷 阿根廷 01", "🇻🇳 越南 胡志明", "🇺🇦 乌克兰 基辅", "🇮🇳 印度 孟买",
        ]
        usable_ai_nodes = [
            "US 01", "US-Mobile 01", "Network-US 01", "广美 IEPL 1x",
            "Demo-JP 01", "🇯🇵 日本 01", "沪日 01",
            "SG 新加坡 01", "广新 IEPL", "🇰🇷 韩国 首尔",
            "UK London", "🇩🇪 德国 法兰克福", "🇨🇦 加拿大 多伦多", "Australia 01",
            "🇫🇷 法国 巴黎", "🇳🇱 荷兰 阿姆斯特丹",
        ]
        self.assertIsNotNone(re.search(self.filters["HK_Filter"].split('FilterKey = "', 1)[1].rstrip('"').replace("(?i)", ""), "香港 0.5x", re.IGNORECASE))
        for size in (1, 6, 120):
            nodes = [f"Airport-{(i % 3) + 1}-节点-{i}" for i in range(size)]
            for name in ("ALL_Filter", "Auto_Filter", "Fallback_Filter"):
                pattern = self.filters[name].split('FilterKey = "', 1)[1].rstrip('"').replace("(?i)", "")
                matched = [node for node in nodes if re.search(pattern, node, re.IGNORECASE)]
                self.assertEqual(matched, nodes, (size, name))
                if name != "ALL_Filter":
                    self.assertEqual([node for node in info_nodes if re.search(pattern, node, re.IGNORECASE)], [], name)
        ai_pattern = self.filters["AI_Filter"].split('FilterKey = "', 1)[1].rstrip('"').replace("(?i)", "")
        self.assertEqual([n for n in info_nodes if re.search(ai_pattern, n, re.IGNORECASE)], [])
        self.assertEqual([n for n in hk_tw_mo_nodes if re.search(ai_pattern, n, re.IGNORECASE)], [])
        self.assertEqual([n for n in blocked_ai_nodes if re.search(ai_pattern, n, re.IGNORECASE)], [])
        self.assertEqual([n for n in usable_ai_nodes if re.search(ai_pattern, n, re.IGNORECASE)], usable_ai_nodes)
        region_checks = {
            "HK_Filter": ("🇭🇰 香港 01 [1x]", "HK01", "香港 [3x]"),
            "TW_Filter": ("🇹🇼 台湾 HINET", "TW02", "Network-US 01"),
            "JP_Filter": ("🇯🇵 日本 01", "Demo-JP 01", "日本 3x"),
            "SG_Filter": ("🇸🇬 新加坡 01", "V2Ray-SG-02", "Australia 01"),
            "US_Filter": ("🇺🇸 美国 洛杉矶", "Network-US 01", "Russia Moscow"),
            "UK_Filter": ("🇬🇧 英国 伦敦", "UK London", "SG 新加坡 01"),
        }
        for fname, (pos1, pos2, neg) in region_checks.items():
            pat = self.filters[fname].split('FilterKey = "', 1)[1].rstrip('"').replace("(?i)", "")
            self.assertIsNotNone(re.search(pat, pos1, re.IGNORECASE), (fname, pos1))
            self.assertIsNotNone(re.search(pat, pos2, re.IGNORECASE), (fname, pos2))
            self.assertIsNone(re.search(pat, neg, re.IGNORECASE), (fname, neg))
        self.assertEqual(self.profile.splitlines()[0], "# LoonKit " + __import__("json").loads((ROOT / "build/release_spec.json").read_text())["stable_release_version"])

    def test_auto_prioritizes_latency_and_fallback_uses_order(self):
        # Confirm group strategy semantics; Loon makes actual runtime decisions.
        self.assertTrue(self.groups["Auto"].startswith("url-test,"))
        self.assertTrue(self.groups["Fallback"].startswith("fallback,"))
        self.assertNotIn("max-timeout =", self.groups["Auto"])
        self.assertNotIn("tolerance =", self.groups["Fallback"])

    def test_promoted_active_directives_match_frozen_candidate(self):
        import hashlib
        active = "\n".join(line for line in self.profile.splitlines()
                           if line.strip() and not line.lstrip().startswith("#")) + "\n"
        self.assertEqual(hashlib.sha256(active.encode("utf-8")).hexdigest(),
                         __import__('json').loads((ROOT/'build/release_manifest.json').read_text())['runtime_directives_sha256'])

    def test_no_internal_candidate_or_audit_comments_in_profile(self):
        comment_lines = [line for line in self.profile.splitlines()
                         if line.lstrip().startswith("#")]
        joined = "\n".join(comment_lines).lower()
        for word in ("candidate only", "pre-migration", "reviewed local", "fallback routes",
                     "提示两条", "两条检测路线"):
            self.assertNotIn(word, joined)

    def test_dns_mode(self):
        self.assertEqual(self.general["domain-reject-mode"],"DNS")
        self.assertEqual(self.general["dns-reject-mode"],"NoAnswer")

    def test_public_template_preserves_bing_and_independent_direct_probe(self):
        probe = "http://cp.cloudflare.com/generate_204"
        self.assertEqual(self.general["proxy-test-url"], probe)
        for group in ("Auto", "Fallback"):
            self.assertIn("url = " + probe, self.groups[group])
        self.assertEqual(self.general["internet-test-url"],
                         "http://wifi.vivo.com.cn/generate_204")
        self.assertNotEqual(self.general["internet-test-url"], probe)

    def test_dns_transport_contract_requires_explicit_review(self):
        expected = {
            "dns-server": "223.5.5.5,119.29.29.29,system",
            "doh-server": "https://dns.alidns.com/dns-query",
            "hijack-dns": "*:53",
            "ip-mode": "prefer-v4",
            "ipv6-vif": "auto",
            "disable-stun": "false",
            "udp-fallback-mode": "REJECT",
            "allow-wifi-access": "false",
        }
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertEqual(self.general.get(key), value)
        hosts = settings(get_section(self.profile, "Host"))
        self.assertEqual(hosts.get("dns.alidns.com"), "223.5.5.5")

    def test_living_user_docs_track_current_app_behavior(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        setup = (ROOT / "docs/SETUP_GUIDE.md").read_text(encoding="utf-8")
        nodes = (ROOT / "docs/NODE_SELECTION.md").read_text(encoding="utf-8")
        dns = (ROOT / "docs/DNS_PRIVACY.md").read_text(encoding="utf-8")
        app = (ROOT / "docs/LOON_APP_SETTINGS.md").read_text(encoding="utf-8")
        rules_doc = (ROOT / "rules/README.md").read_text(encoding="utf-8")
        diagnostics_doc = (ROOT / "docs/NETWORK_DIAGNOSTICS.md").read_text(encoding="utf-8")
        plugin = get_section(self.profile, "Plugin")
        self.assertNotIn("网络切换提醒", readme)
        self.assertEqual(plugin.count(".plugin, enabled=true"), 1)
        for field in ("ALL_Filter", "Auto_Filter", "Fallback_Filter"):
            self.assertIn(field, nodes)
        self.assertIn("http://cp.cloudflare.com/generate_204", readme)
        self.assertIn("http://cp.cloudflare.com/generate_204", nodes)
        self.assertIn("第一个可用节点", nodes)
        # Each navigation destination should own one task rather than repeat a setup checklist.
        self.assertIn("从空配置到可以使用", setup)
        self.assertIn("## 2. 导入并应用配置", setup)
        self.assertIn("## 4. 首次验收", setup)
        self.assertIn("配置托管、更新与覆盖风险", app)
        self.assertIn("三项检测的区别", diagnostics_doc)
        self.assertIn("分流规则：匹配范围与策略归属", rules_doc)
        self.assertIn("DNS 服务器", app)
        self.assertNotIn("DoH 流量模式", setup)
        self.assertNotIn("223.5.5.5", app)
        self.assertIn("加密 DNS 失败回退到普通 DNS", dns)
        self.assertIn("不能单靠一个开关判断整个设备的 DNS 路径", dns)
        # Resolver and routing specifics belong to the DNS reference, not the update guide.
        for doc in (readme, dns):
            self.assertIn("AliDNS", doc)
            self.assertIn("ECS", doc)
            self.assertIn("RULE", doc)
        self.assertIn("海外 DoH", dns)
        self.assertIn("查询回落", dns)
        self.assertIn("DNS 查询回落（隐私优先建议关闭）", readme)
        self.assertIn("DNS 服务器 → 查询回落 → 关闭", readme)
        self.assertIn("加密 DNS 查询失败时不会自动回落至普通 DNS", readme)
        self.assertIn("可能出现域名解析失败", readme)
        self.assertIn("独立于「DoH 流量模式」", readme)
        # The navigation calls the .plugin an entry definition, not editable source.
        self.assertIn("[插件定义文件](./release/Network_Diagnostics.plugin)", readme)
        self.assertIn("[诊断公共源码](./src/diagnostics/common.js)", readme)
        self.assertIn("Paypal 默认使用 `Proxy`", rules_doc)
        self.assertIn("disable-stun = false", app)
        self.assertIn("udp-fallback-mode = REJECT", app)

    def test_dns_routes_and_plugin_are_unchanged_in_scope(self):
        rules = get_section(self.profile, "Rule")
        self.assertIn("GEOIP,CN,DIRECT,no-resolve", rules)
        self.assertIn("FINAL,Final", rules)
        self.assertEqual(len([x for x in get_section(self.profile, "Plugin").splitlines()
                              if x.startswith("https://") and ".plugin" in x]), 1)


if __name__ == "__main__":
    unittest.main()
