# 自動漫画生成アプリ - CLAUDE.md

## プロジェクト概要
シナリオテキスト＋参考イラスト画像を入力すると、同じ画風でセリフ入り漫画を指定枚数自動生成するCLIアプリ。

## 技術スタック
- **言語**: Python 3.11+
- **画像生成**: Google Gemini API（gemini-2.0-flash-exp）
- **画像処理**: Pillow（セリフ合成・コマ割り・吹き出し描画）
- **フォント**: Noto Sans JP（日本語対応）
- **出力**: PNG画像 / PDF

## ディレクトリ構造
```
auto-manga-generator/
├── CLAUDE.md              # このファイル
├── requirements.txt       # Python依存関係
├── .env                   # GEMINI_API_KEY=xxx（.gitignore対象）
├── main.py                # CLIエントリーポイント
├── src/
│   ├── __init__.py
│   ├── scenario_parser.py    # シナリオ→コマ分解
│   ├── image_generator.py    # Gemini API画像生成
│   ├── speech_bubble.py      # 吹き出し＋セリフ合成
│   ├── layout_engine.py      # コマ割りレイアウト
│   └── utils.py              # ユーティリティ
├── templates/
│   ├── layouts/              # コマ割りテンプレートJSON
│   │   ├── 1panel.json
│   │   ├── 2panel.json
│   │   ├── 4panel.json
│   │   └── 6panel.json
│   └── bubbles/              # 吹き出しテンプレート
│       ├── normal.png
│       ├── shout.png
│       └── thought.png
├── fonts/
│   └── NotoSansJP-Bold.ttf   # 日本語フォント
├── input/
│   ├── scenario.txt          # サンプルシナリオ
│   └── reference_style.png   # 参考イラスト画像
├── output/                   # 生成された漫画画像
└── tests/
    └── test_pipeline.py
```

## 処理フロー（パイプライン）

### Step 1: シナリオ解析（scenario_parser.py）
- シナリオテキストを受け取る
- Gemini APIでコマごとに分解（場面描写・セリフ・キャラ・構図）
- 出力: JSON配列

```json
[
  {
    "panel_number": 1,
    "scene_description": "カフェでコーヒーを飲む女性。窓際の席。午後の光。",
    "characters": ["ミカ"],
    "dialogue": [
      {"character": "ミカ", "text": "今日はいい天気だね", "position": "top-right", "type": "normal"}
    ],
    "composition": "ミディアムショット、正面"
  }
]
```

### Step 2: 画像生成（image_generator.py）
- 参考画像＋場面描写をGemini APIに送信
- プロンプト: 「この画風を完全に再現して、以下のシーンを描いてください：{場面描写}」
- 1コマずつ生成、レート制限に注意（1分あたり10リクエスト目安）
- 生成失敗時は最大3回リトライ

### Step 3: セリフ合成（speech_bubble.py）
- 生成画像にPillowで吹き出し描画
- セリフテキストを吹き出し内に配置
- 吹き出しの種類: normal（通常）, shout（叫び）, thought（心の声）
- 位置: top-left, top-right, bottom-left, bottom-right, center

### Step 4: レイアウト（layout_engine.py）
- コマ割りテンプレートに基づいて画像を配置
- 1ページに2〜6コマを配置
- 最終画像をPNG/PDFで出力

## 使い方

```bash
# 基本的な使い方
python main.py --scenario input/scenario.txt --style input/reference_style.png --pages 5

# オプション
python main.py \
  --scenario input/scenario.txt \    # シナリオファイル
  --style input/reference_style.png \ # 参考画像（画風）
  --pages 10 \                        # 生成ページ数
  --panels-per-page 4 \              # 1ページあたりのコマ数（デフォルト: 4）
  --output output/ \                  # 出力先
  --format png \                      # 出力形式（png/pdf）
  --width 1200 \                      # 出力画像の幅（px）
  --height 1700                       # 出力画像の高さ（px）
```

## シナリオファイルの書き方

```
タイトル: カフェでの出会い
キャラクター: ミカ（20代女性、黒髪ロング）、タケル（20代男性、短髪）

---

【コマ1】
場面: カフェの窓際席。午後の柔らかい光。
ミカ: 「今日はいい天気だね」
構図: ミディアムショット

【コマ2】
場面: カウンターでコーヒーを注文するタケル。
タケル: 「ブラックで」
構図: 横からのアングル

【コマ3】
場面: ミカがタケルに気づいて振り向く。
ミカ: 「あれ、タケルくん？」
構図: クローズアップ、驚いた表情

【コマ4】
場面: 二人が向かい合って座る。テーブルにコーヒー2つ。
タケル: 「久しぶりだね」
ミカ: 「うん、3年ぶりかな」
構図: ツーショット、ワイド
```

## Gemini API設定

### APIキー取得
1. https://aistudio.google.com/ にアクセス
2. 「Get API key」をクリック
3. APIキーを .env ファイルに設定

### モデル
- 画像生成: `gemini-2.0-flash-exp`（ネイティブ画像生成対応）
- シナリオ解析: `gemini-2.0-flash`（テキスト処理用）

### API呼び出しの注意点
- レート制限: 無料枠は1分あたり15リクエスト
- 画像生成は1リクエストにつき1枚
- 参考画像は毎回送信してスタイル一貫性を維持
- responseModalities: ["TEXT", "IMAGE"] を必ず指定

## 画風一貫性のための戦略

1. **参考画像を毎回添付**: 全コマ生成時に同じ参考画像を送る
2. **スタイルプロンプトを統一**: 画風の特徴をテキストでも細かく指定
3. **キャラ特徴の明文化**: 髪型・服装・体型を毎回プロンプトに含める
4. **シード値の活用**: 可能な場合はシード値を固定

## コーディング規約

- 型ヒント必須（Python type hints）
- docstring必須（Google style）
- エラーハンドリング: try-exceptで全API呼び出しをラップ
- ログ出力: loggingモジュール使用
- 環境変数: python-dotenv使用
- テスト: pytest使用

## 禁止事項

- APIキーのハードコーディング禁止
- 画像データのgitコミット禁止（.gitignoreに追加）
- 同期的な大量API呼び出し禁止（レート制限対策でsleep入れる）
