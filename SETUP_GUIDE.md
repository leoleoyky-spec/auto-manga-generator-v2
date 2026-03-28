# 自動漫画生成アプリ - セットアップガイド

## Claude Codeで作る手順（コピペでOK）

---

## ① Gemini APIキーを取得する

1. https://aistudio.google.com/ にアクセス
2. Googleアカウントでログイン
3. 左メニュー「Get API key」→「Create API key」
4. キーをコピーしておく（sk-xxxxxxx の形式）

---

## ② Claude Codeでプロジェクトを作る

Claude Codeを開いて、以下を順番に実行：

```bash
# 1. プロジェクトフォルダに移動（すでにファイルがある場合）
cd auto-manga-generator

# 2. .envファイルを作成（APIキーを設定）
echo 'GEMINI_API_KEY=ここにAPIキーを貼る' > .env

# 3. Python依存パッケージをインストール
pip install -r requirements.txt

# 4. 日本語フォントをインストール
# Ubuntu/Debian
sudo apt-get install -y fonts-noto-cjk
# macOS（Homebrewの場合）
# brew install --cask font-noto-sans-cjk-jp
```

---

## ③ 動作テスト

```bash
# サンプルシナリオで1ページ（4コマ）生成
python main.py \
  --scenario input/scenario.txt \
  --style input/reference_style.png \
  --pages 1

# output/ フォルダに漫画画像が生成される
```

---

## ④ 本番使用

```bash
# 10ページ（40コマ）の漫画を生成
python main.py \
  --scenario input/my_story.txt \
  --style input/my_illustration.png \
  --pages 10 \
  --panels-per-page 4 \
  --format png

# 100枚生成する場合（1ページ1コマ × 100ページ）
python main.py \
  --scenario input/long_story.txt \
  --style input/my_illustration.png \
  --pages 100 \
  --panels-per-page 1
```

---

## シナリオの書き方

以下のフォーマットで書く：

```
タイトル: ○○○○
キャラクター: キャラ名（特徴）、キャラ名（特徴）

---

【コマ1】
場面: 場面の説明
キャラ名: 「セリフ」
構図: カメラアングルの指示

【コマ2】
場面: ...
```

シナリオは自由に書いてOK。Gemini APIが自動的にコマに分解してくれる。

---

## よくある問題と対策

### 画風がコマごとにバラバラになる
→ 参考画像を複数用意して、シナリオにキャラの外見（髪型・服装・体型）を細かく書く

### APIエラーが出る
→ レート制限。RATE_LIMIT_DELAY（image_generator.py内）を10秒に上げる

### セリフが画像からはみ出す
→ MAX_CHARS_PER_LINE（speech_bubble.py内）を6に下げる

### 生成が遅い
→ 100枚の場合、5秒間隔 × 100 = 約8分。これが最短ペース

---

## カスタマイズポイント

| 変更したい内容 | 編集するファイル | 変数名 |
|---|---|---|
| 画像生成の待ち時間 | src/image_generator.py | RATE_LIMIT_DELAY |
| 1行の文字数 | src/speech_bubble.py | MAX_CHARS_PER_LINE |
| フォントサイズ | src/speech_bubble.py | FONT_SIZE |
| コマ間の余白 | src/layout_engine.py | PANEL_MARGIN |
| ページの余白 | src/layout_engine.py | PAGE_MARGIN |
| 出力画像サイズ | main.py | --width, --height |
