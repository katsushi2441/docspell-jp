#!/usr/bin/env python3
"""関数型 gb(引数あり) 内の文字列リテラル(モジュール横断でユニーク化)をgemma4で翻訳→outputs/ja_function_literals.json (原文→訳)"""
import json,os,re,requests,time
URL=os.environ.get("OLLAMA_URL","http://localhost:11434")+"/api/generate"; MODEL="gemma4:12b-it-qat"
src=json.load(open('/home/kojima/work/docspell-jp/outputs/gb_function_literals.json',encoding='utf-8'))
lits=sorted({s for v in src.values() for s in v if s.strip() and not re.fullmatch(r'[\W\d_]+',s)})
out={}; keys=lits
print("unique literals:",len(lits),flush=True)
for i in range(0,len(keys),14):
    chunk={f"s{n}":keys[n] for n in range(i,min(i+14,len(keys)))}
    prompt=("Translate UI strings of a document management app (Docspell: scanned documents, items, tags, folders, OCR, mail import, shares, notification tasks) from English to concise natural Japanese for office users (です/ます for sentences; nouns for labels). "
            "Preserve leading/trailing spaces, trailing ':' and '…', markdown like *x* or `x`, and newlines exactly. Keep product/tech names (Docspell, OCR, PDF, SMTP, IMAP, Solr, Gotify, Matrix, JSON, SSL/TLS, StartTLS, QR) in English. Language names (German, French, Czech...) → Japanese names. Output ONLY a JSON object with the same keys.\n\n"+json.dumps(chunk,ensure_ascii=False,indent=1))
    for attempt in range(3):
        try:
            r=requests.post(URL,json={"model":MODEL,"prompt":prompt,"stream":False,"think":False,"format":"json","options":{"temperature":0.2,"num_predict":2400}},timeout=300).json()
            j=json.loads(r.get("response","{}")); got=0
            for k,e in chunk.items():
                v=j.get(k)
                if isinstance(v,str) and v.strip():
                    v=v.rstrip('\n') if not e.endswith('\n') else v
                    if e.endswith(':') and not v.endswith((':','：')): v+=':'
                    if e.endswith('…') and not v.endswith('…'): v+='…'
                    if e.startswith(' ') and not v.startswith(' '): v=' '+v
                    if e.endswith(' ') and not v.endswith(' '): v=v+' '
                    out[e]=v; got+=1
            bad={k:e for k,e in chunk.items() if e not in out}
            if not bad: break
            chunk=bad
        except Exception as ex: print("retry",attempt,str(ex)[:50],flush=True); time.sleep(3)
    print(f"{min(i+14,len(keys))}/{len(keys)} done={len(out)}",flush=True)
    json.dump(out,open('/home/kojima/work/docspell-jp/outputs/ja_function_literals.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("FINISHED",len(out),"/",len(lits))
