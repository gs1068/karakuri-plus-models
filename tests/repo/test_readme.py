from karakuri.app.readme import DOCS, README, card, listed, text


def test_台帳に載るモデルは絵と刷る記録がある() -> None:
    missing = [
        f"{m}{suffix}"
        for m in listed()
        for suffix in (".jpg", ".json")
        if not (DOCS / f"{m}{suffix}").exists()
    ]
    assert missing == [], "task print と task readme を回す"


def test_README_は台帳から作ったものと同じ() -> None:
    assert README.read_text(encoding="utf-8") == text([card(m) for m in listed()]), (
        "task readme で書き直す"
    )


def test_台帳に無いモデルの絵を残さない() -> None:
    assert sorted({p.stem for p in DOCS.glob("*")} - set(listed())) == []
