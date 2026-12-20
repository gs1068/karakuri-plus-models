---
name: publish-model
description: モデルを MakerWorld に出す（英語の紹介文 LISTING を書く・実物の写真をそろえる・投稿の一式と手順書を出す）。TRIGGER when モデルを公開・投稿・MakerWorld に載せる・紹介文や説明文を書くとき。
---

# モデルを MakerWorld に出す

投稿は MakerWorld の Web のフォームから手で行う（公式の API は無い。非公式の API やブラウザの自動操作は使わない）。
それ以外はこのリポジトリの task で出す。数字（時間・重さ・部品の数・印刷の条件）は値から入るので、手で書かない。

## 1. 出せる状態か

- `task check` が通る
- 刷って使えることを確かめてある（使用者が「完成」と言っている）
- `task cad -- <モデル>` と `task print -- <モデル>` が済んでいる（`build/<モデル>/` に STL・STEP・3MF）
- `task readme` で台帳とモデルのページが最新

## 2. 英語の紹介文（`spec.py` の `LISTING`）

`karakuri.domain.listing.Listing` を `src/models/<モデル>/spec.py` に置く。上限と英語だけであることは `tests/app/test_makerworld.py` が止める。

| 欄 | 書き方 |
|---|---|
| `title` | 50 字以内。何に使う物か＋対応する物。例: `Hidden MacBook Shelf for Apple Studio Display` |
| `summary` | 2 文。何をする物か、使うと何が良いか。誇張しない（"best" "perfect" を使わない） |
| `fits` | 対応する物を、型や条件まで具体的に（例: `tilt-adjustable stand (not height-adjustable)`） |
| `steps` | 取り付けか組み立ての手順。1 手順 1〜2 文。左右・向きは見て分かる言葉で |
| `notes` | 印刷の注意だけ。素材の安全（ABS なら囲いと換気）と、はめあいがきついときの対処 |
| `tags` | 10 個まで・合計 100 字まで。検索で使われる一般の言葉 |

- 事実だけを書く。spec に無いことを推測で足さない（例: MacBook をどちらの辺を下に立てるか、が値に無ければ書かない）
- 数字は書かない（説明文に値から入る）
- 個人名を書かない。屋号は KARAKURI +

## 3. 実物の写真

- `docs/models/<モデル>/photos/` に 4 枚以上。名前の順で 1 枚目がカバー（後ろからの全体など、使っている姿が分かるもの）
- 残りは別の角度（横から・部品だけの寄りなど）。レンダーや画面の写しは不可
- 入れる前に EXIF（撮った場所・機種）を消す。残っていると `tests/repo/test_public.py` が止める
- 4:3 と 3:4 への切り抜きは task がやる

## 4. 一式と手順書

```bash
task makerworld:open -- <モデル>
```

`~/Desktop/<モデル>_makerworld/` に一式を写し、手順書（`UPLOAD.html`）と説明文（`description.html`）を開く。
手順書は ①〜④ の画面ごとに、入れるファイル・名前・タグ・プロファイル名・外す機種・ライセンスの答え方を、そのモデルの値で埋めてある。
使用者には手順書に沿って案内し、画面の写しが来たらその画面の欄だけ答える。

## 5. 公開のあと

- 使用者が MakerWorld の URL をくれたら、モデルのページ（`docs/models/<モデル>/README.md` を出す `karakuri.app.readme.page`）に足す仕組みを作る（まだ無い）
- コミットと push は使用者が言ったときだけ

## アカウントの自己紹介（一度だけ）

```
Functional prints, designed in code.
Every dimension comes from official specs, and every part is checked for fit and strength before release. Printed and tested on a Bambu Lab X2D.
Source: github.com/gs1068/karakuri-plus-models
```
