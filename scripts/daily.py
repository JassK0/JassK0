"""Once a day: light the banner with the next photo, and 3D print the past year of contributions as a skyline."""
import datetime
import json
import math
import os
import sys
import urllib.request

from readme import ROOT, put

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "JassK0")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
SITE = "https://jassk0.github.io/"
PHOTOS = [
    ("corner", "Corner at dusk", "20 mm, ƒ/4, 1/60 s"), ("parasail", "Parasail", "50 mm, ƒ/6.3, 1/4000 s"),
    ("eagle", "Carousel eagle", "36 mm, ƒ/7.1, 1/160 s"), ("waves", "Low sun, breaking wave", "50 mm, ƒ/9, 1/4000 s"),
    ("centro", "Streetlights, pink sky", "50 mm, ƒ/5.6, 1/80 s"), ("tree", "The big tree", "50 mm, ƒ/5.6, 1/80 s"),
    ("star", "Sunstar", "32 mm, ƒ/16, 1/3200 s"), ("ride", "Spinning ride", "36 mm, ƒ/5.6, 1/160 s"),
    ("bigfoot", "Fair warning", "50 mm, ƒ/5.6, 1/640 s"),
]


def ask(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def calendar():
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{weekday contributionCount}}}}}}"
    c = ask("https://api.github.com/graphql", {"query": q, "variables": {"u": USER}})["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return c["totalContributions"], [[(d["weekday"], d["contributionCount"]) for d in w["contributionDays"]] for w in c["weeks"]]


def skyline(weeks):
    """An isometric print. Every active day is a tower; the busier the day, the taller it gets."""
    W, H, LEVELS, TOP, DUR = 1200, 430, 10, 150, 22
    peak = max([n for w in weeks for _, n in w] + [1])
    ax, ay, bx, by, k = 18.6, 1.9, -8.2, 11.2, 0.84  # one step along the weeks, one step along the days, tower width
    x0, y0 = (W - len(weeks) * ax - 7 * bx) / 2, 198
    at = lambda u, v, z=0: (x0 + u * ax + v * bx, y0 + u * ay + v * by - z)
    poly = lambda pts: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
    towers, floor = [], []
    for u, week in enumerate(weeks):
        for v, n in week:
            a, b, c, d = at(u, v), at(u + k, v), at(u + k, v + k), at(u, v + k)
            floor.append(poly([a, b, c, d]))
            if not n:
                continue
            level = max(1, math.ceil(LEVELS * math.sqrt(n / peak)))
            z = level * TOP / LEVELS
            up = lambda p: (p[0], p[1] - z)
            left, right, roof = poly([d, c, up(c), up(d)]), poly([c, b, up(b), up(c)]), poly([up(a), up(b), up(c), up(d)])
            i = f"{u}_{v}"
            window = poly([d, c, b, (b[0], b[1] - TOP - 30), (d[0], d[1] - TOP - 30)])
            towers.append(f'<clipPath id="c{i}"><path d="{window}"/></clipPath><g clip-path="url(#c{i})"><g class="l{level}"><path fill="#ff4a08" d="{left}"/><path fill="#c23305" d="{right}"/><path fill="url(#w)" d="{left}{right}"/><path fill="#ff8450" d="{roof}"/></g></g>')
    rise = "".join(f".l{i}{{animation:r{i} {DUR}s linear infinite;animation-delay:-9s}}@keyframes r{i}{{0%,4%{{transform:translateY({i * TOP / LEVELS + 14:.0f}px)}}{4 + 56 * i / LEVELS:.1f}%,96%{{transform:none}}100%{{transform:translateY({i * TOP / LEVELS + 14:.0f}px)}}}}" for i in range(1, LEVELS + 1))
    n = len(weeks)
    bed = [at(-1.2, -1), at(n + 1, -1), at(n + 1, 8), at(-1.2, 8)]
    side = [bed[3], bed[2], (bed[2][0], bed[2][1] + 15), (bed[3][0], bed[3][1] + 15)]
    edge = [bed[2], bed[1], (bed[1][0], bed[1][1] + 15), (bed[2][0], bed[2][1] + 15)]
    fins = "".join(f'<rect x="-15" y="{-88 + i * 7}" width="30" height="4" rx="1.5" fill="url(#m)"/>' for i in range(6))
    nx, ny = at(n * 0.5, 3.5)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"><title>A year of contributions, 3D printed as a skyline</title><style>
{rise}.z{{animation:z {DUR}s linear infinite;animation-delay:-9s}}@keyframes z{{0%,4%{{transform:none}}60%{{transform:translateY(-{TOP}px)}}66%,96%{{transform:translateY(-{TOP + 60}px)}}100%{{transform:none}}}}
.x{{animation:x 5.5s ease-in-out infinite alternate}}@keyframes x{{from{{transform:translate(-{n * ax * 0.4:.0f}px,-{n * ay * 0.4:.0f}px)}}to{{transform:translate({n * ax * 0.4:.0f}px,{n * ay * 0.4:.0f}px)}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.z{{transform:translateY(-{TOP + 60}px)}}}}</style>
<defs><linearGradient id="s" x2=".25" y2="1"><stop stop-color="#4a3a48"/><stop offset=".5" stop-color="#a45a48"/><stop offset="1" stop-color="#2a1a1c"/></linearGradient><linearGradient id="m"><stop stop-color="#77797d"/><stop offset=".35" stop-color="#e9ebed"/><stop offset="1" stop-color="#6b6d71"/></linearGradient><linearGradient id="b"><stop stop-color="#8b5a16"/><stop offset=".4" stop-color="#f1c667"/><stop offset="1" stop-color="#7d4f10"/></linearGradient><linearGradient id="g" x2="1" y2=".3"><stop stop-color="#7c5a24"/><stop offset=".5" stop-color="#a57c38"/><stop offset="1" stop-color="#6a4b1c"/></linearGradient><linearGradient id="o"><stop stop-color="#b93004"/><stop offset=".4" stop-color="#ff7038"/><stop offset="1" stop-color="#c93805"/></linearGradient><radialGradient id="h"><stop stop-color="#ffd9a8" stop-opacity=".5"/><stop offset="1" stop-color="#ffd9a8" stop-opacity="0"/></radialGradient>
<pattern id="w" width="9" height="3" patternUnits="userSpaceOnUse"><rect y="2" width="9" height="1" fill="#5c1500" opacity=".3"/></pattern><clipPath id="v"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>
<g clip-path="url(#v)"><rect width="{W}" height="{H}" fill="url(#s)"/><circle cx="250" cy="110" r="70" fill="url(#h)"/><circle cx="930" cy="80" r="100" fill="url(#h)"/><circle cx="1090" cy="190" r="44" fill="url(#h)"/>
<path fill="#1a1a1c" d="{poly(side)}"/><path fill="#0e0e10" d="{poly(edge)}"/><path fill="url(#g)" d="{poly(bed)}"/><path fill="#5d421a" opacity=".55" d="{''.join(floor)}"/>{''.join(towers)}
<g transform="translate({nx:.0f} {ny:.0f})"><g class="z"><g class="x"><rect x="-5" y="-520" width="10" height="430" fill="url(#o)"/>{fins}<rect x="-6" y="-92" width="12" height="60" fill="url(#m)"/><rect x="-24" y="-46" width="48" height="26" rx="4" fill="url(#m)"/><rect x="-25" y="-24" width="50" height="6" rx="3" fill="#2b4fd8"/><path fill="url(#b)" d="M-11-18H11V-10L3 0H-3L-11-10Z"/></g></g></g></g></svg>
"""


def main():
    day = datetime.datetime.now(datetime.timezone.utc).date()
    name, title, how = PHOTOS[day.toordinal() % len(PHOTOS)]
    put("light", f'<a href="{SITE}"><img src="assets/light/{name}.webp" width="100%" alt="The name jass written in one strand of orange printer filament, with a camera, a 3D printed rabbit, a casino chip and a keycap hanging from it"></a>\n\n<sub>Today it is lit by one of my photos: **{title}**, {how}. Tomorrow, a different one.</sub>')
    if "--light" in sys.argv:
        return
    count, weeks = calendar()
    (ROOT / "assets" / "skyline.svg").write_text(skyline(weeks), encoding="utf-8")
    put("skyline", f'<img src="assets/skyline.svg" width="100%" alt="A year of contributions 3D printed as an orange skyline, one tower for each active day">\n\n<sub>{count:,} contributions in the past year, printed fresh every morning. Each tower is a day.</sub>')


if __name__ == "__main__":
    main()
