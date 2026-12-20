"""未決の一覧（task tbd）。"""

from karakuri.app.registry import opens
from karakuri.domain.decision import Open


def main() -> None:
    """未決を全部出す。"""
    found = opens()
    for f in found:
        assert isinstance(f.entry, Open)
        print(f"【TBD】{f.where}: {f.entry.why}")
    print(f"{len(found)} 件")


if __name__ == "__main__":
    main()
