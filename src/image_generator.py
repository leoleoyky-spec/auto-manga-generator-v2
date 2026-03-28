"""画像生成モジュール - Gemini API（ナノバナナ+思考モード）で漫画ページを一括生成"""
from __future__ import annotations

import io
import logging
import time
from typing import Any, Optional, List

from PIL import Image
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)


class ImageGenerator:
    """ナノバナナ+思考モードでシナリオ全体から漫画ページを一括生成する"""

    MAX_RETRIES = 3
    RATE_LIMIT_DELAY = 6

    def __init__(self, api_key: str):
        self.client = genai.Client(api_key=api_key)

    def generate_full_page(
        self,
        scenario_text: str,
        style_image: Image.Image,
        panels_per_page: int = 4
    ) -> Optional[Image.Image]:
        """シナリオ全体から漫画1ページを一括生成"""

        prompt = f"""あなたはプロの漫画家です。以下のシナリオと参考画像の画風をもとに、{panels_per_page}コマ漫画を1枚の画像として描いてください。

【参考画像について】
添付した参考画像の画風・キャラクターデザイン・色使い・タッチを完全に再現してください。

【描画ルール】
- {panels_per_page}コマ漫画を1枚の画像にまとめること
- 各コマにはクリーム色の枠線をつけ、コマ間は少し隙間を開けること
- 背景は水彩タッチのパステルカラーで丁寧に描くこと
- キャラクターの表情は豊かに、感情が伝わるように描くこと
- セリフは日本語の縦書きで、白い吹き出しの中に黒い文字で描くこと
- 効果音（オノマトペ）は大きな装飾文字で描くこと
- 吹き出しは楕円形で黒い縁取り、しっぽ付きにすること
- 全体的にかわいい少女漫画風のタッチで描くこと
- 高品質・高解像度で描くこと

【シナリオ】
{scenario_text}
"""

        for attempt in range(self.MAX_RETRIES):
            try:
                logger.info(f"  ページ生成中（思考モード、試行 {attempt + 1}）...")

                response = self.client.models.generate_content(
                    model="nano-banana-pro-preview",
                    contents=[prompt, style_image],
                    config=types.GenerateContentConfig(
                        response_modalities=["TEXT", "IMAGE"],
                        thinking_config=types.ThinkingConfig(
                            thinking_budget=2048
                        )
                    )
                )

                for part in response.candidates[0].content.parts:
                    if part.inline_data and part.inline_data.data:
                        image = Image.open(io.BytesIO(part.inline_data.data))
                        return image.convert("RGB")

                logger.warning(f"  画像なし（試行 {attempt + 1}/{self.MAX_RETRIES}）")

            except Exception as e:
                logger.warning(f"  エラー（試行 {attempt + 1}）: {e}")
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RATE_LIMIT_DELAY * 2)

        return None

    def generate_pages(
        self,
        scenario_text: str,
        style_image_bytes: bytes,
        num_pages: int = 1,
        panels_per_page: int = 4
    ) -> List[Image.Image]:
        """複数ページの漫画を生成"""
        style_pil = Image.open(io.BytesIO(style_image_bytes))
        pages = []

        # シナリオをページ単位に分割
        page_scenarios = self._split_scenario(scenario_text, num_pages, panels_per_page)

        for i, page_scenario in enumerate(page_scenarios):
            logger.info(f"ページ {i + 1}/{len(page_scenarios)} を生成中...")
            page = self.generate_full_page(
                scenario_text=page_scenario,
                style_image=style_pil,
                panels_per_page=panels_per_page
            )

            if page:
                pages.append(page)
                logger.info(f"  ページ {i + 1} 生成完了 ({page.size[0]}x{page.size[1]})")
            else:
                logger.warning(f"  ページ {i + 1} 生成失敗")

            if i < len(page_scenarios) - 1:
                time.sleep(self.RATE_LIMIT_DELAY)

        return pages

    def _split_scenario(self, scenario_text: str, num_pages: int, panels_per_page: int) -> List[str]:
        """シナリオをページ単位に分割"""
        import re

        # ヘッダー部分（タイトル、キャラクター情報）を抽出
        header = ""
        panels_text = scenario_text
        if "---" in scenario_text:
            parts = scenario_text.split("---", 1)
            header = parts[0].strip()
            panels_text = parts[1].strip()

        # コマを抽出
        panel_blocks = re.split(r'(?=【コマ\d+】)', panels_text)
        panel_blocks = [b.strip() for b in panel_blocks if b.strip()]

        # ページ単位にグループ化
        page_scenarios = []
        for i in range(0, len(panel_blocks), panels_per_page):
            page_panels = panel_blocks[i:i + panels_per_page]
            page_text = header + "\n\n---\n\n" + "\n\n".join(page_panels) if header else "\n\n".join(page_panels)
            page_scenarios.append(page_text)

        # ページ数が足りない場合は最後のシナリオを使う
        while len(page_scenarios) < num_pages:
            page_scenarios.append(page_scenarios[-1] if page_scenarios else scenario_text)

        return page_scenarios[:num_pages]
