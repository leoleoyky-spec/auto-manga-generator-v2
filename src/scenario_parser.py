"""シナリオ解析モジュール - シナリオテキストをコマごとのデータに分解"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, List, Dict

import google.generativeai as genai

logger = logging.getLogger(__name__)


class ScenarioParser:
    """シナリオテキストをコマ単位のJSON構造に分解する"""

    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel("gemini-2.0-flash")

    def parse(self, scenario_text: str, total_panels: int) -> List[Dict[str, Any]]:
        """シナリオテキストを解析してコマデータのリストを返す"""

        prompt = f"""あなたは漫画のシナリオを解析するアシスタントです。
以下のシナリオテキストを読み、{total_panels}コマの漫画に分解してください。

【出力ルール】
- 必ずJSON配列のみを返してください（説明文不要）
- 各要素は以下の構造にしてください：

```json
[
  {{
    "panel_number": 1,
    "scene_description": "画像生成用の場面描写。背景・人物の動作・表情・光の方向を具体的に。英語で記述。",
    "scene_description_ja": "日本語での場面描写（確認用）",
    "characters": ["登場キャラ名"],
    "dialogue": [
      {{
        "character": "キャラ名",
        "text": "セリフ（日本語）",
        "position": "top-right",
        "type": "normal"
      }}
    ],
    "composition": "構図の指示（クローズアップ、ミディアムショット等）"
  }}
]
```

【positionの選択肢】
- "top-left", "top-right", "top-center"
- "bottom-left", "bottom-right", "bottom-center"

【typeの選択肢】
- "normal": 通常のセリフ（吹き出し）
- "shout": 叫び・強調（ギザギザ吹き出し）
- "thought": 心の中の声（もくもく吹き出し）
- "narration": ナレーション（四角い枠）

【重要】
- scene_descriptionは英語で、Gemini画像生成に直接使えるプロンプトにする
- キャラクターの外見（髪型・服装・年齢・体型）を毎回含める
- 構図は具体的に（カメラアングル・距離感・フレーミング）
- セリフがないコマも含めてOK（dialogueを空配列に）
- 必ず{total_panels}コマ分を生成すること

---
シナリオ:
{scenario_text}
"""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            # JSON部分を抽出（```json ... ``` で囲まれている場合に対応）
            json_match = re.search(r'\[[\s\S]*\]', text)
            if json_match:
                panels = json.loads(json_match.group())
            else:
                raise ValueError("JSONが見つかりませんでした")

            # バリデーション
            for panel in panels:
                if "panel_number" not in panel:
                    raise ValueError("panel_numberが欠落しています")
                if "scene_description" not in panel:
                    raise ValueError("scene_descriptionが欠落しています")
                if "dialogue" not in panel:
                    panel["dialogue"] = []

            logger.info(f"シナリオ解析完了: {len(panels)}コマ")
            return panels

        except json.JSONDecodeError as e:
            logger.error(f"JSON解析エラー: {e}")
            logger.error(f"Geminiの応答: {text[:500]}")
            raise
        except Exception as e:
            logger.error(f"シナリオ解析エラー: {e}")
            raise

    def parse_simple(self, scenario_text: str) -> List[Dict[str, Any]]:
        """シンプルなフォーマット（【コマN】形式）を直接パースする（API不使用）"""
        panels = []
        current_panel = None

        for line in scenario_text.split("\n"):
            line = line.strip()
            if not line:
                continue

            # コマ番号の検出
            panel_match = re.match(r'【コマ(\d+)】', line)
            if panel_match:
                if current_panel:
                    panels.append(current_panel)
                current_panel = {
                    "panel_number": int(panel_match.group(1)),
                    "scene_description": "",
                    "scene_description_ja": "",
                    "characters": [],
                    "dialogue": [],
                    "composition": ""
                }
                continue

            if current_panel is None:
                continue

            # 場面描写
            if line.startswith("場面:") or line.startswith("場面："):
                current_panel["scene_description_ja"] = line.split(":", 1)[-1].strip() if ":" in line else line.split("：", 1)[-1].strip()
                current_panel["scene_description"] = current_panel["scene_description_ja"]

            # 構図
            elif line.startswith("構図:") or line.startswith("構図："):
                current_panel["composition"] = line.split(":", 1)[-1].strip() if ":" in line else line.split("：", 1)[-1].strip()

            # セリフ（キャラ名: 「セリフ」形式）
            elif "「" in line and "」" in line:
                char_match = re.match(r'(.+?)[：:].*?「(.+?)」', line)
                if char_match:
                    char_name = char_match.group(1).strip()
                    dialogue_text = char_match.group(2).strip()
                    if char_name not in current_panel["characters"]:
                        current_panel["characters"].append(char_name)

                    position = "top-right" if len(current_panel["dialogue"]) % 2 == 0 else "top-left"
                    current_panel["dialogue"].append({
                        "character": char_name,
                        "text": dialogue_text,
                        "position": position,
                        "type": "normal"
                    })

        if current_panel:
            panels.append(current_panel)

        return panels
