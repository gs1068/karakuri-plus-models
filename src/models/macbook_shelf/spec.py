"""ディスプレイ裏の MacBook 棚の値と判断。"""

from catalog import abs_molded, bambu_abs, macbook_pro_14, workshop
from karakuri.domain.checks.strength import Limits
from karakuri.domain.decision import LENGTH_STEP, OUTLINE_STEP, Choice, Status
from karakuri.domain.listing import Listing
from karakuri.domain.make.fdm import Material, Placed, Plate, Rules, Support, SupportShape
from karakuri.domain.model import Model

MODEL = Model(
    title="ディスプレイ裏の MacBook 棚",
    summary="Studio Display のスタンドの柱に掛け、閉じた MacBook を画面の裏に立てて隠す。"
    "正面からは何も見えない",
    fits=("Apple Studio Display・傾き調整スタンド（高さ調整なし）", "MacBook Pro 14 インチ"),
    category="机まわり",
)

LISTING = Listing(
    title="Hidden MacBook Shelf for Apple Studio Display",
    summary="Hooks onto the column of the Studio Display stand and holds a closed MacBook upright "
    "behind the screen. Nothing shows from the front, and the cables stay short.",
    fits=(
        "Apple Studio Display with the tilt-adjustable stand (not height-adjustable)",
        "MacBook Pro 14-inch (closed)",
    ),
    steps=(
        "Slide the left half onto the stand from the left side. The hook rests on the hinge "
        "and the clasp wraps the left edge of the column.",
        "Slide the right half in from the right, raised a little along the column, until its "
        "holes sit over the pins of the left half. Lower it onto the pins.",
        "Stand the closed MacBook in the slot, long edge down.",
    ),
    notes=(
        "Print in ABS with the enclosure closed, and keep the room ventilated.",
        "The clasps fit the column with no clearance. If a clasp is too tight, sand its inner face "
        "lightly.",
    ),
    tags=("Studio Display", "MacBook", "desk setup", "stand", "cable management"),
)

HIDDEN = Choice(
    "正面から棚も MacBook も見えない・ケーブルが無理なく通る",
    Status.CONFIRMED,
    why="使用者の絶対条件",
)

PLACEMENT = Choice(
    "閉じて長い辺を下に・柱のすぐ後ろに鉛直に立てる",
    Status.CONFIRMED,
    why="ディスプレイを壁に寄せたまま柱の裏の空きに収まる。柱に近いほど腕が短く強い。ポートが左右にありケーブルが近い",
    rejected={
        "閉じて横に寝かせる": "奥行き 221 が後ろへ出て、ディスプレイを前に出すことになる",
        "柱に沿わせて傾ける": "見えない高さに置くと上の端が画面の背面に当たる",
    },
)

TOP_GAP = Choice(
    1.0,
    Status.PROVISIONAL,
    why="柱の上の端と画面の背面のすき間。手元の 1 台を使用者が見た値",
    caveat="目で見た値。前へ回る爪を入れない形にして、この値に頼らない",
)

# ── 柱（公式の資料に無い。使用者が見た値と写真から）──────────────────────────

COLUMN_TILT = Choice(
    19.0,
    Status.PROVISIONAL,
    why="柱の裏は鉛直から 19°。使用者の横からの写真（IMG_0699）で 19°、刷った棚を掛けた写真でも 18〜20°",
    rejected={13.0: "参考の掛け具 2 つから読んだ値。刷ると棚が前へ回って MacBook が前へ倒れた"},
)
COLUMN_TOP = Choice(
    195.0,
    Status.PROVISIONAL,
    why="机から柱の上の端まで。写真（IMG_0700）で画面の下の縁より約 81 上（柱の幅を物差し）。"
    "116 + 81 = 197 を低い側へ丸める",
    step=LENGTH_STEP,
    caveat="写真の遠近で ±10 ほど外れうる。最初の試し刷りで確かめる",
)
HINGE_R = Choice(
    8.0,
    Status.PROVISIONAL,
    why="柱の上の端はヒンジの軸を包む丸。使用者が見た太さ 約 16",
    rejected={8.5: "参考の掛け具のフックの内側と写真の比から読んだ値。実物より大きい"},
    step=LENGTH_STEP,
)
COLUMN_THICK = Choice(
    7.3,
    Status.PROVISIONAL,
    why="柱の板の厚み。使用者が見た値",
    rejected={6.0: "写真で斜めに当てた鋼尺から読んだ値。実物より薄い"},
    step=LENGTH_STEP,
)
COLUMN_WIDTH = Choice(
    152.2,
    Status.PROVISIONAL,
    why="柱の幅。使用者が見た値",
    rejected={159.0: "写真を穴の幅で割り戻して読んだ値"},
    step=LENGTH_STEP,
)

# ── 隠す高さ ───────────────────────────────────────────────────────────────

HIDE_ABOVE = Choice(
    123.0,
    Status.CONFIRMED,
    why="画面の下の縁 116（公式の全高 478 − VESA 版の高さ 362）に、"
    "画面を ±25° 傾けたとき下の縁が上がる量（約 7）を足す。これより下に何も置かない",
    step=LENGTH_STEP,
)

# ── 棚の形 ─────────────────────────────────────────────────────────────────

WALL = Choice(
    6.0,
    Status.PROVISIONAL,
    why="板の厚み。左右の端で止めても残るねじれで、フックが丸から外れない厚み",
    rejected={4.0: "右の端だけで止めた形で、奥側の端がねじれて丸から外れた"},
    step=LENGTH_STEP,
)
SPAN = Choice(
    153.0,
    Status.PROVISIONAL,
    why="左右の折り返しの内側の間。柱の幅 152.2 に、はめあいの余裕を片側 0.4",
    rejected={161.0: "柱の幅が分からなかったときの余裕。横に最大 10 ガタついた"},
    step=OUTLINE_STEP,
)
LAP = Choice(
    24.0,
    Status.PROVISIONAL,
    why="溝の底の真ん中で、左右の底を上下半分ずつ重ねる長さ。ピン 2 本と、その間と外に肉が残る",
    step=OUTLINE_STEP,
)
PIN_D = Choice(
    6.0,
    Status.PROVISIONAL,
    why="継ぎ目のピンの直径。0.4 のノズルで丸く刷れ、横に引かれても折れない太さ",
    step=LENGTH_STEP,
)
PIN_PITCH = Choice(
    12.0, Status.PROVISIONAL, why="2 本のピンの間（左右の向き）", step=LENGTH_STEP
)
PIN_FIT = Choice(
    0.3,
    Status.PROVISIONAL,
    why="ピンと穴のすき間（片側）。別々に刷る 2 つの部品のはめあいとして、FDM でよく使われる目安",
    step=LENGTH_STEP,
)
CLEAR = Choice(
    0.3,
    Status.PROVISIONAL,
    why="フックと丸、板と柱の裏のすき間。はめあいの余裕だけ。余裕があると棚が回ってずり落ちる",
    rejected={
        1.5: "巻き 27° と合わせると、先の内側が丸の頂上より 0.4 高く、持ち上げずに後ろへ外れてずり落ちた",
        0.5: "はめあいより大きい余裕。刷ると棚が回った",
    },
    step=LENGTH_STEP,
)
HOOK_PAST = Choice(
    29.0,
    Status.PROVISIONAL,
    why="フックが丸の頂上を前へ越える角度（°）。すき間 0.3 と合わせ、持ち上げないと後ろへ外れない。"
    "先の前への出は、刷って画面の取り付け部に触れなかった形より前へ出さない",
    rejected={30.0: "円弧を細かく刻むと先の角が前へ出て、画面の背面との余裕が 2 を切る"},
)
LIFT = Choice(
    3.5,
    Status.PROVISIONAL,
    why="掛けるとき右を柱に沿って上へ滑らせる長さ。継ぎ目のピン（高さ 2.7）を越える",
    step=LENGTH_STEP,
)
FLOOR_Z = Choice(
    132.0,
    Status.PROVISIONAL,
    why="溝の底（MacBook の底）。後ろへ下がる底の一番低い所でも隠す高さ 123 より上",
    step=LENGTH_STEP,
)
CRADLE_IN = Choice(
    16.6,
    Status.PROVISIONAL,
    why="溝の内のり。MacBook の足込みの厚み 16.56（公式の寸法図）に合わせ、前後に遊ばない",
    rejected={17.0: "出し入れの余裕 0.44。刷ると MacBook が溝の中で傾いた"},
    step=LENGTH_STEP,
)
CRADLE_WALL = Choice(
    40.0, Status.PROVISIONAL, why="溝の後ろの板（MacBook の背中側）の高さ", step=OUTLINE_STEP
)
LEAN = Choice(
    0.0,
    Status.PROVISIONAL,
    why="溝を垂直に立て、MacBook を垂直に立てる。溝の前の三角で前後の面が平行になり、ガタつかない",
    rejected={3.0: "溝を後ろへ倒し、刷ると MacBook が後ろへ倒れた"},
)
BEND_R = Choice(
    5.0,
    Status.PROVISIONAL,
    why="曲げの中心の半径。内 3・外 7 の同心で、1 枚の板を曲げた形にそろえる。"
    "FEM で、内の角を 0.5 から 3 にすると溝の根元の応力の集中が半分になった",
    step=LENGTH_STEP,
)
CLASP_REACH = Choice(
    20.0,
    Status.PROVISIONAL,
    why="爪が柱の前へ回り込む長さ。横の遊び 0.4 を引いても 5 以上掛かる",
    step=OUTLINE_STEP,
)
CLASP_TOP = Choice(
    164.0,
    Status.PROVISIONAL,
    why="爪の上の端の高さ。柱に沿って上へ滑らせても、ヒンジの丸の下（約 178）に当たらない",
    step=LENGTH_STEP,
)
LIP_CLEAR = Choice(
    0.0,
    Status.PROVISIONAL,
    why="柱の前の面と爪の内側のすき間（柱に直交して）。すき間があると棚がずり落ちて回り、MacBook が傾く。"
    "爪は柱に沿って横から滑らせて掛けるので、すき間が無くても入る",
    rejected={
        2.0: "右を真上に持ち上げる前提の余裕。刷ると手を離したとき棚が回ってずり落ちた",
        0.3: "はめあいの余裕。刷ると棚が少しずり落ちて MacBook が傾いた",
    },
    step=LENGTH_STEP,
)
UNHOOK_LIFT = Choice(
    0.5,
    Status.PROVISIONAL,
    why="外すのに要る持ち上げの下限（mm）。これより浅いと、少し回っただけで丸から外れる",
)
QUAKE = Choice(
    0.5,
    Status.PROVISIONAL,
    why="前後の揺れの加速度（g）。この揺れでもどの受けも離れず、一瞬の上限の応力に収まる",
)
QUAKE_STRESS = Choice(
    round(bambu_abs.TENSILE_XY.value / abs_molded.SAFETY_MIN.value, 1),
    Status.PROVISIONAL,
    why="揺れの一瞬の応力の上限（MPa）。刷った ABS の XY の引張強さ ÷ 安全率 2。クリープは見込まない",
    sources=(bambu_abs.TENSILE_XY.source, abs_molded.SAFETY_MIN.source),
)

LOOK = Choice(
    "厚み一定の 1 枚の板を、中心の半径 5 で同心に曲げた形。断面は途切れない 1 本の線。"
    "左右対称の 2 つ割りで、それぞれ外の端を柱の縁を包むように折り返す。溝の底の真ん中を上下半分ずつ"
    "重ね、ピンと穴ではめる。爪は柱の角張った縁に合わせて角を直角にする",
    Status.CONFIRMED,
    why="使用者の方針。シンプルで余計な飾りを付けない。柱の斜面に沿わせ、取って付けた塊を作らない",
)

PRINTED: float = bambu_abs.TENSILE_XY.value / abs_molded.YIELD.value
"""刷った ABS（XY）と成形の ABS の強さの比。クリープもこの比で弱いとみなす。"""

STRENGTH_LIMITS = Limits(
    mass=macbook_pro_14.MASS_MAX,
    factor=Choice(
        1.0,
        Status.PROVISIONAL,
        why="クリープの上限と比べるのは常にかかる重さ。置く瞬間の 2 倍は短時間で、"
        "上限の 2 倍でも XY の引張 33 MPa より十分小さい",
    ),
    stress=Choice(
        round(abs_molded.STRESS_1PCT_100KH.value * PRINTED / abs_molded.SAFETY_MIN.value, 1),
        Status.PROVISIONAL,
        why="成形 ABS の 100000 h でひずみ 1 % の応力 × 刷った比 ÷ 安全率 2",
        sources=(abs_molded.STRESS_1PCT_100KH.source, abs_molded.SAFETY_MIN.source),
        caveat="刷った ABS のクリープの資料は無い。強さの比で弱めた推測",
    ),
    creep_modulus=Choice(
        round(
            5.0
            / abs_molded.STRAIN_5MPA_100KH.value
            * bambu_abs.TENSILE_MODULUS_XY.value
            / abs_molded.TENSILE_MODULUS.value
        ),
        Status.PROVISIONAL,
        why="成形 ABS の 100000 h・5 MPa のひずみから出す弾性率 × 刷った引張弾性率の比",
        sources=(abs_molded.STRAIN_5MPA_100KH.source, bambu_abs.TENSILE_MODULUS_XY.source),
        caveat="刷った ABS のクリープの資料は無い。弾性率の比で弱めた推測",
    ),
    swing=Choice(
        1.0,
        Status.PROVISIONAL,
        why="溝の先が 1 動いても、隠す高さの余裕 5 と画面の背面までの間に収まる",
    ),
)

MATERIAL = Choice(Material.ABS, Status.CONFIRMED, why="使用者の指定")

ORIENTATION = Choice(
    "断面を造形面に寝かせ、外の端の折り返しを下にする",
    Status.PROVISIONAL,
    why="どの層にも断面が丸ごと入り、曲げで層がはがれない。折り返しは造形面から立ち上がる。"
    "上になる真ん中の端の継ぎ目の舌とピンだけが横に張り出す",
    rejected={"使う向きのまま": "フックの下が張り出し、層の向きに曲げが掛かる"},
)
SUPPORT = Choice(
    Support(SupportShape.TREE, bed_only=True),
    Status.PROVISIONAL,
    why="上になる継ぎ目の舌が張り出す所だけを、造形面から立てる木の形のサポートで受ける",
)

MAKE = workshop.fdm(
    MATERIAL,
    (
        Plate(
            "棚",
            (
                Placed(
                    "shelf_left",
                    (100.0, 160.0),
                    turn=(0.0, 90.0, 0.0),
                    rules=Rules(support=SUPPORT),
                ),
                Placed(
                    "shelf_right",
                    (200.0, 160.0),
                    turn=(0.0, -90.0, 0.0),
                    rules=Rules(support=SUPPORT),
                ),
            ),
        ),
    ),
)
