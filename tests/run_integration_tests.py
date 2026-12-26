#!/usr/bin/env python3
from __future__ import annotations

import functools
import http.server
import json
import math
import pathlib
import shlex
import subprocess
import sys
import threading
import unittest

from playwright.sync_api import sync_playwright

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTRAST_SCRIPT = REPO_ROOT / "scripts" / "contrast.py"
DOM_AUDIT_SCRIPT = REPO_ROOT / "scripts" / "dom_audit.js"
FIXTURES_DIR = REPO_ROOT / "tests" / "fixtures"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import contrast as contrast_mod  # noqa: E402


class SilentHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return


class ContrastEngineV2IntegrationTests(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(CONTRAST_SCRIPT), *args],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )

    def test_wcag_and_apca_dual_track_benchmarks(self) -> None:
        expected_wcag = {
            "#9CA3AF": 2.54,
            "#999999": 2.85,
            "#767676": 4.54,
            "#6B7280": 4.83,
            "#595959": 7.00,
            "#4B5563": 7.56,
            "#E5E5EA": 1.26,
            "#8E8E93": 3.26,
        }
        batch_args = [f"{hex_code}|#FFFFFF" for hex_code in expected_wcag]
        proc = self.run_cli("--batch", *batch_args, "--json")
        payload = json.loads(proc.stdout)
        for item in payload:
            fg = item["fg_input"]
            self.assertAlmostEqual(item["ratio"], expected_wcag[fg], places=2)
            self.assertGreater(item["apca_lc"], 0.0)

        # 验证 APCA 正负极性（浅底深字为正，深底浅字为负）
        polarity_proc = self.run_cli("--batch", "#000000|#FFFFFF", "#FFFFFF|#000000", "--json")
        light_bg, dark_bg = json.loads(polarity_proc.stdout)
        self.assertGreater(light_bg["apca_lc"], 105.0)
        self.assertLess(dark_bg["apca_lc"], -105.0)

    def test_oklch_hue_preservation_and_dual_targets(self) -> None:
        proc = self.run_cli(
            "oklch(0.72 0.14 255)",
            "oklch(1 0 0)",
            "--suggest",
            "--target",
            "4.5",
            "--apca-target",
            "60",
            "--json",
        )
        res = json.loads(proc.stdout)
        self.assertLess(res["ratio"], 4.5)
        sug = res["suggestion"]
        self.assertGreaterEqual(sug["ratio"], 4.5)
        self.assertGreaterEqual(abs(sug["apca_lc"]), 60.0)
        self.assertTrue(sug["oklch"].startswith("oklch("))

        orig_oklch = contrast_mod.rgba_to_oklch(contrast_mod.parse_color("oklch(0.72 0.14 255)"))
        sugg_oklch = contrast_mod.rgba_to_oklch(contrast_mod.parse_color(sug["hex"]))
        hue_diff_deg = abs(math.degrees(orig_oklch.h_rad - sugg_oklch.h_rad)) % 360.0
        hue_diff_deg = min(hue_diff_deg, 360.0 - hue_diff_deg)
        self.assertLess(hue_diff_deg, 6.0)

        hsl_proc = self.run_cli(
            "hsl(220 15% 38%)",
            "#121212",
            "--suggest",
            "--target",
            "4.5",
            "--apca-target",
            "60",
            "--json",
        )
        hsl_res = json.loads(hsl_proc.stdout)
        self.assertEqual(hsl_res["suggestion"]["direction"], "lighten")
        self.assertGreaterEqual(hsl_res["suggestion"]["ratio"], 4.5)
        self.assertLessEqual(hsl_res["suggestion"]["apca_lc"], -60.0)

    def test_tinted_neutrals_palette_generator(self) -> None:
        proc = self.run_cli("--tinted-neutrals", "oklch(0.55 0.18 255)", "--json")
        palette = json.loads(proc.stdout)
        scale = palette["scale"]
        self.assertEqual(len(scale), 11)
        self.assertEqual([s["step"] for s in scale], ["50", "100", "200", "300", "400", "500", "600", "700", "800", "900", "950"])
        # 700..950 在白底上必须满足正文 >= 4.5:1，50..300 在 950 暗底上必须满足 >= 7.0:1
        by_step = {s["step"]: s for s in scale}
        self.assertGreaterEqual(by_step["700"]["wcag_on_white"], 4.5)
        self.assertGreaterEqual(by_step["200"]["wcag_on_950"], 10.0)
        mid_oklch = contrast_mod.rgba_to_oklch(contrast_mod.parse_color(by_step["500"]["hex"]))
        self.assertGreater(mid_oklch.c, 0.005)


class DocDrivenCliTests(unittest.TestCase):
    def test_all_documented_contrast_commands_execute(self) -> None:
        doc_files = [
            REPO_ROOT / "SKILL.md",
            REPO_ROOT / "README.md",
            REPO_ROOT / "README_EN.md",
            REPO_ROOT / "references" / "art-direction-and-grids.md",
        ]
        commands: list[tuple[pathlib.Path, str]] = []
        for doc in doc_files:
            text = doc.read_text(encoding="utf-8")
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith("python scripts/contrast.py "):
                    commands.append((doc, stripped))

        self.assertGreaterEqual(len(commands), 12)
        for doc, cmd in commands:
            argv = [sys.executable, *shlex.split(cmd)[1:]]
            proc = subprocess.run(argv, cwd=str(REPO_ROOT), capture_output=True, text=True)
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"Command in {doc.name} failed: {cmd}\nSTDERR: {proc.stderr}",
            )
            self.assertTrue(proc.stdout.strip(), msg=f"Empty stdout for command: {cmd}")


class BrowserDomAuditV2E2ETests(unittest.TestCase):
    server: http.server.ThreadingHTTPServer
    server_thread: threading.Thread
    base_url: str
    audit_source: str

    @classmethod
    def setUpClass(cls) -> None:
        handler = functools.partial(SilentHTTPRequestHandler, directory=str(FIXTURES_DIR))
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{port}"
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.audit_source = DOM_AUDIT_SCRIPT.read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_v2_visual_accidents_and_refined_dark_baseline(self) -> None:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                page.goto(f"{self.base_url}/defective_oklch_page.html", wait_until="networkidle")
                page.evaluate("() => document.fonts.ready")
                desktop = page.evaluate(self.audit_source)

                by_sel = {item["selector"]: item for item in desktop["contrastIssues"]}
                # 1. OKLCH 首屏副标题低对比（核心路径严重偏离 -> P0）与 .sr-only 过滤
                self.assertIn("p.low-contrast-oklch", by_sel)
                self.assertEqual(by_sel["p.low-contrast-oklch"]["suggestedSeverity"], "P0")
                self.assertIsInstance(by_sel["p.low-contrast-oklch"]["apcaLc"], (int, float))
                self.assertNotIn("span.sr-only", by_sel)

                # 2. CSS 渐变按钮亮端极值对比度失格检出
                self.assertIn("#bad-gradient-btn", by_sel)
                self.assertTrue(by_sel["#bad-gradient-btn"]["fromGradient"])

                # 3. 二维定级矩阵：页脚辅助小字临界轻微偏离（3.76:1）自动标为 P2 而非 P0
                self.assertIn("#footer-marginal", by_sel)
                self.assertTrue(by_sel["#footer-marginal"]["isAuxiliaryZone"])
                self.assertEqual(by_sel["#footer-marginal"]["suggestedSeverity"], "P2")

                # 4. Z-index 悬浮遮挡碰撞检出
                occluded_targets = {item["targetSelector"]: item["occludedBySelector"] for item in desktop["occlusionIssues"]}
                self.assertEqual(occluded_targets.get("#occluded-btn"), "#floating-blocker")

                # 5. 图片宽高比拉伸畸变检出（200x80 强行渲染为 120x120 无 object-fit: cover）
                distorted = [m for m in desktop["mediaIssues"] if m["type"] == "aspect-ratio-distortion"]
                self.assertTrue(any(m["selector"] == "#distorted-avatar" for m in distorted))

                # 6. 宏观垂直对齐轴线 Near-Miss（7px 错边）检出
                near_misses = [n["selector"] for n in desktop["structureAndTokens"]["nearMissAlignments"]]
                self.assertIn("#misaligned-section", near_misses)

                # 7. 既有控件边界 3:1、热区、排版几何检查保持完好
                self.assertIn("#weak-input", [i["selector"] for i in desktop["nonTextContrastIssues"]])
                self.assertIn("#tiny-icon-btn", [i["selector"] for i in desktop["touchTargetIssues"]])
                self.assertTrue(any(i["selector"] == "div.clipped-heading" for i in desktop["typography"]["clippedDescenderRisks"]))
                self.assertTrue(any(i["selector"] == "code.unscaled" for i in desktop["typography"]["inlineCodeSizeMismatch"]))
                self.assertTrue(any(i["selector"] == "p.wide-measure" for i in desktop["typography"]["wideMeasureParagraphs"]))
                self.assertTrue(any(i["selector"] == "h2.inverted-h2" for i in desktop["typography"]["headingSpacingIssues"]))
                self.assertTrue(any(i["childSelector"] == "div.inner-card-bad-radius" for i in desktop["structureAndTokens"]["nestedRadiusIssues"]))

                # 8. 移动端视口（390x844）检测
                page.set_viewport_size({"width": 390, "height": 844})
                mobile = page.evaluate(self.audit_source)
                self.assertGreater(mobile["meta"]["horizontalOverflowPx"], 0)
                mobile_a11y = {(i["type"], i["selector"]) for i in mobile["a11ySummary"]["issues"]}
                self.assertIn(("mobile-input-font-below-16px", "#weak-input"), mobile_a11y)
                page.close()

                # 9. 深色模式精致对照页（含 object-fit: cover 图片与严整对齐）：全部检测器零误报
                clean_page = browser.new_page(viewport={"width": 1440, "height": 900})
                clean_page.goto(f"{self.base_url}/refined_dark_page.html", wait_until="networkidle")
                clean_page.evaluate("() => document.fonts.ready")
                clean = clean_page.evaluate(self.audit_source)

                self.assertTrue(clean["meta"]["inferredDarkCanvas"])
                self.assertEqual(clean["contrastIssues"], [])
                self.assertEqual(clean["nonTextContrastIssues"], [])
                self.assertEqual(clean["touchTargetIssues"], [])
                self.assertEqual(clean["occlusionIssues"], [])
                self.assertEqual(clean["mediaIssues"], [])
                self.assertEqual(clean["a11ySummary"]["issues"], [])
                self.assertEqual(clean["typography"]["clippedDescenderRisks"], [])
                self.assertEqual(clean["typography"]["inlineCodeSizeMismatch"], [])
                self.assertEqual(clean["typography"]["wideMeasureParagraphs"], [])
                self.assertEqual(clean["typography"]["headingSpacingIssues"], [])
                self.assertEqual(clean["structureAndTokens"]["nestedRadiusIssues"], [])
                self.assertEqual(clean["structureAndTokens"]["nearMissAlignments"], [])
                clean_page.close()
            finally:
                browser.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
