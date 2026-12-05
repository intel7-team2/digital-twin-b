"""발표 HTML(슬라이드 덱)을 한 장씩 1920×1080 PNG로 캡처한다.

사용: python cdp_slides.py <덱 html> <출력 폴더> <장 수>
?still 모드(애니메이션 없이 마지막 단계까지 펼친 상태)로 열고 #번호로 장을 바꾼다.
"""
import asyncio, base64, json, os, subprocess, sys, time, urllib.request, pathlib

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9334


async def main(html, out, n):
    import aiohttp
    os.makedirs(out, exist_ok=True)
    prof = os.path.join(os.path.dirname(os.path.abspath(out)), "_edge_profile_slides")
    p = subprocess.Popen([EDGE, "--headless=new", f"--remote-debugging-port={PORT}", "--window-size=1920,1080",
                          "--force-device-scale-factor=1", "--hide-scrollbars", f"--user-data-dir={prof}", "about:blank"])
    try:
        for _ in range(50):
            try:
                pg = [t for t in json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json").read()) if t["type"] == "page"][0]
                break
            except Exception:
                time.sleep(0.3)
        async with aiohttp.ClientSession() as s:
            async with s.ws_connect(pg["webSocketDebuggerUrl"], max_msg_size=0) as ws:
                mid = 0

                async def cmd(method, **params):
                    nonlocal mid
                    mid += 1
                    my = mid
                    await ws.send_json({"id": my, "method": method, "params": params})
                    while True:
                        m = await ws.receive_json()
                        if m.get("id") == my:
                            return m.get("result", {})

                async def ev(js):
                    r = await cmd("Runtime.evaluate", expression=js, returnByValue=True)
                    return r.get("result", {}).get("value")

                await cmd("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
                await cmd("Page.navigate", url=pathlib.Path(html).resolve().as_uri() + "?still#1")
                for _ in range(240):
                    await asyncio.sleep(0.5)
                    if await ev("document.readyState") == "complete":
                        break
                await asyncio.sleep(3)
                for k in range(1, n + 1):
                    for _ in range(8):
                        cur = await ev("(document.querySelector('section.on')||{}).dataset?.no")
                        if cur == str(k):
                            break
                        for typ in ("keyDown", "keyUp"):
                            await cmd("Input.dispatchKeyEvent", type=typ, key="ArrowRight", code="ArrowRight",
                                      windowsVirtualKeyCode=39, nativeVirtualKeyCode=39)
                        await asyncio.sleep(0.4)
                    await ev("document.querySelectorAll('#notes').forEach(e=>e.style.display='none');1")
                    await asyncio.sleep(1.5)
                    r = await cmd("Page.captureScreenshot", format="png")
                    open(os.path.join(out, f"slide{k:02d}.png"), "wb").write(base64.b64decode(r["data"]))
                    print(k, "on=", cur, flush=True)
    finally:
        p.terminate()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2], int(sys.argv[3])))
