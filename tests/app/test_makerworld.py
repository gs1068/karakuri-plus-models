from karakuri.app.makerworld import description, guide, html, listing, profile_name
from karakuri.app.readme import card, listed


def test_台帳のモデルは英語の載せる文を持つ() -> None:
    for m in listed():
        assert listing(m).title.isascii()


def test_説明の数字は台帳と同じ値から入る() -> None:
    for m in listed():
        c = card(m)
        text = description(m, c, listing(m))
        assert f"{c.grams:.0f} g" in text
        assert f"{c.pieces} on one plate" in text
        assert text.isascii()


def test_説明の_HTML_は見出しと箇条書きと番号を形のまま持つ() -> None:
    text = html("# Title\n\nIntro & more\n\n- a\n- b\n\n1. one\n2. two\n")
    assert "<h1>Title</h1>" in text
    assert "<p>Intro &amp; more</p>" in text
    assert "<ul>\n<li>a</li>\n<li>b</li>\n</ul>" in text
    assert "<ol>\n<li>one</li>\n<li>two</li>\n</ol>" in text


def test_手順書はそのモデルの値で埋まる() -> None:
    for m in listed():
        c = card(m)
        text = guide(m, c, listing(m))
        assert listing(m).title in text
        assert profile_name(m) in text
        assert f"`{m}.3mf`" in text


def test_プロファイル名は_50_字以内で機種名と禁句を入れない() -> None:
    for m in listed():
        name = profile_name(m)
        assert len(name) <= 50
        assert not {"fast", "best", "official", "x2d"} & set(
            name.lower().replace(",", " ").split()
        )


TITLE_MAX = 50
"""MakerWorld の Model name の上限（字）。"""
TAGS_MAX = 10
TAGS_CHARS_MAX = 100
"""Tags の欄の合計の上限（字）。"""


def test_載せる文は_MakerWorld_の上限に収まる() -> None:
    for m in listed():
        text = listing(m)
        assert len(text.title) <= TITLE_MAX
        assert len(text.tags) <= TAGS_MAX
        assert sum(len(t) for t in text.tags) <= TAGS_CHARS_MAX
        words = (text.title, text.summary, *text.fits, *text.steps, *text.notes, *text.tags)
        assert all(w.isascii() for w in words)
        assert text.steps, "取り付けか組み立ての手順を書く"


def test_入れ子の箇条書きも平らな箇条書きになる() -> None:
    assert "<li>child</li>" in html("- parent\n  - child\n")
