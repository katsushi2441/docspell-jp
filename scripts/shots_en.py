import asyncio,base64,os,sys,json
os.environ.setdefault("ANONYMIZED_TELEMETRY","false"); os.environ.setdefault("BROWSER_USE_CLOUD_SYNC","false")
sys.path.insert(0,"/home/kojima/work/browser_agent")
from browser_use import BrowserSession, BrowserProfile
B="http://127.0.0.1:18369"; OUT="/home/kojima/work/docspell-jp/outputs"; sess=json.load(open(f"{OUT}/session.json"))
async def js(bs,e):
    s=await bs.get_or_create_cdp_session(); r=await s.cdp_client.send.Runtime.evaluate(params={"expression":e,"returnByValue":True,"awaitPromise":True},session_id=s.session_id); return (r.get("result") or {}).get("value")
async def main():
    bs=BrowserSession(browser_profile=BrowserProfile(headless=True,chromium_sandbox=False,executable_path="/usr/bin/google-chrome",window_size={"width":1600,"height":1000},args=["--window-size=1600,1000"]))
    await bs.start(); await bs.navigate_to(f"{B}/app/login"); await asyncio.sleep(3)
    # docspell は localStorage 'account' に認証JSONを保持
    await js(bs,f"localStorage.setItem('account',{json.dumps(json.dumps(sess))});'ok'")
    async def shot(path,name,wait=6):
        await bs.navigate_to(f"{B}{path}"); await asyncio.sleep(wait)
        png=await bs.take_screenshot(); png=base64.b64decode(png) if isinstance(png,str) else png; open(f"{OUT}/{name}.png","wb").write(png)
        t=await js(bs,"document.body.innerText.slice(0,140).replace(/\\n+/g,' / ')"); print(f"  {name}: {len(png)//1024}KB |",(t or '')[:110])
    await shot("/app/home","01_home_en",7); await shot("/app/upload","02_upload_en"); await shot("/app/usersettings","03_settings_en"); await shot("/app/manageData","04_manage_en")
    await bs.stop()
asyncio.run(main())
