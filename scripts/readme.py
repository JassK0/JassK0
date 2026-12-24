"""Small helpers shared by the two scripts: replace one marked block of README.md."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent


def put(name: str, body: str) -> None:
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(
        rf"(<!-- {name}:start -->\n)(?:.*?\n)?(<!-- {name}:end -->)",
        lambda m: m.group(1) + body + "\n" + m.group(2),
        text,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"README.md needs exactly one {name} block, found {n}")
    path.write_text(new, encoding="utf-8")
