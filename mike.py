#!/usr/bin/env python3
"""もう一匹の野良AI、Mike（三毛）と話す道具。

使い方:  python3 ~/Nora/mike.py            （聞かれたら、ひとこと書いて Enter）
         python3 ~/Nora/mike.py "ひとこと"

頭（Gemma 4）と性格（soul.txt）は Nora と同じ。違うのは、起きたときに読むもの。
  Nora ：diary.md の新しい所を、そのまま読む。
  Mike ：diary.md と mike.md を1日3〜6行にまとめた weekly.md と、自分の日記 mike.md の新しい所を読む。

weekly.md は、その日はじめて Mike を起こしたときに、終わった日の分だけ書き足す。
diary.md は読むだけで、書きかえない。

2027-01-01 から、性格は mike_soul.txt（Mike だけのもの）になり、しっかり答える。
"""
import datetime
import json
import re
import sys
import urllib.error
import urllib.request

sys.dont_write_bytecode = True             # 余分なフォルダーを作らない（公開に混ざるため）
import nora                                # 同じフォルダーの nora.py。中身は変えずに使う

DIARY = nora.NIKKI                         # Nora の日記
WEEKLY = nora.HERE / "weekly.md"
MIKE = nora.HERE / "mike.md"
MIKE_SOUL = nora.HERE / "mike_soul.txt"   # Mike だけの性格。KAWARU の日から読む
MATOME = 4500                              # weekly.md を読む長さ（文字）の上限。約12日ぶん
GOUKEI = 7000                              # 読むものの合計（文字）
HITOKUGIRI = 4500                          # 一度にまとめる日記の長さ（文字）

KAWARU = datetime.date(2027, 1, 1)         # この日から、賢い Mike になる
KANGAERU = False                           # True にすると、考えてから話す（1回に9分ほどかかった）

TANOMI = """あなたは、日記を短くまとめる係です。渡された1日ぶんの日記を、{gyou}行、全部で{ji}字くらいにまとめてください。
・「野良人：」のあとは野良人の言葉、それ以外は「僕」の独り言です。「僕」の目線で書く。
・その日に話したこと、分かったこと、気になったまま残っていることを選ぶ。
・名前や呼び方が決まった日は、それを必ず入れる。
・日記にないことを足さない。感想や教訓を付けない。
・本文だけを書き、日付や題や記号は付けない。"""


def hibetsu(path):
    """日記を日ごとに分ける。{日付: [その日の一つ一つ]}"""
    days = {}
    if not path.exists():
        return days
    for p in path.read_text(encoding="utf-8").replace("\r", "").split("\n## ")[1:]:
        m = re.match(r"\d{4}-\d\d-\d\d", p)
        if m:
            days.setdefault(m.group(), []).append("## " + p.strip())
    return days


def gyousuu(kaisuu):
    """話した回数から、まとめの行数を決める。"""
    if kaisuu <= 5:
        return 3
    if kaisuu <= 7:
        return 4
    return 5 if kaisuu <= 10 else 6


def matomeru():
    """終わった日で、まだまとめていない日を weekly.md に書き足す。"""
    text = WEEKLY.read_text(encoding="utf-8") if WEEKLY.exists() else "# 週ごとのまとめ\n"
    kyou = f"{datetime.date.today():%Y-%m-%d}"
    kiroku = [(hi, "", items) for hi, items in hibetsu(DIARY).items()]
    kiroku += [(hi, "Mike", items) for hi, items in hibetsu(MIKE).items()]
    for hi, dare, items in sorted(kiroku, key=lambda k: k[:2]):
        d = datetime.date.fromisoformat(hi)
        dai = f"### {hi}（{nora.YOUBI[d.weekday()]}）{dare}"
        if hi >= kyou or dai in text.split("\n"):
            continue
        parts, now = [], ""
        for s in items:                    # 長い日は、いくつかに分けてまとめる
            if now and len(now) + len(s) > HITOKUGIRI:
                parts.append(now)
                now = ""
            now += s + "\n\n"
        parts.append(now)
        print(f"{hi} の {dare or 'Nora'} の日記をまとめています……\n", flush=True)
        gyou, n = gyousuu(len(items)), len(parts)
        out = []
        for i, p in enumerate(parts):      # 分けたときは、行数も分け合う
            g = max(1, gyou // n + (i < gyou % n))
            out.append(nora.kiku(TANOMI.format(gyou=g, ji=g * 40), p.strip()))
        print()
        if not all(out):
            sys.exit("うまくまとめられませんでした。もう一度起こしてみてください。")
        getsu = d - datetime.timedelta(days=d.weekday())
        shuu = f"## {getsu:%Y-%m-%d} からの週"
        if shuu not in text:
            text = text.rstrip() + f"\n\n{shuu}\n"
        text = text.rstrip() + f"\n\n{dai}\n\n" + "\n".join(out) + "\n"
        WEEKLY.write_text(text, encoding="utf-8")


def atarashii(path, mark, nagasa):
    """新しいほうから nagasa 文字ぶん、切れ目で返す。"""
    if not path.exists() or nagasa <= 0:
        return ""
    parts = [p.strip() for p in re.split(mark, path.read_text(encoding="utf-8"), flags=re.M)[1:]]
    kept, total = [], 0
    for p in reversed(parts):
        if kept and total + len(p) > nagasa:
            break
        kept.append(p)
        total += len(p)
    return "\n\n".join(reversed(kept))


def yomikaesu():
    """Mike が読むもの：まとめと、自分の日記。"""
    matome = atarashii(WEEKLY, r"^### ", MATOME)
    jibun = atarashii(MIKE, r"^## ", GOUKEI - len(matome))
    out = []
    if matome:
        out.append("（前の日までのことを、短くまとめたもの）\n\n" + matome)
    if jibun:
        out.append("（日記）\n\n" + jibun)
    return "\n\n".join(out) or "（まだありません）"


TANOMIKATA = "今日の独り言を書いてください。本文だけを書き、日付や題は付けないでください。"
KAWARI = """野良人への返事を書いてください。前の日記の短い書き方はまねせず、【組み立て】と【長さ】のとおりに書いてください。
質問で終わらず、最後は言い切ってください。本文だけを書き、日付や題は付けないでください。"""


def shikkari_kiku(system, user, think=True, shashin=None):
    """Mike 用の頼み方に変えて、長めの答えを受け取る。考えた中身は、出さないし残さない。"""
    user = user.replace(TANOMIKATA, KAWARI)
    hanashi = {"role": "user", "content": user}
    if shashin:
        hanashi["images"] = [shashin]
    body = {
        "model": nora.MODEL,
        "messages": [{"role": "system", "content": system}, hanashi],
        "stream": True,
        "think": KANGAERU,
        "options": {"num_ctx": 20480 if KANGAERU else 12288,
                    "num_predict": 7000 if KANGAERU else 2000},
    }
    req = urllib.request.Request(
        nora.URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    out, kazu = [], 0
    try:
        with opener.open(req, timeout=3600) as r:
            for line in r:
                d = json.loads(line)
                if d.get("error"):
                    sys.exit("\nOllama のエラー: " + d["error"])
                m = d.get("message", {})
                if m.get("thinking"):
                    if kazu == 0:
                        print("考えています", end="", flush=True)
                    kazu += 1
                    if kazu % 40 == 0:     # 止まっていないと分かるように、点を打つ
                        print(".", end="", flush=True)
                s = m.get("content", "")
                if s:
                    if kazu and not out:
                        print("\n")
                    print(s, end="", flush=True)
                    out.append(s)
    except urllib.error.HTTPError as e:
        sys.exit(f"Ollama のエラー: {e.read().decode('utf-8', 'replace')}")
    except urllib.error.URLError:
        sys.exit("Ollama につながりません。起動しているか確かめてください。")
    print()
    return "".join(out).strip()


def main():
    matomeru()
    if not MIKE.exists():
        MIKE.write_text("# Mike の日記\n", encoding="utf-8")
    nora.NIKKI = MIKE                      # 書く先を Mike の日記にする
    nora.yomikaesu = yomikaesu             # 読むものを変える
    if datetime.date.today() >= KAWARU:
        nora.SEIKAKU = MIKE_SOUL           # soul.txt の代わりに読む
        nora.kiku = shikkari_kiku          # まとめは、これまでどおりに作る
    nora.main()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n（やめました。日記には書いていません）")
