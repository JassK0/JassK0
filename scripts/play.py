"""One shared hand of blackjack, played by whoever visits the profile.

A visitor presses a key in the README, which opens an issue titled "blackjack: hit" (or stand, or deal).
  python scripts/play.py         play every open move, redraw the table, rewrite the README
  python scripts/play.py reply   answer and close those issues, once the new table has been pushed

Issue titles are only ever compared with the three known moves, never run or printed.
Nothing about the next card is stored: every card is drawn at random when it is needed.
"""
import json
import os
import pathlib
import random
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from readme import ROOT, put

REPO = os.environ.get("GITHUB_REPOSITORY", "JassK0/JassK0")
STATE = ROOT / "data" / "table.json"
ART = ROOT / "assets" / "table"
REPLIES = pathlib.Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "replies.json"
MOVES = {"blackjack: hit": "hit", "blackjack: stand": "stand", "blackjack: deal": "deal"}
RANKS, SUITS, DECKS = "A 2 3 4 5 6 7 8 9 10 J Q K".split(), "SHCD", 6
rng = random.SystemRandom()


def total(hand):
    """Best total, and whether an ace is still counting as 11."""
    n = sum(1 if c[:-1] == "A" else 10 if c[:-1] in "JQK" else int(c[:-1]) for c in hand)
    soft = any(c[:-1] == "A" for c in hand) and n <= 11
    return (n + 10, True) if soft else (n, False)


def draw(t):
    shoe = [r + s for r in RANKS for s in SUITS] * DECKS
    for c in t["you"] + t["dealer"]:
        shoe.remove(c)
    return rng.choice(shoe)


def finish(t):
    you, house = total(t["you"])[0], total(t["dealer"])[0]
    natural = you == 21 and len(t["you"]) == 2
    if you > 21:
        out, line = "lost", f"Bust with {you}. The house wins."
    elif natural and not (house == 21 and len(t["dealer"]) == 2):
        out, line = "won", "Blackjack! Visitors win."
    elif house > 21:
        out, line = "won", f"Dealer busts with {house}. Visitors win."
    elif you != house:
        out, line = ("won", f"{you} beats {house}. Visitors win.") if you > house else ("lost", f"Dealer's {house} beats {you}.")
    else:
        out, line = "pushed", f"Push at {you}."
    t[out] += 1
    t.update(over=True, line=line)


def house_plays(t):
    while total(t["dealer"])[0] < 17:
        t["dealer"].append(draw(t))
    finish(t)


def move(t, what, who):
    """Apply one move. Returns the reply for that visitor."""
    if what == "deal":
        if not t["over"]:
            return "This hand is still going, so press Hit or Stand instead."
        t.update(you=[], dealer=[], over=False)
        for who_gets in ("you", "dealer", "you"):
            t[who_gets].append(draw(t))
        t["line"] = f"Visitors have {total(t['you'])[0]}. Hit or stand?"
        if total(t["you"])[0] == 21:
            house_plays(t)
    elif t["over"]:
        return "That hand just finished. Press Deal to start the next one."
    elif what == "hit":
        t["you"].append(draw(t))
        n = total(t["you"])[0]
        t["line"] = f"Visitors have {n}. Hit or stand?"
        if n > 21:
            finish(t)
        elif n == 21:
            house_plays(t)
    else:
        house_plays(t)
    t["turn"] += 1
    t["log"] = ([[who, what]] + t["log"])[:5]
    return t["line"]


def picture(t):
    im = Image.open(ART / "felt.jpg").convert("RGBA")
    sheet = Image.open(ART / "cards.png").convert("RGBA")
    font = lambda size: ImageFont.truetype(str(ART / "familjen-bold.ttf"), size)

    def card(c, x, y, tilt):
        i = (RANKS.index(c[:-1]) * 150, SUITS.index(c[-1]) * 210) if c else (0, 840)
        face = sheet.crop((i[0], i[1], i[0] + 150, i[1] + 210)).resize((114, 160), Image.LANCZOS)
        pad = Image.new("RGBA", (174, 220))
        pad.paste(face, (30, 30))
        pad = pad.rotate(tilt, Image.BICUBIC)
        dark = Image.new("RGBA", pad.size, (0, 0, 0, 0))
        dark.putalpha(pad.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda a: int(a * 0.55)))
        im.alpha_composite(dark, (x - 26, y - 20))
        im.alpha_composite(pad, (x - 30, y - 30))

    def row(hand, y, seed):
        step = min(128, 590 // max(1, len(hand) - 1))
        for i, c in enumerate(hand):
            card(c, 330 + i * step, y, ((i * 37 + seed) % 7 - 3) * 0.7)

    row(t["dealer"] + ([None] if len(t["dealer"]) == 1 else []), 102, 2)
    row(t["you"], 342, 5)
    d, cream, soft = ImageDraw.Draw(im), "#fff8ee", "#b9d3c8"
    for name, hand, y in (("Dealer", t["dealer"], 124), ("Visitors", t["you"], 364)):
        d.text((92, y), name, font=font(30), fill=soft)
        d.text((92, y + 30), str(total(hand)[0]), font=font(74), fill=cream)
    if t["over"]:
        f, w = font(38), 0
        w = d.textlength(t["line"], font=f)
        x, y = 600 - w / 2, 279
        d.rounded_rectangle((x - 26, y - 9, x + w + 26, y + 50), 30, fill="#ff5a1c")
        d.text((x, y - 1), t["line"], font=f, fill="#2a0d04")
    out = ART / "live"
    out.mkdir(exist_ok=True)
    for old in out.glob("hand-*.webp"):
        old.unlink()
    path = out / f"hand-{t['turn']}.webp"  # a new name each turn, so nobody sees a cached table
    im.convert("RGB").save(path, quality=86, method=6)
    return path.relative_to(ROOT).as_posix()


def key(what):
    url = f"https://github.com/{REPO}/issues/new?title=blackjack%3A+{what}&body=Just+press+the+green+button.+The+table+updates+in+about+a+minute."
    return f'<a href="{url}"><img src="assets/table/{what}.png" width="104" alt="{what.title()}"></a>'


def block(t, img):
    say = f"Dealer {total(t['dealer'])[0]}, visitors {total(t['you'])[0]}. {t['line']}"
    keys = key("deal") if t["over"] else key("hit") + key("stand")
    log = ", ".join(f"[{w}](https://github.com/{w}) ({m})" for w, m in t["log"])
    return "\n".join([
        f'<p align="center"><img src="{img}" width="100%" alt="{say}"></p>',
        f'<p align="center">{keys}</p>',
        "",
        f"Visitors have won {t['won']}, lost {t['lost']} and pushed {t['pushed']}. Last moves: {log}." if log else "Nobody has played yet, so the first move is yours.",
    ])


def gh(*args):
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout


def main():
    if sys.argv[1:] == ["reply"]:
        for n, text in json.loads(REPLIES.read_text()):
            gh(f"repos/{REPO}/issues/{n}/comments", "-f", f"body={text}\n\n[Back to the table](https://github.com/{REPO.split('/')[0]})")
            gh("-X", "PATCH", f"repos/{REPO}/issues/{n}", "-f", "state=closed")
        return
    t = json.loads(STATE.read_text())
    replies = []
    if sys.argv[1:] != ["redraw"]:
        for i in json.loads(gh(f"repos/{REPO}/issues?state=open&sort=created&direction=asc&per_page=50")):
            what = MOVES.get(i["title"].strip().lower())
            if what and "pull_request" not in i:
                replies.append([i["number"], move(t, what, i["user"]["login"])])
    put("table", block(t, picture(t)))
    STATE.write_text(json.dumps(t, indent=1) + "\n")
    REPLIES.write_text(json.dumps(replies))


if __name__ == "__main__":
    main()
