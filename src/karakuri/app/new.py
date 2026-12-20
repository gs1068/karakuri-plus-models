"""モデルのひな形を作る（task new -- <名前> <題>）。"""

import sys
from pathlib import Path
from typing import Final

MODELS: Final = Path(__file__).resolve().parents[2] / "models"

TEMPLATE: Final = Path(__file__).resolve().parent / "template"


def create(name: str, title: str, root: Path = MODELS) -> Path:
    """`root/name` にひな形を書く。"""
    if not name.isidentifier() or name != name.lower():
        msg = f"名前は小文字とアンダースコア: {name}"
        raise ValueError(msg)
    target = root / name
    if target.exists():
        msg = f"もうある: {target}"
        raise FileExistsError(msg)
    target.mkdir(parents=True)
    (target / "__init__.py").write_text(f'"""{title}。"""\n', encoding="utf-8")
    for kind in ("spec", "parts"):
        text = (TEMPLATE / f"{kind}.py.tmpl").read_text(encoding="utf-8")
        (target / f"{kind}.py").write_text(text.format(title=title), encoding="utf-8")
    return target


def main() -> None:
    """引数で受けて作る。"""
    name, title = sys.argv[1], sys.argv[2]
    print(create(name, title))


if __name__ == "__main__":
    main()
