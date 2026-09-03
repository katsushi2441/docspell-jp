#!/usr/bin/env python3
"""outputs/gb/*.json をローカルgemma4(think:false)で日本語化→outputs/ja/*.json。{}や%sは無いが、
Elm側で ++ 連結される断片(末尾スペース・":"等)は保持する。英語のまま残すべき固有名詞は残す。"""
import json,os,glob,re,requests,time
URL=os.environ.get("OLLAMA_URL","http://localhost:11434")+"/api/generate"; MODEL="gemma4:12b-it-qat"
src='/home/kojima/work/docspell-jp/outputs/gb'; dst='/home/kojima/work/docspell-jp/outputs/ja'
files=sorted(glob.glob(src+'/*.json')); done_total=0
for f in files:
    name=os.path.basename(f); o=f'{dst}/{name}'
    if os.path.exists(o): continue
    en=json.load(open(f,encoding='utf-8')); out={}
    keys=list(en)
    for i in range(0,len(keys),16):
        chunk={k:en[k] for k in keys[i:i+16]}
        prompt=("Translate UI strings of a document management app (Docspell: scanned documents, tags, folders, OCR, mail import) from English to concise natural Japanese for office users (です/ます for sentences, nouns for labels). "
                "Preserve leading/trailing spaces and punctuation such as trailing ':' exactly. Keep product/tech names (Docspell, OCR, PDF, SMTP, IMAP, Solr) in English. Output ONLY a JSON object with the same keys.\n\n"+json.dumps(chunk,ensure_ascii=False,indent=1))
        for attempt in range(3):
            try:
                r=requests.post(URL,json={"model":MODEL,"prompt":prompt,"stream":False,"think":False,"format":"json","options":{"temperature":0.2,"num_predict":2200}},timeout=300).json()
                j=json.loads(r.get("response","{}"))
                ok={k:v for k,v in j.items() if k in chunk and isinstance(v,str) and v.strip()}
                # 前後スペース/末尾コロンの保持を機械的に補正
                for k in list(ok):
                    e=chunk[k]; v=ok[k].strip()
                    if e.endswith(':') and not v.endswith((':','：')): v+=':'
                    if e.startswith(' '): v=' '+v
                    if e.endswith(' '): v=v+' '
                    ok[k]=v
                out.update(ok); bad=[k for k in chunk if k not in ok]
                if not bad: break
                chunk={k:chunk[k] for k in bad}
            except Exception as e: print("retry",name,attempt,str(e)[:50],flush=True); time.sleep(3)
    json.dump(out,open(o,'w',encoding='utf-8'),ensure_ascii=False,indent=1); done_total+=len(out)
    print(f"{name}: {len(out)}/{len(en)}",flush=True)
print("FINISHED modules",len(files),"strings",done_total)
