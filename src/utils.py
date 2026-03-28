"""ユーティリティ関数"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Union

from PIL import Image


def load_image(path: Union[str, Path]) -> Image.Image:
    """画像ファイルを読み込む"""
    return Image.open(str(path)).convert("RGB")


def save_image(image: Image.Image, path: Union[str, Path], format: str = "PNG"):
    """画像を保存"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    image.save(str(path), format)


def image_to_bytes(image: Image.Image, format: str = "PNG") -> bytes:
    """PIL ImageをバイトデータをPILに変換"""
    buffer = io.BytesIO()
    image.save(buffer, format=format)
    return buffer.getvalue()
