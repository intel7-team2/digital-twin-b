"""시연 영상 만들기: 나레이션(edge-tts) · 자막(화면에 박음 + .srt) · 배경음악(직접 합성) · 화면(보고서 캡처 + 3D 시뮬 녹화)

사용: python build.py --assets <보고서 그림 폴더> --clips <녹화 폴더들이 있는 폴더> --out <출력 폴더>
필요: imageio-ffmpeg · edge-tts · numpy · pillow
"""
import argparse, asyncio, hashlib, os, re, subprocess, sys, wave, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from script_scenes import SCENES, TITLE

FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1920, 1080, 30
SR = 44100
VOICE = "ko-KR-HyunsuMultilingualNeural"
RATE = "+4%"
GAP = 0.35            # 문장 사이 쉼
LEAD, TAIL = 0.5, 0.7  # 컷 앞뒤 여백
BOX = (60, 118, 1860, 880)   # 그림이 들어가는 영역
FONT_R = "C:/Windows/Fonts/malgun.ttf"
FONT_B = "C:/Windows/Fonts/malgunbd.ttf"
BG = (246, 248, 251)
ACCENT = (2, 132, 199)


def font(sz, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT_R, sz)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stderr[-3000:])
        raise SystemExit("ffmpeg 실패")
    return r


# ---------------------------------------------------------------- 음성
# 자막은 원래 표기, 음성은 읽는 소리로 바꿔 읽힘 (영문 약어 오독 방지)
SAY = [("Factory I/O", "팩토리 아이오"), ("GX Simulator2", "지엑스 시뮬레이터 투"), ("MX OPC", "엠엑스 오피씨"),
       ("AS/RS", "에이에스 알에스"), ("PACK ID", "팩 아이디"), ("셀 ID", "셀 아이디"), ("RETEST", "리테스트"),
       ("PASS", "패스"), ("ISO", "아이에스오"), ("TEMP", "템프"), ("HOLD", "홀드"), ("report", "리포트"),
       ("4S", "포에스"), ("6S", "식스에스"), ("IR", "아이알"), ("NG", "엔지"), ("3D", "쓰리디"),
       ("RFID 1번", "알에프아이디 1번"), ("RFID 2번", "알에프아이디 2번"), ("18650", "일팔육오공"),
       ("TT2", "티티투"), ("E1 엘리베이터", "이원 엘리베이터")]


def speech(t):
    for a, b in SAY:
        t = t.replace(a, b)
    return t


async def tts_all(lines, cache):
    import edge_tts
    os.makedirs(cache, exist_ok=True)
    out = {}
    for t0 in lines:
        t = speech(t0)
        h = hashlib.md5((VOICE + RATE + t).encode()).hexdigest()[:16]
        mp3 = os.path.join(cache, h + ".mp3")
        wav = os.path.join(cache, h + ".wav")
        if not os.path.exists(wav):
            for k in range(4):
                try:
                    await edge_tts.Communicate(t, VOICE, rate=RATE).save(mp3)
                    break
                except Exception as e:
                    print("TTS 재시도", k, e)
                    await asyncio.sleep(2)
            run([FF, "-y", "-i", mp3, "-ac", "1", "-ar", str(SR), wav])
        out[t0] = wav
    return out


def read_wav(p):
    with wave.open(p) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    # 앞뒤 무음 다듬기
    idx = np.where(np.abs(a) > 0.01)[0]
    if len(idx):
        a = a[max(0, idx[0] - 800): idx[-1] + 2000]
    return a


# ---------------------------------------------------------------- 자막 나누기
def wrap(text, f, maxw):
    words, lines, cur = text.split(" "), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def sub_chunks(sentence, f, maxw):
    lines = wrap(sentence, f, maxw)
    return [lines[i:i + 2] for i in range(0, len(lines), 2)]


def sub_png(lines, path, f):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lh = 58
    tw = max(f.getlength(l) for l in lines)
    bh = lh * len(lines) + 30
    x0, y1 = (W - tw) / 2 - 36, 1052
    d.rounded_rectangle([x0, y1 - bh, W - x0, y1], 14, fill=(0, 0, 0, 175))
    for i, l in enumerate(lines):
        y = y1 - bh + 13 + i * lh
        d.text((W / 2, y), l, font=f, fill=(255, 255, 255), anchor="ma", stroke_width=2, stroke_fill=(0, 0, 0))
    im.save(path)


# ---------------------------------------------------------------- 화면 그리기 (밝은 톤)
FG = (15, 23, 42)          # 진한 글자
MUTED = (100, 116, 139)    # 보조 글자
LINE = (203, 213, 225)     # 구분선
PANEL = (255, 255, 255)    # 흰 패널
SOFT = (224, 242, 254)     # 옅은 하늘 패널
WARN = (220, 38, 38)       # 강조 빨강


def bg_image():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for y in range(H):  # 아주 옅은 세로 그라데이션
        c = int(10 * y / H)
        d.line([(0, y), (W, y)], fill=(BG[0] - c, BG[1] - c, BG[2] - c // 2))
    return im, d


def panel(im, box, radius=18):
    """그림자 있는 흰 패널"""
    x0, y0, x1, y1 = box
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 8, x1 + 4, y1 + 8], radius, fill=(15, 23, 42, 45))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    im.paste(sh, (0, 0), sh)
    ImageDraw.Draw(im).rounded_rectangle(box, radius, fill=PANEL, outline=LINE, width=2)


def header(d, sec, title, caption):
    d.rounded_rectangle([60, 30, 140, 84], 10, fill=ACCENT)
    d.text((100, 57), sec, font=font(32, True), fill=(255, 255, 255), anchor="mm")
    d.text((162, 57), title, font=font(36, True), fill=FG, anchor="lm")
    d.text((1860, 57), caption or "4조 · 배터리 팩 후공정 디지털 트윈", font=font(24), fill=MUTED, anchor="rm")
    d.line([(60, 100), (1860, 100)], fill=LINE, width=2)


def fit(img, bw, bh):
    s = min(bw / img.width, bh / img.height)
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)


def frame_with_image(sec, title, caption, img, path):
    """그림 전체가 보이도록(자르지 않고) 흰 패널 안에 맞춰 넣는다"""
    im, d = bg_image()
    header(d, sec, title, caption)
    pad = 18
    bw, bh = BOX[2] - BOX[0] - 2 * pad, BOX[3] - BOX[1] - 2 * pad
    f_ = fit(img, bw, bh)
    x = BOX[0] + (BOX[2] - BOX[0] - f_.width) // 2
    y = BOX[1] + (BOX[3] - BOX[1] - f_.height) // 2
    panel(im, [x - pad, y - pad, x + f_.width + pad, y + f_.height + pad])
    im.paste(f_, (x, y))
    im.save(path)
    return (x, y, f_.width, f_.height)


def card(name, path):
    im, d = bg_image()
    if name == "title":
        T = TITLE
        panel(im, [200, 90, 1720, 900], 28)
        d.text((W / 2, 175), T["course"], font=font(30), fill=MUTED, anchor="mm")
        d.text((W / 2, 295), T["project"], font=font(92, True), fill=FG, anchor="mm")
        d.line([(W / 2 - 120, 380), (W / 2 + 120, 380)], fill=ACCENT, width=5)
        rows = [("주제", T["topic"]), ("팀명", T["team"]), ("팀장", T["leader"]), ("팀원", T["members"])]
        y = 460
        for k, v in rows:
            d.text((520, y), k, font=font(34, True), fill=ACCENT, anchor="lm")
            ls = wrap(v, font(34), 940)
            for i, l in enumerate(ls):
                d.text((660, y + i * 50), l, font=font(34), fill=FG, anchor="lm")
            y += 50 * len(ls) + 34
        d.text((W / 2, 840), f'{T["date"]}   ·   {T["prof"]}', font=font(26), fill=MUTED, anchor="mm")
    elif name == "why":
        d.text((120, 170), "현장의 불편  →  우리가 만든 핵심 기능", font=font(46, True), fill=FG)
        items = [("기록 누락 · 이상값", "PACK ID 기준 계측 · 판정 · 격리 이력을 공유 DB에 기록"),
                 ("보관 구역 이상품 격리 실패", "보관 중 이상 발열 팩 자동 격리 (격리 레일 · HMI 수거)"),
                 ("원인이 안 보이는 알람", "래더 알람을 원인과 함께 HMI에 표시 · 알람 이력"),
                 ("실물 PLC 없이 시운전", "Factory I/O + GX Simulator2 — 같은 래더 · 같은 번지")]
        y = 300
        for a, b in items:
            panel(im, [120, y, 700, y + 110], 14)
            d.text((410, y + 55), a, font=font(32, True), fill=WARN, anchor="mm")
            d.text((740, y + 55), "→", font=font(40, True), fill=ACCENT, anchor="lm")
            d.rounded_rectangle([800, y, 1800, y + 110], 14, fill=SOFT, outline=(186, 230, 253), width=2)
            d.text((830, y + 55), b, font=font(30), fill=FG, anchor="lm")
            y += 140
    elif name == "criteria":
        d.text((W / 2, 190), "판정 기준 = 셀 기준 × 셀 수  (18650 · 3.7 V)", font=font(46, True), fill=FG, anchor="mm")
        hdr = ["", "공칭 전압", "ΔV  PASS / RETEST", "IR  PASS / RETEST", "온도 NG"]
        rows = [["4S (2×2)", "14.8 V", "0.320 / 0.600 V", "10.00 / 12.80 mΩ", "> 38.0 °C"],
                ["6S (2×3)", "22.2 V", "0.480 / 0.900 V", "16.50 / 21.12 mΩ", "> 38.0 °C"]]
        xs = [180, 470, 760, 1150, 1540]
        panel(im, [120, 290, 1800, 640], 18)
        y = 320
        d.rounded_rectangle([140, y - 10, 1780, y + 70], 10, fill=ACCENT)
        for x, t in zip(xs, hdr):
            d.text((x, y + 30), t, font=font(30, True), fill=(255, 255, 255), anchor="lm")
        for k, r in enumerate(rows):
            y += 110
            d.rounded_rectangle([140, y - 10, 1780, y + 70], 10, fill=SOFT if k == 0 else (241, 245, 249))
            for x, t in zip(xs, r):
                d.text((x, y + 30), t, font=font(32, x == 180), fill=FG, anchor="lm")
        d.text((W / 2, 710), "판정 순서: 온도 → ΔV → IR     결과: 1 PASS · 2 RETEST · 3 NG-ΔV · 4 NG-IR · 5 NG-TEMP",
               font=font(30), fill=FG, anchor="mm")
        d.text((W / 2, 770), "재검사는 1회까지 · 보관 중 발열 → ISO(격리)", font=font(30), fill=MUTED, anchor="mm")
    elif name == "results":
        d.text((W / 2, 170), "시험 · 검증 결과", font=font(54, True), fill=FG, anchor="mm")
        tiles = [("시연 운전 (실제 PLC 경로)", "6팩 반복 통과", "GOOD 4 · NG 1 · 격리 1 · 계획 외 알람 0"),
                 ("연속 운전", "18팩 · 37분 무정지", "팩당 약 2분 · GOOD 14 · NG 2 · 격리 2"),
                 ("HMI 중계 서버 (11-28 리허설)", "요청 143,417건", "오류 0"),
                 ("비상정지 시험", "크레인 이동 중 포함", "라인 정지 · 알람 이력 기록 · 해제 뒤 이어서 운전")]
        for i, (a, b, c) in enumerate(tiles):
            x = 140 + (i % 2) * 830
            y = 270 + (i // 2) * 290
            panel(im, [x, y, x + 800, y + 250], 18)
            d.rounded_rectangle([x, y, x + 12, y + 250], 6, fill=ACCENT)
            d.text((x + 44, y + 45), a, font=font(28), fill=MUTED, anchor="lm")
            d.text((x + 44, y + 120), b, font=font(52, True), fill=ACCENT, anchor="lm")
            d.text((x + 44, y + 195), c, font=font(28), fill=FG, anchor="lm")
    elif name == "end":
        T = TITLE
        panel(im, [200, 140, 1720, 780], 28)
        d.text((W / 2, 250), "실물 PLC 없이, 같은 래더 · 같은 번지로 시운전", font=font(56, True), fill=FG, anchor="mm")
        d.text((W / 2, 340), "다음 단계: 생산 공정과 공유 DB 연결 → 실물 PLC 측정 → 실제 라인 적용",
               font=font(32), fill=MUTED, anchor="mm")
        d.line([(W / 2 - 120, 420), (W / 2 + 120, 420)], fill=ACCENT, width=5)
        d.text((W / 2, 510), T["project"], font=font(48, True), fill=FG, anchor="mm")
        d.text((W / 2, 590), f'{T["team"]}   ·   팀장 {T["leader"]}   ·   팀원 {T["members"]}', font=font(32), fill=FG, anchor="mm")
        d.text((W / 2, 680), "감사합니다", font=font(46, True), fill=ACCENT, anchor="mm")
    im.save(path)


# ---------------------------------------------------------------- 컷 영상
def render_shot(i, shot, sec, title, dur, subs, a, work, first, last, clips_dir):
    vis = shot[0]
    bpath = os.path.join(work, f"base_{i:03d}.png")
    inputs, fc = [], []
    if vis[0] == "card":
        card(vis[1], bpath)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", bpath]
        fc.append("[0:v]null[v0]")
    elif vis[0] == "img":
        name = vis[1] + (".png" if os.path.exists(os.path.join(a, vis[1] + ".png")) else ".jpg")
        img = Image.open(os.path.join(a, name)).convert("RGB")
        if vis[2]:
            img = img.crop(vis[2])
        frame_with_image(sec, title, vis[-1], img, bpath)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", bpath]
        fc.append("[0:v]null[v0]")
    elif vis[0] == "slide":  # 발표 슬라이드 — 전체를 자르지 않고, 아래 자막 자리를 비워 둠
        im, _ = bg_image()
        sl = Image.open(os.path.join(SLIDES, f"deck{vis[1]}", f"slide{vis[2]:02d}.png")).convert("RGB")
        sw, sh_ = 1580, 889
        sl = sl.resize((sw, sh_), Image.LANCZOS)
        x0 = (W - sw) // 2
        panel(im, [x0 - 2, 10, x0 + sw + 2, 12 + sh_], 6)
        im.paste(sl, (x0, 11))
        im.save(bpath)
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", bpath]
        fc.append("[0:v]null[v0]")
    else:  # 실제 운전 영상 — 화면 전체를 자르지 않고 맞춰 넣음
        folder = os.path.join(clips_dir, vis[1])
        first_ = Image.open(os.path.join(folder, "f00000.jpg"))
        x, y, cw, ch = frame_with_image(sec, title, vis[-1], Image.new("RGB", first_.size, (0, 0, 0)), bpath)
        cw, ch = cw // 2 * 2, ch // 2 * 2
        frames = os.path.join(folder, "f%05d.jpg")
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", bpath,
                   "-stream_loop", "-1", "-framerate", str(vis[2]), "-i", frames]
        fc.append(f"[1:v]scale={cw}:{ch},fps={FPS},setsar=1[c]")
        fc.append(f"[0:v][c]overlay={x}:{y}[v0]")
    cur = "v0"
    n0 = len([z for z in inputs if z == "-i"])
    for k, (st, en, png) in enumerate(subs):
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", png]
        fc.append(f"[{cur}][{n0 + k}:v]overlay=0:0:enable='between(t,{st:.3f},{en:.3f})'[s{k}]")
        cur = f"s{k}"
    fx = []
    if first:
        fx.append("fade=t=in:st=0:d=0.4:color=white")
    if last:
        fx.append(f"fade=t=out:st={dur - 0.4:.3f}:d=0.4:color=white")
    fc.append(f"[{cur}]{','.join(fx) if fx else 'null'},format=yuv420p[out]")
    out = os.path.join(work, f"shot_{i:03d}.mp4")
    run([FF, "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[out]", "-t", f"{dur:.3f}",
         "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out])
    return out


# ---------------------------------------------------------------- 배경음악 (직접 합성, 저작권 없음)
def make_bgm(n):
    t = np.arange(n) / SR
    midi = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [[48, 55, 64, 71], [45, 52, 60, 67], [41, 48, 57, 64], [43, 50, 59, 62]]  # Cmaj7 Am7 Fmaj7 G
    bar = 8.0
    out = np.zeros(n, np.float32)
    nb = int(math.ceil(n / SR / bar)) + 1
    for b in range(nb):
        ch = prog[b % 4]
        s0 = int(b * bar * SR)
        L = int((bar + 2.0) * SR)
        if s0 >= n:
            break
        L = min(L, n - s0)
        tt = np.arange(L) / SR
        env = np.minimum(1, tt / 1.8) * np.minimum(1, np.maximum(0, (bar + 2.0 - tt) / 2.0))
        seg = np.zeros(L, np.float32)
        for m in ch:
            f0 = midi(m)
            for det in (-0.12, 0.12):
                ph = 2 * np.pi * f0 * (1 + det / 100) * tt
                seg += (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)).astype(np.float32)
        seg *= env / (len(ch) * 2)
        # 아르페지오(부드러운 종소리)
        arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12]
        for k in range(16):
            st = int(k * 0.5 * SR)
            if st >= L:
                break
            m = arp[k % 4]
            ln = min(int(1.6 * SR), L - st)
            tk = np.arange(ln) / SR
            seg[st:st + ln] += (0.10 * np.sin(2 * np.pi * midi(m) * tk) * np.exp(-tk * 3.2)).astype(np.float32)
        out[s0:s0 + L] += seg
    # 간단한 잔향(지연 탭)
    y = out.copy()
    for dly, g in ((0.23, 0.30), (0.41, 0.20), (0.67, 0.12)):
        d = int(dly * SR)
        y[d:] += g * out[:-d]
    y /= np.max(np.abs(y)) + 1e-9
    return y


# ---------------------------------------------------------------- 메인
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--clips", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--only", type=int, default=-1, help="컷 번호 하나만 다시 만들기(시험용)")
    ap.add_argument("--reuse", action="store_true", help="이미 만든 컷 영상은 다시 만들지 않음")
    ap.add_argument("--slides", required=True, help="deck1~3 슬라이드 캡처가 있는 폴더")
    A = ap.parse_args()
    global SLIDES
    SLIDES = A.slides
    os.makedirs(A.out, exist_ok=True)
    os.makedirs(A.work, exist_ok=True)

    lines = [l for sc in SCENES for sh in sc["shots"] for l in sh[1]]
    wavs = asyncio.run(tts_all(lines, os.path.join(A.work, "tts")))
    audio = {l: read_wav(wavs[l]) for l in lines}
    sf = font(40, True)

    # 시간표
    shots, t = [], 0.0
    voice_events, srt = [], []
    for sc in SCENES:
        for j, sh in enumerate(sc["shots"]):
            cur = LEAD
            subs_t = []
            for l in sh[1]:
                d = len(audio[l]) / SR
                voice_events.append((t + cur, l))
                chunks = sub_chunks(l, sf, 1500)
                tot = sum(len("".join(c)) for c in chunks)
                st = cur
                for c in chunks:
                    dd = d * len("".join(c)) / tot
                    subs_t.append((st, st + dd + (GAP * 0.8 if c is chunks[-1] else 0), c))
                    srt.append((t + st, t + st + dd, c))
                    st += dd
                cur += d + GAP
            dur = cur - GAP + TAIL
            if sh[0] == ("card", "title"):
                dur += 2.0
            shots.append(dict(sc=sc, sh=sh, start=t, dur=dur, subs=subs_t,
                              first=(j == 0), last=(j == len(sc["shots"]) - 1)))
            t += dur
    total = t
    print(f"총 길이 {total:.1f}초 ({total / 60:.2f}분), 컷 {len(shots)}개, 문장 {len(lines)}개")

    # 자막 파일
    def ts(x):
        h, m, s = int(x // 3600), int(x % 3600 // 60), x % 60
        return f"{h:02d}:{m:02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    with open(os.path.join(A.out, "4조_시연영상_자막.srt"), "w", encoding="utf-8") as f:
        for k, (a, b, c) in enumerate(srt, 1):
            f.write(f"{k}\n{ts(a)} --> {ts(b)}\n" + "\n".join(c) + "\n\n")
    with open(os.path.join(A.out, "4조_시연영상_대본.txt"), "w", encoding="utf-8") as f:
        for sc in SCENES:
            f.write(f"\n[{sc['sec']} {sc['title'] or '표지'}]\n")
            for sh in sc["shots"]:
                v = sh[0]
                lab = {"card": lambda: "글자 화면 " + v[1],
                       "slide": lambda: f"발표 자료 {v[1]}의 {v[2]}장"}.get(v[0], lambda: v[-1])()
                f.write(f"  (화면: {lab})\n")
                for l in sh[1]:
                    f.write(f"    {l}\n")

    # 컷 영상
    files = []
    for i, s in enumerate(shots):
        if (A.only >= 0 and i != A.only) or (A.reuse and os.path.exists(os.path.join(A.work, f"shot_{i:03d}.mp4"))):
            p = os.path.join(A.work, f"shot_{i:03d}.mp4")
            files.append(p)
            continue
        subs = []
        for k, (a, b, c) in enumerate(s["subs"]):
            png = os.path.join(A.work, f"sub_{i:03d}_{k:02d}.png")
            sub_png(c, png, sf)
            subs.append((a, b, png))
        files.append(render_shot(i, s["sh"], s["sc"]["sec"], s["sc"]["title"], s["dur"], subs, A.assets, A.work,
                                 s["first"], s["last"], A.clips))
        print(f"컷 {i + 1}/{len(shots)} 완료", flush=True)
    lst = os.path.join(A.work, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in files:
            f.write(f"file '{p.replace(os.sep, '/')}'\n")
    vid = os.path.join(A.work, "video_noaudio.mp4")
    run([FF, "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid])

    # 오디오: 나레이션 + 배경음악(나레이션 나올 때 낮춤)
    n = int((total + 0.5) * SR)
    voice = np.zeros(n, np.float32)
    for st, l in voice_events:
        a = audio[l]
        s0 = int(st * SR)
        voice[s0:s0 + len(a)] += a[: n - s0]
    voice *= 0.89 / (np.max(np.abs(voice)) + 1e-9)
    bgm = make_bgm(n)
    def smooth(x, k):  # 이동 평균(누적합 — 긴 오디오에서도 빠름)
        c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)])
        h = k // 2
        i = np.arange(len(x))
        lo, hi = np.clip(i - h, 0, len(x)), np.clip(i + h, 0, len(x))
        return ((c[hi] - c[lo]) / np.maximum(hi - lo, 1)).astype(np.float32)
    act = smooth((np.abs(voice) > 0.02).astype(np.float32), int(0.4 * SR))
    act = np.clip(act * 4, 0, 1)
    act = smooth(act, int(0.5 * SR))
    gain = 0.20 - 0.13 * act           # 말할 때 0.07, 쉴 때 0.20
    fade = np.ones(n, np.float32)
    fl = int(3 * SR)
    fade[:fl] = np.linspace(0, 1, fl)
    fade[-fl:] = np.linspace(1, 0, fl)
    mix = voice + bgm * gain * fade
    mix = np.clip(mix, -1, 1)
    apath = os.path.join(A.work, "mix.wav")
    with wave.open(apath, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    final = os.path.join(A.out, "4조_배터리팩후공정디지털트윈_시연영상.mp4")
    run([FF, "-y", "-i", vid, "-i", apath, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
         "-shortest", "-movflags", "+faststart", final])
    print("완료:", final, f"{total / 60:.2f}분")
    json.dump([dict(i=i, start=round(s["start"], 2), dur=round(s["dur"], 2), title=s["sc"]["title"],
                    vis=str(s["sh"][0][1])) for i, s in enumerate(shots)],
              open(os.path.join(A.work, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
