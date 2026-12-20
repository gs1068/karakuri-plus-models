<div align="center">

# KARAKURI + models

寸法と判断をコードに置き、形・強度の検査・刷る条件までを生成する 3D モデルの棚

</div>

## 台帳

名前を押すと、使い方の図・部品の絵・印刷の条件が見られる。

### 机まわり

| | モデル | 対応機種 | 印刷 |
|:-:|---|---|:-:|
| <a href="docs/models/macbook_shelf/"><img src="docs/models/macbook_shelf/thumb.jpg" width="120" alt="ディスプレイ裏の MacBook 棚"></a> | **[ディスプレイ裏の MacBook 棚](docs/models/macbook_shelf/)** `印刷できる`<br><sub>Studio Display のスタンドの柱に掛け、閉じた MacBook を画面の裏に立てて隠す。正面からは何も見えない</sub> | Apple Studio Display・傾き調整スタンド（高さ調整なし）<br>MacBook Pro 14 インチ | ABS<br>2&nbsp;h&nbsp;33&nbsp;m<br>76&nbsp;g |

<sub>印刷の時間と重さは Bambu Studio のスライスの見積もり。
図と絵は形のデータから描いたもので、写真ではない。</sub>

## 作り方

```bash
task setup                  # 依存を入れる
task cad -- <モデル>        # FreeCAD で形を組む（build/<モデル>/ に STL・STEP・FCStd）
task strength -- <モデル>   # 掛けて使う部品の強度
task print -- <モデル>      # 刷る条件の入った 3MF と .gcode.3mf
task readme                 # この台帳とモデルのページを書き直す
```

1 モデルは `src/models/<名前>/` の `spec.py`（値と判断）と `parts.py`（形）。
共通の道具は `src/karakuri/`、外の物の公式寸法は `src/catalog/` にある。

## ライセンス

- 道具（下の 2 つ以外）: [MIT](LICENSE)
- モデル（`src/models/`・`docs/models/` と、そこから作る STL・STEP・3MF）: [CC BY-NC-SA 4.0](LICENSE-MODELS)。個人での利用と改造は自由、商用は不可
- Bambu Studio の標準プリセット（`src/karakuri/infra/bambu/presets/`）: [AGPL-3.0](src/karakuri/infra/bambu/presets/NOTICE)
