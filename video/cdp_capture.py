"""헤드리스 Edge를 CDP로 몰아 HTML 시뮬레이터를 프레임 단위로 캡처한다.

사용: python cdp_capture.py <html 경로> <출력 폴더> <프레임 수> <setup JS> <프레임마다 JS> [쿼리]
- 시뮬레이터 자체 시간은 프레임마다 JS로 직접 진행(실시간 아님) → 캡처 속도와 무관하게 일정한 영상
"""
import asyncio, base64, json, os, subprocess, sys, time, urllib.request, pathlib

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9333


async def main(html, out, nframes, setup_js, frame_js, query=""):
    import aiohttp
    os.makedirs(out, exist_ok=True)
    prof = os.path.join(os.path.dirname(out), "_edge_profile")
    p = subprocess.Popen([EDGE, "--headless=new", f"--remote-debugging-port={PORT}",
                          "--window-size=1920,1080", "--force-device-scale-factor=1",
                          "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars",
                          f"--user-data-dir={prof}", "about:blank"])
    try:
        for _ in range(50):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json").read())
                pg = [t for t in tabs if t["type"] == "page"][0]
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
                            if "error" in m:
                                raise RuntimeError(m["error"])
                            return m.get("result", {})

                async def ev(js):
                    r = await cmd("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True)
                    if "exceptionDetails" in r:
                        raise RuntimeError(r["exceptionDetails"])
                    return r.get("result", {}).get("value")

                await cmd("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
                url = pathlib.Path(html).resolve().as_uri() + query
                await cmd("Page.navigate", url=url)
                for _ in range(120):
                    await asyncio.sleep(0.5)
                    if await ev("document.readyState") == "complete":
                        break
                await asyncio.sleep(3)
                print("setup:", await ev(setup_js))
                await asyncio.sleep(1.5)
                for i in range(nframes):
                    await ev(frame_js)
                    await asyncio.sleep(0.05)
                    r = await cmd("Page.captureScreenshot", format="jpeg", quality=92)
                    open(os.path.join(out, f"f{i:05d}.jpg"), "wb").write(base64.b64decode(r["data"]))
                    if i % 50 == 0:
                        print("frame", i, flush=True)
                errs = await ev("JSON.stringify(window.__errs||[])")
                print("errors:", errs)
    finally:
        p.terminate()


if __name__ == "__main__":
    a = sys.argv[1:]
    asyncio.run(main(a[0], a[1], int(a[2]), a[3], a[4], a[5] if len(a) > 5 else ""))
