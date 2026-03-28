"""レイアウトエンジン - コマを漫画ページに配置"""
from __future__ import annotations

import logging
from typing import Any

from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)


class LayoutEngine:
    """漫画コマをページ上にレイアウトする"""

    # コマ間のマージン
    PANEL_MARGIN = 4
    # ページ外側のマージン
    PAGE_MARGIN = 8
    # 枠線の太さ
    BORDER_WIDTH = 2

    def __init__(
        self,
        page_width: int = 1200,
        page_height: int = 1700,
        panels_per_page: int = 4
    ):
        self.page_width = page_width
        self.page_height = page_height
        self.panels_per_page = panels_per_page

    def compose_pages(self, panel_images: list[Image.Image]) -> list[Image.Image]:
        """コマ画像をページに配置"""
        pages = []

        # コマをページ単位にグループ化
        for i in range(0, len(panel_images), self.panels_per_page):
            page_panels = panel_images[i:i + self.panels_per_page]
            page = self._compose_single_page(page_panels)
            pages.append(page)

        return pages

    def _compose_single_page(self, panels: list[Image.Image]) -> Image.Image:
        """1ページ分のレイアウトを作成"""
        page = Image.new("RGB", (self.page_width, self.page_height), color="white")
        draw = ImageDraw.Draw(page)

        num_panels = len(panels)
        layout = self._get_layout(num_panels)

        for panel_img, (x, y, w, h) in zip(panels, layout):
            # コマ画像をコマ全体にフィット（隙間なし）
            resized = self._fit_image(panel_img, w, h)
            page.paste(resized, (x, y))

            # 枠線を描画
            draw.rectangle(
                [x, y, x + w - 1, y + h - 1],
                outline="black",
                width=self.BORDER_WIDTH
            )

        return page

    def _get_layout(self, num_panels: int) -> list[tuple[int, int, int, int]]:
        """コマ数に応じたレイアウト（x, y, width, height）を返す"""
        content_w = self.page_width - self.PAGE_MARGIN * 2
        content_h = self.page_height - self.PAGE_MARGIN * 2
        mx = self.PAGE_MARGIN
        my = self.PAGE_MARGIN
        gap = self.PANEL_MARGIN

        if num_panels == 1:
            return [(mx, my, content_w, content_h)]

        elif num_panels == 2:
            # 上下2段
            h = (content_h - gap) // 2
            return [
                (mx, my, content_w, h),
                (mx, my + h + gap, content_w, h),
            ]

        elif num_panels == 3:
            # 上1段 + 下2列
            h_top = content_h // 3
            h_bottom = content_h - h_top - gap
            w_half = (content_w - gap) // 2
            return [
                (mx, my, content_w, h_top),
                (mx, my + h_top + gap, w_half, h_bottom),
                (mx + w_half + gap, my + h_top + gap, w_half, h_bottom),
            ]

        elif num_panels == 4:
            # 2×2グリッド
            w_half = (content_w - gap) // 2
            h_half = (content_h - gap) // 2
            return [
                (mx, my, w_half, h_half),
                (mx + w_half + gap, my, w_half, h_half),
                (mx, my + h_half + gap, w_half, h_half),
                (mx + w_half + gap, my + h_half + gap, w_half, h_half),
            ]

        elif num_panels == 5:
            # 上段2列 + 中段1列 + 下段2列
            w_half = (content_w - gap) // 2
            h_third = (content_h - gap * 2) // 3
            return [
                (mx, my, w_half, h_third),
                (mx + w_half + gap, my, w_half, h_third),
                (mx, my + h_third + gap, content_w, h_third),
                (mx, my + h_third * 2 + gap * 2, w_half, h_third),
                (mx + w_half + gap, my + h_third * 2 + gap * 2, w_half, h_third),
            ]

        elif num_panels >= 6:
            # 3×2グリッド
            w_half = (content_w - gap) // 2
            h_third = (content_h - gap * 2) // 3
            layout = []
            for row in range(3):
                for col in range(2):
                    if len(layout) < num_panels:
                        layout.append((
                            mx + col * (w_half + gap),
                            my + row * (h_third + gap),
                            w_half,
                            h_third
                        ))
            return layout[:num_panels]

        return [(mx, my, content_w, content_h)]

    def _fit_image(self, image: Image.Image, max_w: int, max_h: int) -> Image.Image:
        """画像をコマ全体にフィット（トリミングして隙間なし）"""
        img_w, img_h = image.size
        # コマ全体を埋めるようにリサイズ（cover方式）
        ratio = max(max_w / img_w, max_h / img_h)

        new_w = int(img_w * ratio)
        new_h = int(img_h * ratio)

        resized = image.resize((new_w, new_h), Image.Resampling.LANCZOS)

        # 中央からトリミング
        left = (new_w - max_w) // 2
        top = (new_h - max_h) // 2
        return resized.crop((left, top, left + max_w, top + max_h))
