#!/usr/bin/env python3
"""Messages/**/*.elm の gb レコードから文字列フィールド(key→英文)を抽出し outputs/gb/<module>.json に保存。
関数・数値フィールドは翻訳対象外(生成時に gb から逐語コピー)。"""
import re,glob,json,os
root='/home/kojima/work/docspell-jp/upstream/modules/webapp/src/main/elm/Messages'; out='/home/kojima/work/docspell-jp/outputs/gb'
n=0
for f in sorted(glob.glob(root+'/**/*.elm',recursive=True)):
    t=open(f,encoding='utf-8').read()
    m=re.search(r'^gb =\s*(.*?)(?=^\w+ =|\Z)',t,re.S|re.M)
    if not m: continue
    fields=dict(re.findall(r'^\s*[{,]\s*([A-Za-z0-9_]+)\s*=\s*"((?:[^"\\]|\\.)*)"\s*$',m.group(1),re.M))
    if not fields: continue
    mod=f.split('Messages/')[1][:-4].replace('/','__')
    json.dump(fields,open(f'{out}/{mod}.json','w',encoding='utf-8'),ensure_ascii=False,indent=1); n+=len(fields)
print('modules:',len(os.listdir(out)),'strings:',n)
