"""自動漫画生成パイプラインのテスト"""

import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.scenario_parser import ScenarioParser
from src.speech_bubble import SpeechBubbleRenderer
from src.layout_engine import LayoutEngine
from src.utils import load_image, save_image, image_to_bytes


# ============================================================
# ScenarioParser テスト
# ============================================================

class TestScenarioParserSimple:
    """parse_simple（API不要）のテスト"""

    SAMPLE_SCENARIO = """タイトル: テスト漫画
キャラクター: テスト太郎（男性）

---

【コマ1】
場面: 公園のベンチに座る男性。晴れた日。
テスト太郎: 「いい天気だな」
構図: ミディアムショット

【コマ2】
場面: 空を見上げる男性。青い空に白い雲。
テスト太郎: 「今日は何をしようかな」
構図: ローアングル
"""

    def test_parse_simple_basic(self):
        parser = ScenarioParser.__new__(ScenarioParser)
        panels = parser.parse_simple(self.SAMPLE_SCENARIO)
        assert len(panels) == 2

    def test_parse_simple_panel_structure(self):
        parser = ScenarioParser.__new__(ScenarioParser)
        panels = parser.parse_simple(self.SAMPLE_SCENARIO)
        panel = panels[0]
        assert panel["panel_number"] == 1
        assert "公園" in panel["scene_description_ja"]
        assert len(panel["dialogue"]) == 1
        assert panel["dialogue"][0]["text"] == "いい天気だな"
        assert panel["dialogue"][0]["character"] == "テスト太郎"

    def test_parse_simple_characters(self):
        parser = ScenarioParser.__new__(ScenarioParser)
        panels = parser.parse_simple(self.SAMPLE_SCENARIO)
        assert "テスト太郎" in panels[0]["characters"]

    def test_parse_simple_composition(self):
        parser = ScenarioParser.__new__(ScenarioParser)
        panels = parser.parse_simple(self.SAMPLE_SCENARIO)
        assert panels[0]["composition"] == "ミディアムショット"
        assert panels[1]["composition"] == "ローアングル"

    def test_parse_simple_empty(self):
        parser = ScenarioParser.__new__(ScenarioParser)
        panels = parser.parse_simple("")
        assert len(panels) == 0

    def test_parse_simple_multiple_dialogues(self):
        scenario = """【コマ1】
場面: カフェ。
太郎: 「やあ」
花子: 「こんにちは」
構図: ツーショット
"""
        parser = ScenarioParser.__new__(ScenarioParser)
        panels = parser.parse_simple(scenario)
        assert len(panels) == 1
        assert len(panels[0]["dialogue"]) == 2
        assert panels[0]["dialogue"][0]["position"] == "top-right"
        assert panels[0]["dialogue"][1]["position"] == "top-left"


# ============================================================
# SpeechBubbleRenderer テスト
# ============================================================

class TestSpeechBubbleRenderer:
    """セリフ合成のテスト"""

    def setup_method(self):
        self.renderer = SpeechBubbleRenderer()

    def test_wrap_text(self):
        lines = self.renderer._wrap_text("これはテストです")
        assert len(lines) == 1
        assert lines[0] == "これはテストです"

    def test_wrap_text_long(self):
        text = "あ" * 20
        lines = self.renderer._wrap_text(text)
        assert len(lines) == 3  # 20 / 8 = 2.5 → 3行

    def test_calc_bubble_size(self):
        lines = ["テスト"]
        w, h = self.renderer._calc_bubble_size(lines)
        assert w > 0
        assert h > 0

    def test_calc_position_top_right(self):
        x, y = self.renderer._calc_position("top-right", 600, 800, 100, 50)
        assert x > 400  # 右寄り
        assert y < 50   # 上寄り

    def test_calc_position_bottom_left(self):
        x, y = self.renderer._calc_position("bottom-left", 600, 800, 100, 50)
        assert x < 50   # 左寄り
        assert y > 600   # 下寄り

    def test_render_all_no_dialogue(self):
        img = Image.new("RGB", (600, 800), "white")
        panel = {"dialogue": []}
        results = self.renderer.render_all([img], [panel])
        assert len(results) == 1
        assert results[0].size == (600, 800)

    def test_render_all_with_dialogue(self):
        img = Image.new("RGB", (600, 800), "white")
        panel = {
            "dialogue": [
                {"character": "テスト", "text": "こんにちは", "position": "top-right", "type": "normal"}
            ]
        }
        results = self.renderer.render_all([img], [panel])
        assert len(results) == 1

    def test_render_all_bubble_types(self):
        """全吹き出しタイプが描画できる"""
        for btype in ["normal", "shout", "thought", "narration"]:
            img = Image.new("RGB", (600, 800), "white")
            panel = {
                "dialogue": [
                    {"character": "テスト", "text": "テスト", "position": "top-right", "type": btype}
                ]
            }
            results = self.renderer.render_all([img], [panel])
            assert len(results) == 1


# ============================================================
# LayoutEngine テスト
# ============================================================

class TestLayoutEngine:
    """レイアウトエンジンのテスト"""

    def setup_method(self):
        self.engine = LayoutEngine(page_width=1200, page_height=1700, panels_per_page=4)

    def test_compose_pages_single(self):
        panels = [Image.new("RGB", (600, 800), "gray")]
        pages = self.engine.compose_pages(panels)
        assert len(pages) == 1
        assert pages[0].size == (1200, 1700)

    def test_compose_pages_four(self):
        panels = [Image.new("RGB", (600, 800), "gray") for _ in range(4)]
        pages = self.engine.compose_pages(panels)
        assert len(pages) == 1

    def test_compose_pages_multiple_pages(self):
        panels = [Image.new("RGB", (600, 800), "gray") for _ in range(8)]
        pages = self.engine.compose_pages(panels)
        assert len(pages) == 2

    def test_layout_1_panel(self):
        layout = self.engine._get_layout(1)
        assert len(layout) == 1

    def test_layout_2_panels(self):
        layout = self.engine._get_layout(2)
        assert len(layout) == 2

    def test_layout_4_panels(self):
        layout = self.engine._get_layout(4)
        assert len(layout) == 4
        # 2x2グリッド: 各コマが重ならないことを確認
        for i, (x1, y1, w1, h1) in enumerate(layout):
            for j, (x2, y2, w2, h2) in enumerate(layout):
                if i >= j:
                    continue
                # 重ならない
                assert (x1 + w1 <= x2 or x2 + w2 <= x1 or
                        y1 + h1 <= y2 or y2 + h2 <= y1)

    def test_layout_6_panels(self):
        layout = self.engine._get_layout(6)
        assert len(layout) == 6

    def test_fit_image_maintains_ratio(self):
        img = Image.new("RGB", (300, 400))
        resized = self.engine._fit_image(img, 150, 200)
        # アスペクト比が維持される
        original_ratio = 300 / 400
        new_ratio = resized.size[0] / resized.size[1]
        assert abs(original_ratio - new_ratio) < 0.01

    def test_fit_image_does_not_exceed(self):
        img = Image.new("RGB", (1000, 1000))
        resized = self.engine._fit_image(img, 200, 300)
        assert resized.size[0] <= 200
        assert resized.size[1] <= 300


# ============================================================
# utils テスト
# ============================================================

class TestUtils:
    """ユーティリティのテスト"""

    def test_image_to_bytes(self):
        img = Image.new("RGB", (100, 100), "red")
        data = image_to_bytes(img)
        assert isinstance(data, bytes)
        assert len(data) > 0

    def test_save_and_load(self, tmp_path):
        img = Image.new("RGB", (100, 100), "blue")
        path = tmp_path / "test.png"
        save_image(img, path)
        loaded = load_image(path)
        assert loaded.size == (100, 100)


# ============================================================
# テンプレートファイルテスト
# ============================================================

class TestTemplates:
    """テンプレートファイルの存在と構造を確認"""

    TEMPLATES_DIR = Path(__file__).parent.parent / "templates"

    def test_layout_templates_exist(self):
        layouts_dir = self.TEMPLATES_DIR / "layouts"
        for name in ["1panel.json", "2panel.json", "4panel.json", "6panel.json"]:
            assert (layouts_dir / name).exists(), f"{name} が見つかりません"

    def test_layout_templates_valid_json(self):
        layouts_dir = self.TEMPLATES_DIR / "layouts"
        for f in layouts_dir.glob("*.json"):
            data = json.loads(f.read_text())
            assert "name" in data
            assert "panels" in data
            assert len(data["panels"]) > 0
            for panel in data["panels"]:
                assert "x" in panel
                assert "y" in panel
                assert "width" in panel
                assert "height" in panel

    def test_bubble_templates_exist(self):
        bubbles_dir = self.TEMPLATES_DIR / "bubbles"
        for name in ["normal.png", "shout.png", "thought.png"]:
            assert (bubbles_dir / name).exists(), f"{name} が見つかりません"

    def test_bubble_templates_loadable(self):
        bubbles_dir = self.TEMPLATES_DIR / "bubbles"
        for f in bubbles_dir.glob("*.png"):
            img = Image.open(f)
            assert img.size[0] > 0
            assert img.size[1] > 0
