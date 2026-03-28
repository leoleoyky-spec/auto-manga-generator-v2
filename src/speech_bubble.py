"""セリフ合成モジュール - 画像に吹き出しとセリフテキストを合成（プロ品質版）"""
from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any, Optional

from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)


class SpeechBubbleRenderer:
    """漫画コマ画像にプロ品質のセリフ吹き出しを描画する"""

    # フォントサイズ
    FONT_SIZE = 28
    # 文字間隔（縦書き）
    CHAR_SPACING = 4
    # 行間隔（縦書きでは列間隔）
    LINE_SPACING = 8
    # 吹き出し内のパディング
    PADDING = 22
    # 1行（列）あたりの最大文字数
    MAX_CHARS_PER_COL = 10

    def __init__(self, font_path: Optional[str] = None):
        """フォントパスを指定（Noneの場合はシステムフォントを検索）"""
        self.font_path = font_path or self._find_japanese_font()
        if self.font_path:
            self.font = ImageFont.truetype(self.font_path, self.FONT_SIZE)
            self.font_small = ImageFont.truetype(self.font_path, self.FONT_SIZE - 6)
        else:
            logger.warning("日本語フォントが見つかりません。デフォルトフォントを使用します。")
            self.font = ImageFont.load_default()
            self.font_small = self.font

    def _find_japanese_font(self) -> Optional[str]:
        """システムから日本語フォントを検索"""
        candidates = [
            "fonts/NotoSansJP-Bold.ttf",
            "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
            "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansJP-Bold.ttf",
            "C:\\Windows\\Fonts\\msgothic.ttc",
        ]
        for path in candidates:
            if Path(path).exists():
                return path
        return None

    def render_all(
        self,
        panel_images: list[Image.Image],
        panels: list[dict[str, Any]]
    ) -> list[Image.Image]:
        """全コマにセリフを合成"""
        results = []
        for img, panel in zip(panel_images, panels):
            rendered = self._render_panel(img.copy(), panel)
            results.append(rendered)
        return results

    def _render_panel(
        self,
        image: Image.Image,
        panel: dict[str, Any]
    ) -> Image.Image:
        """1コマにセリフを合成"""
        dialogues = panel.get("dialogue", [])
        if not dialogues:
            return image

        img_w, img_h = image.size

        for dialogue in dialogues:
            text = dialogue.get("text", "")
            position = dialogue.get("position", "top-right")
            bubble_type = dialogue.get("type", "normal")

            if not text:
                continue

            # 縦書きレイアウトを計算
            columns = self._split_to_columns(text)
            bubble_w, bubble_h = self._calc_bubble_size_vertical(columns)

            # 位置を計算
            x, y = self._calc_position(position, img_w, img_h, bubble_w, bubble_h)

            # 半透明レイヤーに吹き出しを描画
            bubble_layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(bubble_layer)

            # 吹き出しを描画
            self._draw_bubble(draw, x, y, bubble_w, bubble_h, bubble_type, position)

            # 合成
            if image.mode != "RGBA":
                image = image.convert("RGBA")
            image = Image.alpha_composite(image, bubble_layer)

            # テキストを描画（メイン画像に直接）
            draw_text = ImageDraw.Draw(image)
            self._draw_text_vertical(draw_text, x, y, bubble_w, bubble_h, columns)

        return image.convert("RGB")

    def _split_to_columns(self, text: str) -> list[str]:
        """テキストを縦書き用の列に分割"""
        # 句読点や記号での改行も考慮
        columns = []
        current = ""
        for char in text:
            current += char
            if len(current) >= self.MAX_CHARS_PER_COL:
                columns.append(current)
                current = ""
        if current:
            columns.append(current)
        return columns

    def _calc_bubble_size_vertical(self, columns: list[str]) -> tuple[int, int]:
        """縦書き吹き出しのサイズを計算"""
        # 各文字の幅と高さを取得
        bbox = self.font.getbbox("あ")
        char_w = bbox[2] - bbox[0]
        char_h = bbox[3] - bbox[1]

        num_cols = len(columns)
        max_chars = max(len(col) for col in columns)

        # 幅 = 列数 × (文字幅 + 行間) + パディング
        bubble_w = num_cols * (char_w + self.LINE_SPACING) + self.PADDING * 2
        # 高さ = 最大文字数 × (文字高さ + 文字間隔) + パディング
        bubble_h = max_chars * (char_h + self.CHAR_SPACING) + self.PADDING * 2

        # 最小サイズ
        bubble_w = max(bubble_w, 60)
        bubble_h = max(bubble_h, 60)

        return int(bubble_w), int(bubble_h)

    def _calc_position(
        self,
        position: str,
        img_w: int,
        img_h: int,
        bubble_w: int,
        bubble_h: int
    ) -> tuple[int, int]:
        """吹き出しの位置を計算"""
        margin = 20
        tail_space = 20

        positions = {
            "top-left": (margin, margin),
            "top-center": ((img_w - bubble_w) // 2, margin),
            "top-right": (img_w - bubble_w - margin, margin),
            "bottom-left": (margin, img_h - bubble_h - margin - tail_space),
            "bottom-center": ((img_w - bubble_w) // 2, img_h - bubble_h - margin - tail_space),
            "bottom-right": (img_w - bubble_w - margin, img_h - bubble_h - margin - tail_space),
            "center": ((img_w - bubble_w) // 2, (img_h - bubble_h) // 2),
        }

        return positions.get(position, positions["top-right"])

    def _draw_bubble(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        w: int,
        h: int,
        bubble_type: str,
        position: str
    ):
        """プロ品質の吹き出しを描画"""
        if bubble_type == "normal":
            self._draw_rounded_bubble(draw, x, y, w, h, position)
        elif bubble_type == "shout":
            self._draw_spiky_bubble(draw, x, y, w, h)
        elif bubble_type == "thought":
            self._draw_cloud_bubble(draw, x, y, w, h)
        elif bubble_type == "narration":
            draw.rounded_rectangle(
                [x, y, x + w, y + h],
                radius=5,
                fill=(255, 255, 255, 245),
                outline=(0, 0, 0, 255),
                width=2
            )

    def _draw_rounded_bubble(self, draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, position: str):
        """角丸の吹き出し + しっぽ"""
        radius = min(w, h) // 4
        radius = min(radius, 25)

        # 白い角丸矩形（本体）
        draw.rounded_rectangle(
            [x, y, x + w, y + h],
            radius=radius,
            fill=(255, 255, 255, 250),
            outline=(0, 0, 0, 255),
            width=3
        )

        # しっぽ（位置に応じて方向を変える）
        if "bottom" in position:
            # 下にある吹き出し → しっぽは上向き
            pass  # 下寄りの場合はしっぽなし（キャラの上にあるため）
        else:
            # 上にある吹き出し → しっぽは下向き
            tail_x = x + w // 2
            tail_y = y + h
            # 白い三角形
            points = [
                (tail_x - 8, tail_y - 2),
                (tail_x + 8, tail_y - 2),
                (tail_x + 12, tail_y + 18)
            ]
            draw.polygon(points, fill=(255, 255, 255, 250), outline=(0, 0, 0, 255), width=2)
            # 付け根の境界線を消す
            draw.line(
                [(tail_x - 7, tail_y - 1), (tail_x + 7, tail_y - 1)],
                fill=(255, 255, 255, 250),
                width=5
            )

    def _draw_spiky_bubble(self, draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int):
        """ギザギザ吹き出し（叫び）"""
        cx, cy = x + w // 2, y + h // 2
        rx, ry = w // 2, h // 2
        num_spikes = 14

        # まず白で塗りつぶし
        draw.ellipse([x - 3, y - 3, x + w + 3, y + h + 3], fill=(255, 255, 255, 250))

        points = []
        for i in range(num_spikes * 2):
            angle = (2 * math.pi * i) / (num_spikes * 2)
            if i % 2 == 0:
                r_x, r_y = rx + 12, ry + 12
            else:
                r_x, r_y = rx - 8, ry - 8
            px = cx + int(r_x * math.cos(angle))
            py = cy + int(r_y * math.sin(angle))
            points.append((px, py))

        draw.polygon(points, fill=(255, 255, 255, 250), outline=(0, 0, 0, 255), width=3)

    def _draw_cloud_bubble(self, draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int):
        """もくもく吹き出し（心の声）"""
        cx, cy = x + w // 2, y + h // 2
        rx, ry = w // 2, h // 2

        # 背景の白い楕円
        draw.ellipse([x - 5, y - 5, x + w + 5, y + h + 5], fill=(255, 255, 255, 250))

        # 雲の縁
        num_circles = 12
        for i in range(num_circles):
            angle = (2 * math.pi * i) / num_circles
            circle_r = min(w, h) // 5
            px = cx + int((rx - circle_r // 3) * math.cos(angle))
            py = cy + int((ry - circle_r // 3) * math.sin(angle))
            draw.ellipse(
                [px - circle_r, py - circle_r, px + circle_r, py + circle_r],
                fill=(255, 255, 255, 250),
                outline=(0, 0, 0, 200),
                width=2
            )

        # 中央を塗りつぶして内側の線を消す
        draw.ellipse(
            [x + 15, y + 15, x + w - 15, y + h - 15],
            fill=(255, 255, 255, 250)
        )

        # もくもくのしっぽ（小さい丸3つ）
        for i in range(3):
            sr = 8 - i * 2
            sx = cx + 15 + i * 12
            sy = y + h + 3 + i * 10
            draw.ellipse(
                [sx - sr, sy - sr, sx + sr, sy + sr],
                fill=(255, 255, 255, 250),
                outline=(0, 0, 0, 200),
                width=1
            )

    def _draw_text_vertical(
        self,
        draw: ImageDraw.ImageDraw,
        x: int,
        y: int,
        bubble_w: int,
        bubble_h: int,
        columns: list[str]
    ):
        """縦書きでテキストを描画（右から左へ）"""
        bbox = self.font.getbbox("あ")
        char_w = bbox[2] - bbox[0]
        char_h = bbox[3] - bbox[1]

        col_width = char_w + self.LINE_SPACING
        total_cols_w = len(columns) * col_width

        # 右から左に列を配置（日本語の縦書き）
        start_x = x + self.PADDING + total_cols_w - col_width

        for col_idx, column in enumerate(columns):
            col_x = start_x - col_idx * col_width

            # 列内の文字を上から下に配置
            total_text_h = len(column) * (char_h + self.CHAR_SPACING)
            start_y = y + (bubble_h - total_text_h) // 2

            for char_idx, char in enumerate(column):
                char_y = start_y + char_idx * (char_h + self.CHAR_SPACING)

                # 句読点の位置調整（右上寄せ）
                offset_x = 0
                offset_y = 0
                if char in "、，":
                    offset_x = char_w // 3
                    offset_y = -char_h // 4
                elif char in "。．":
                    offset_x = char_w // 3
                    offset_y = -char_h // 4
                elif char in "ー〜":
                    # 縦書きでは回転が必要だが、フォントによっては自動対応
                    pass
                elif char in "…！？":
                    pass

                draw.text(
                    (col_x + offset_x, char_y + offset_y),
                    char,
                    fill=(0, 0, 0, 255),
                    font=self.font
                )
