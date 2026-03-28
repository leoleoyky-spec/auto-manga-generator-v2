#!/usr/bin/env python3
"""自動漫画生成アプリ - ナノバナナ+思考モードで高品質漫画を一括生成"""

import argparse
import logging
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

from src.image_generator import ImageGenerator

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="自動漫画生成アプリ（ナノバナナ+思考モード）")
    parser.add_argument("--scenario", required=True, help="シナリオファイルのパス")
    parser.add_argument("--style", required=True, help="参考イラスト画像のパス（画風指定）")
    parser.add_argument("--pages", type=int, default=1, help="生成ページ数")
    parser.add_argument("--panels-per-page", type=int, default=4, help="1ページあたりのコマ数")
    parser.add_argument("--output", default="output/", help="出力先ディレクトリ")
    parser.add_argument("--format", choices=["png", "pdf"], default="png", help="出力形式")
    args = parser.parse_args()

    # APIキー確認
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY が .env に設定されていません")
        logger.error("https://aistudio.google.com/ でAPIキーを取得してください")
        sys.exit(1)

    # 入力ファイル確認
    scenario_path = Path(args.scenario)
    style_path = Path(args.style)
    if not scenario_path.exists():
        logger.error(f"シナリオファイルが見つかりません: {scenario_path}")
        sys.exit(1)
    if not style_path.exists():
        logger.error(f"参考画像が見つかりません: {style_path}")
        sys.exit(1)

    # 出力ディレクトリ作成
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"=== 自動漫画生成開始（ナノバナナ+思考モード） ===")
    logger.info(f"シナリオ: {scenario_path}")
    logger.info(f"画風参考: {style_path}")
    logger.info(f"生成: {args.pages}ページ × {args.panels_per_page}コマ")

    # シナリオ読み込み
    scenario_text = scenario_path.read_text(encoding="utf-8")
    style_image_bytes = style_path.read_bytes()

    # 漫画ページを一括生成
    image_gen = ImageGenerator(api_key=api_key)
    pages = image_gen.generate_pages(
        scenario_text=scenario_text,
        style_image_bytes=style_image_bytes,
        num_pages=args.pages,
        panels_per_page=args.panels_per_page
    )

    # 出力
    for i, page_img in enumerate(pages):
        if args.format == "png":
            output_path = output_dir / f"manga_page_{i+1:03d}.png"
            page_img.save(str(output_path), "PNG")
        elif args.format == "pdf":
            output_path = output_dir / f"manga_page_{i+1:03d}.pdf"
            page_img.save(str(output_path), "PDF")
        logger.info(f"  → 保存: {output_path}")

    if pages:
        logger.info(f"=== 完了！{len(pages)}ページを {output_dir} に出力しました ===")
    else:
        logger.error("漫画の生成に失敗しました")
        sys.exit(1)


if __name__ == "__main__":
    main()
