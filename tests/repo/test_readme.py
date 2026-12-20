from karakuri.app.readme import (
    DOCS,
    PAGE,
    PARTS,
    README,
    RECORD,
    THUMB,
    USAGE,
    card,
    ledger,
    listed,
    page,
)


def test_台帳に載るモデルは絵と刷る記録がある() -> None:
    missing = [
        f"{m}/{name}"
        for m in listed()
        for name in (USAGE, PARTS, THUMB, RECORD, PAGE)
        if not (DOCS / m / name).exists()
    ]
    assert missing == [], "task print と task readme を回す"


def test_README_は台帳から作ったものと同じ() -> None:
    assert README.read_text(encoding="utf-8") == ledger([card(m) for m in listed()]), (
        "task readme"
    )


def test_モデルのページは台帳から作ったものと同じ() -> None:
    stale = [
        m for m in listed() if (DOCS / m / PAGE).read_text(encoding="utf-8") != page(card(m))
    ]
    assert stale == [], "task readme"


def test_台帳に無いモデルの置き場を残さない() -> None:
    assert sorted({p.name for p in DOCS.iterdir()} - set(listed())) == []
