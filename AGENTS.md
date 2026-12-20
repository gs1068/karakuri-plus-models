# AGENTS.md

**karakuri-plus-models** — KARAKURI + の 3D モデル。 値と判断をコードに置き、形と作る条件（3MF など）を生成する。
1 モデル = `src/models/<名前>/`（`spec.py` と `parts.py`）。 共通の道具は `src/karakuri/`、外の物の公式寸法は `src/catalog/`。

## 一次情報はコード

- 値は出典つきの値の型で書く（【確定】【暫定】【TBD】）。 【TBD】を残したまま作る条件を出さない
- 書かれていない仕様を推測で補完しない。 外の物の寸法は公式の資料から取り、資料そのものは置かずに URL を書く
- 決める値は作れる刻みに丸めてから出す（位置・長さ 0.1、外形 0.5）
- 経緯は git のコミットメッセージに書く（英語・短い命令形）

## 検査

`task check` が pre-commit と同じものを全部回す。 CI も同じ。
モデル同士は互いを読まない。 共通にしたいものは `karakuri` か `catalog` に上げる。

## 応答

日本語で応答する。

## 手順（スキル）

決まった作業の手順は `.agents/skills/<名前>/SKILL.md` にある（Claude Code は `.claude/skills` から同じものを読む）。

- `publish-model`: MakerWorld に出す（英語の紹介文・実物の写真・投稿の一式と手順書）
