"""Active production route and manifest regression coverage."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from release_engine import check, render
from route_diagnostics import Router

LOCAL_TRAE = ("DOMAIN,trae-api-sg.mchost.guru,AI", "DOMAIN,trae-api-us.mchost.guru,AI")
DIRECT_GROUPS = ("Apple", "Microsoft", "Bilibili", "Speedtest")


class CurrentRoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = (ROOT / "LoonKit.lcf").read_bytes()
        cls.manifest = json.loads((ROOT / "build/release_manifest.json").read_text())
        cls.router = Router()

    def test_exact_reviewed_runtime_diff(self):
        self.assertEqual(self.current, render(ROOT))
        self.assertEqual(self.current.decode().splitlines()[0], "# LoonKit " + json.loads((ROOT / "build/release_spec.json").read_text())["stable_release_version"])
        group_section = self.current.decode().split("[Proxy Group]\n", 1)[1].split("\n[", 1)[0]
        for group in DIRECT_GROUPS:
            self.assertIn(group + " = select,DIRECT,Proxy,Auto,Fallback,", group_section)
            self.assertIn(",ALL_Filter,", [line for line in group_section.splitlines() if line.startswith(group + " =")][0])
        self.assertIn("Line = select,Proxy,Auto,Fallback,", group_section)

    def test_trae_routing_not_taken_by_tiktok_or_cn(self):
        local = [x.strip() for x in self.current.decode().split("[Rule]\n", 1)[1].split("\n[", 1)[0].splitlines() if x.strip()]
        for line in LOCAL_TRAE:
            if line in local:
                self.assertEqual(self.router.match(line.split(",")[1])["predicted_policy"], "AI")
        if any("trae.ai" in line for line in local):
            self.assertEqual(self.router.match("trae.ai")["predicted_policy"], "AI")
        self.assertEqual(self.router.match("tiktok.com")["predicted_policy"], "TikTok")
        self.assertEqual(self.router.match("raw.githubusercontent.com")["predicted_policy"], "Proxy")
        self.assertEqual(self.router.match("statsig.anthropic.com")["predicted_policy"], "Claude")
        self.assertEqual(self.router.match("anthropic.auth0.com")["predicted_policy"], "Claude")
        self.assertEqual(self.router.match("cdn.workos.com")["predicted_policy"], "ChatGPT")
        self.assertEqual(self.router.match("client-api.arkoselabs.com")["predicted_policy"], "ChatGPT")
        for host in ("www.gov.cn", "www.12306.cn", "icbc.com.cn", "wps.cn", "wechat.com", "mmbiz.qpic.cn", "servicewechat.com",
                     "aliyundrive.com", "autonavi.com", "95555.com", "dingtalk.cn", "www.iqiyi.com", "www.youku.com", "www.mgtv.com"):
            self.assertEqual(self.router.match(host)["predicted_policy"], "DIRECT", host)
        for host in ("manus.im", "midjourney.com", "lovable.dev", "v0.dev", "replit.com", "windsurf.com", "suno.com"):
            self.assertEqual(self.router.match(host)["predicted_policy"], "AI", host)
        for ad_host in ("api.iqiyi.com", "yk-ssp.ad.youku.com", "proxima.midjourney.com"):
            self.assertEqual(self.router.match(ad_host)["predicted_policy"], "AdBlock", ad_host)
        for line in LOCAL_TRAE:
            self.assertLessEqual(local.count(line), 1)

    def test_wechat_thumbnail_exception(self):
        for host in ("wxsnsdythumb.wxs.qq.com", "cdn.wxsnsdythumb.wxs.qq.com",
                     "mmsns.qpic.cn", "shmmsns.qpic.cn"):
            with self.subTest(host=host):
                self.assertEqual(self.router.match(host)["predicted_policy"], "DIRECT")
        self.assertEqual(self.router.match("wxsnsdy.wxs.qq.com")["predicted_policy"], "AdBlock")

    def test_checksum_and_immutable_resources(self):
        result = check(ROOT)
        group_section = self.current.decode().split("[Proxy Group]\n", 1)[1].split("\n[", 1)[0]
        self.assertEqual(result["version"], json.loads((ROOT / "build/release_spec.json").read_text())["stable_release_version"])
        self.assertEqual(result["resources"], self.manifest["remote_subscription_count"])
        self.assertEqual(result["groups"], len([line for line in group_section.splitlines() if line.strip() and not line.lstrip().startswith("#")]))
        self.assertEqual(result["matchers"], self.manifest["remote_rule_count"])


if __name__ == "__main__":
    unittest.main()
