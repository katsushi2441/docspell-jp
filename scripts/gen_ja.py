#!/usr/bin/env python3
"""Docspell webapp(Elm) に日本語 UI 言語 `ja` を追加するコード生成。

方針(型を壊さない):
- 各 Messages モジュールの `gb` 定義をそのまま複製して `ja` を作る。
  文字列リテラルだけ訳し、関数・数値・他モジュール参照は逐語コピー。
  参照 `Messages.X.gb` は `Messages.X.ja` に書き換える(木全体を日本語化)。
- 言語登録: Messages/UiLanguage.elm(型・all)、Messages.elm(ja レコードと case)、
  Messages/DateFormat.elm(日付書式 ja と case)。
- 各モジュールの `module ... exposing (...)` に `ja` を追加。
入力: i18n/ja-records/<module>.json(レコード型: field→訳), i18n/ja-function-literals.json(原文→訳)
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # このリポジトリ
E = os.environ.get('DOCSPELL_ELM_ROOT', f'{ROOT}/upstream/modules/webapp/src/main/elm')
M = f'{E}/Messages'
# 訳は公開している i18n/ を読む(outputs/ は作業用で git に入っていない)。
REC_DIR = f'{ROOT}/i18n/ja-records' if os.path.isdir(f'{ROOT}/i18n/ja-records') else f'{ROOT}/outputs/ja'
LIT_FILE = f'{ROOT}/i18n/ja-function-literals.json' if os.path.exists(f'{ROOT}/i18n/ja-function-literals.json') else f'{ROOT}/outputs/ja_function_literals.json'
rec = {}
for f in glob.glob(f'{REC_DIR}/*.json'):
    rec[os.path.basename(f)[:-5]] = json.load(open(f, encoding='utf-8'))
lit = json.load(open(LIT_FILE, encoding='utf-8')) if os.path.exists(LIT_FILE) else {}
if not rec or not lit:
    sys.exit(f'訳が読めません: {REC_DIR} / {LIT_FILE}')
if not os.path.isdir(M):
    sys.exit(f'Elm のソースがありません: {M}(DOCSPELL_ELM_ROOT に modules/webapp/src/main/elm を指定)')

STR = re.compile(r'"((?:[^"\\]|\\.)*)"')
REF = re.compile(r'\b(Messages(?:\.[A-Z][A-Za-z0-9]*)+)\.gb\b')


def elm_str(s: str) -> str:
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def translate_block(body: str, fieldmap: dict, litmap: dict) -> tuple[str, int, int]:
    """レコード/関数本体の文字列を訳す。fieldmap は `key = "..."` 形式、litmap は原文一致。"""
    n_ok = n_miss = 0

    def repl_field(m):
        nonlocal n_ok, n_miss
        key, val = m.group(1), m.group(2)
        if key in fieldmap and fieldmap[key].strip():
            n_ok += 1
            return f'{m.group(0)[:m.start(2)-m.start(0)-1]}{elm_str(fieldmap[key])}'
        return m.group(0)

    if fieldmap:
        body = re.sub(r'([A-Za-z0-9_]+)\s*=\s*"((?:[^"\\]|\\.)*)"', lambda m: (
            (m.group(1) + ' = ' + elm_str(fieldmap[m.group(1)])) if (m.group(1) in fieldmap and fieldmap[m.group(1)].strip()) else m.group(0)), body)

    def repl_lit(m):
        nonlocal n_ok, n_miss
        raw = m.group(1)
        src = bytes(raw, 'utf-8').decode('unicode_escape') if '\\' in raw else raw
        if src in litmap and litmap[src].strip():
            n_ok += 1
            return elm_str(litmap[src])
        if src.strip() and not re.fullmatch(r'[\W\d_]+', src):
            n_miss += 1
        return m.group(0)

    body = STR.sub(repl_lit, body)
    body = REF.sub(r'\1.ja', body)
    # 関数型gbは日付書式に言語コンストラクタを直書き(例: DF.formatDateLong English tz)。ja では Japanese に。
    body = re.sub(r'\b(format(?:Date(?:Time)?(?:Long|Short))?)\s+English\b', r'\1 Japanese', body)
    body = re.sub(r'\bEnglish\s+tz\b', 'Japanese tz', body)
    return body, n_ok, n_miss


def add_exposing(text: str) -> str:
    m = re.search(r'module\s+[\w.]+\s+exposing\s*\((.*?)\)', text, re.S)
    if not m or re.search(r'\bja\b', m.group(1)):
        return text
    inner = m.group(1)
    if re.search(r'\bfr\b', inner):
        inner2 = re.sub(r'\bfr\b', 'fr\n    , ja', inner, count=1)
    elif re.search(r'\bgb\b', inner):
        inner2 = re.sub(r'\bgb\b', 'gb\n    , ja', inner, count=1)
    else:
        return text
    return text[:m.start(1)] + inner2 + text[m.end(1):]


def gen_module(path: str) -> tuple[str, int, int] | None:
    text = open(path, encoding='utf-8').read()
    if re.search(r'^ja\s*[:=]', text, re.M):
        return None  # 生成済み
    # gb 定義(型注釈つき)の範囲: `gb : ...` から次のトップレベル定義(型注釈 or 代入)の直前まで
    m = re.search(r'^gb : .*?\n(?=^[a-z][A-Za-z0-9_]* : |\Z)', text, re.S | re.M)
    if not m:
        m = re.search(r'^gb\b.*?\n(?=^[a-z][A-Za-z0-9_]* (?::|=|[a-z_]+ =)|\Z)', text, re.S | re.M)
        if not m:
            return None
    block = m.group(0)
    modkey = path.split('Messages/')[1][:-4].replace('/', '__')
    fieldmap = rec.get(modkey, {})
    body, ok, miss = translate_block(block, fieldmap, lit)
    body = re.sub(r'^gb\b', 'ja', body, count=1, flags=re.M)         # 型注釈行
    body = re.sub(r'^gb\b', 'ja', body, count=1, flags=re.M)         # 定義行
    new = text.rstrip('\n') + '\n\n\n' + body.rstrip('\n') + '\n'
    new = add_exposing(new)
    open(path, 'w', encoding='utf-8').write(new)
    return modkey, ok, miss


def patch_ui_language():
    p = f'{M}/UiLanguage.elm'
    t = open(p, encoding='utf-8').read()
    if 'Japanese' in t:
        return
    t = t.replace('    | French\n', '    | French\n    | Japanese\n', 1)
    t = re.sub(r'(all =\n\s*\[ English\n\s*, German\n\s*, French\n)', r'\1    , Japanese\n', t)
    open(p, 'w', encoding='utf-8').write(t)


def patch_date_format():
    p = f'{M}/DateFormat.elm'
    t = open(p, encoding='utf-8').read()
    if 'Japanese ->' in t:
        return
    t = t.replace('        French ->\n            fr\n', '        French ->\n            fr\n\n        Japanese ->\n            ja\n', 1)
    ja = '''

ja : DateTimeMsg
ja =
    { dateLong =
        [ DateFormat.yearNumber
        , DateFormat.text "年"
        , DateFormat.monthNumber
        , DateFormat.text "月"
        , DateFormat.dayOfMonthNumber
        , DateFormat.text "日("
        , DateFormat.dayOfWeekNameAbbreviated
        , DateFormat.text ")"
        ]
    , dateShort =
        [ DateFormat.yearNumber
        , DateFormat.text "/"
        , DateFormat.monthFixed
        , DateFormat.text "/"
        , DateFormat.dayOfMonthFixed
        ]
    , dateTimeLong =
        [ DateFormat.yearNumber
        , DateFormat.text "年"
        , DateFormat.monthNumber
        , DateFormat.text "月"
        , DateFormat.dayOfMonthNumber
        , DateFormat.text "日("
        , DateFormat.dayOfWeekNameAbbreviated
        , DateFormat.text ") "
        , DateFormat.hourMilitaryNumber
        , DateFormat.text ":"
        , DateFormat.minuteFixed
        ]
    , dateTimeShort =
        [ DateFormat.yearNumber
        , DateFormat.text "/"
        , DateFormat.monthFixed
        , DateFormat.text "/"
        , DateFormat.dayOfMonthFixed
        , DateFormat.text " "
        , DateFormat.hourMilitaryNumber
        , DateFormat.text ":"
        , DateFormat.minuteFixed
        ]
    , lang = japanese
    }



-- Japanese


{-| The Japanese language.
-}
japanese : DL.Language
japanese =
    DL.Language
        toJapaneseMonthName
        toJapaneseMonthName
        toJapaneseWeekdayName
        toJapaneseWeekdayName
        toEnglishAmPm
        (\\_ -> "")


toJapaneseMonthName : Month -> String
toJapaneseMonthName month =
    case month of
        Jan ->
            "1月"

        Feb ->
            "2月"

        Mar ->
            "3月"

        Apr ->
            "4月"

        May ->
            "5月"

        Jun ->
            "6月"

        Jul ->
            "7月"

        Aug ->
            "8月"

        Sep ->
            "9月"

        Oct ->
            "10月"

        Nov ->
            "11月"

        Dec ->
            "12月"


toJapaneseWeekdayName : Weekday -> String
toJapaneseWeekdayName weekday =
    case weekday of
        Mon ->
            "月"

        Tue ->
            "火"

        Wed ->
            "水"

        Thu ->
            "木"

        Fri ->
            "金"

        Sat ->
            "土"

        Sun ->
            "日"
'''
    t = t.rstrip('\n') + '\n' + ja
    open(p, 'w', encoding='utf-8').write(t)


def patch_messages_root():
    p = f'{E}/Messages.elm'
    t = open(p, encoding='utf-8').read()
    if re.search(r'^ja : TimeZone', t, re.M):
        return
    t = t.replace('        French ->\n            fr tz\n', '        French ->\n            fr tz\n\n        Japanese ->\n            ja tz\n', 1)
    m = re.search(r'^de : TimeZone -> Messages\n^de tz =\n(.*?)(?=^[a-z][A-Za-z0-9_]* : |\Z)', t, re.S | re.M)
    block = m.group(0)
    block = block.replace('de : TimeZone -> Messages\nde tz =', 'ja : TimeZone -> Messages\nja tz =', 1)
    block = block.replace('lang = German', 'lang = Japanese').replace('iso2 = "de"', 'iso2 = "ja"').replace('label = "Deutsch"', 'label = "日本語"').replace('flagIcon = "fi fi-de"', 'flagIcon = "fi fi-jp"')
    block = re.sub(r'\b(Messages(?:\.[A-Z][A-Za-z0-9]*)+)\.de\b', r'\1.ja', block)
    t = t.rstrip('\n') + '\n\n\n' + block.rstrip('\n') + '\n'
    t = add_exposing(t)
    open(p, 'w', encoding='utf-8').write(t)


def main():
    patch_ui_language()
    patch_date_format()
    patch_messages_root()
    done = []
    for path in sorted(glob.glob(f'{M}/**/*.elm', recursive=True)):
        if path.endswith(('UiLanguage.elm', 'DateFormat.elm')):
            continue
        r = gen_module(path)
        if r:
            done.append(r)
    ok = sum(d[1] for d in done); miss = sum(d[2] for d in done)
    print(f'modules generated: {len(done)} | strings translated: {ok} | untranslated literals left: {miss}')
    worst = sorted(done, key=lambda d: -d[2])[:8]
    print('most untranslated:', [(d[0], d[2]) for d in worst if d[2]])


if __name__ == '__main__':
    main()
