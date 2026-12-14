# docspell-jp

[Docspell](https://github.com/eikek/docspell)（スキャン書類・メール添付を自動取り込みして整理する書類管理OSS・AGPL-3.0）に **日本語 UI（`ja`）を追加する**ための翻訳データと生成スクリプトです。Docspell の画面は Elm で書かれ、言葉は翻訳ファイルでなくソースコード内の `gb`/`de`/`fr` 定義にあるため、日本語を足すには各モジュールへ `ja` 定義をコード生成する必要があります。

- `i18n/ja-records/*.json` — レコード型 `gb` の項目名→日本語（91モジュール・563語）
- `i18n/ja-function-literals.json` — 関数型 `gb` 内の文字列→日本語（493語）
- `scripts/extract_gb.py` — 本家ソースから `gb` の文字列を抽出
- `scripts/gen_ja.py` — `i18n/` の訳を読み、本家ソースツリーに `ja` を生成（UiLanguage / Messages.elm / DateFormat.elm のパッチ＋全 Messages モジュールへの `ja` 追加）。`DOCSPELL_ELM_ROOT` で対象ツリーを指定
- `scripts/translate_*.py` — ローカルLLM(Ollama)で翻訳（再現用・`OLLAMA_URL` で指定）

## 使い方（本家ソースに日本語を足してビルド）

```bash
git clone https://github.com/eikek/docspell && cd docspell && git checkout v0.43.0
DOCSPELL_ELM_ROOT=$PWD/modules/webapp/src/main/elm python3 /path/to/docspell-jp/scripts/gen_ja.py
# ビルド: JDK17 + sbt + (modules/webapp で npm ci → node_modules/.bin を PATH に)
sbt "webapp/Compile/resources"
```
本家の master には日本語がすでに入っているので、このスクリプトを当てるのは正式版 v0.43.0 のソースです。ビルドすると `modules/webapp/target/scala-2.13/resource_managed/main/META-INF/resources/webjars/docspell-webapp/0.43.0/` に `docspell-app.js` と `docspell.css` ができます。

生成結果は v0.43.0 / master(0.44.0-SNAPSHOT) でビルドが通り、`docspell-app.js` に日本語が含まれることを確認済みです（2026-09-04）。

## 本家への取り込み
日本語 UI 言語の追加は、本家のプルリクエスト [#3349](https://github.com/eikek/docspell/pull/3349) として **2026-12-11 に master へ取り込まれました**。次の正式版からは、本リポジトリを使わずに設定で日本語を選べます。本家の開発版（Nightly、2026-12-11 以降）にはすでに日本語が入っています。正式版（v0.43.0）で使う場合は、本リポジトリでビルドしてください。

## 解説記事
- https://exbridge.jp/vibeblog/2026-09-04-docspell-japanese-guide.html

## ライセンス
翻訳・スクリプトは Docspell 本体と同じ AGPL-3.0 で提供します。
