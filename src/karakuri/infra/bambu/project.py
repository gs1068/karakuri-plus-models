"""3MF の中身を書く。CLI は物体ごとの設定を受けないので、3MF に書かせてから足す。"""

import json
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

MODEL_SETTINGS: Final = "Metadata/model_settings.config"
PROJECT_SETTINGS: Final = "Metadata/project_settings.config"
CHANGED: Final = "different_settings_to_system"
"""空のままだと、画面のアプリが同じ名前の標準のプリセットの値に戻す。"""
_FILAMENT: Final = 1


@dataclass(frozen=True, slots=True)
class Piece:
    """3MF の物体 1 つ。"""

    name: str
    stl: Path
    settings: Mapping[str, str]


def assembled_name(index: int) -> str:
    """CLI が並べ方の番号から付ける物体の名前。"""
    return f"assemble_{index}"


def write_assemble_list(plates: Sequence[tuple[str, Sequence[Piece]]], path: Path) -> None:
    """並べ直さずに置く、プレートごとの物体。STL は置き場所へ動かしてある。"""
    listed = []
    index = 0
    for label, pieces in plates:
        objects = []
        for piece in pieces:
            index += 1
            objects.append(
                {
                    "path": str(piece.stl),
                    "subtype": "normal_part",
                    "count": 1,
                    "filaments": [_FILAMENT],
                    "assemble_index": [index],
                    "pos_x": [0],
                    "pos_y": [0],
                    "pos_z": [0],
                }
            )
        listed.append({"plate_name": label, "need_arrange": False, "objects": objects})
    path.write_text(json.dumps({"plates": listed}, ensure_ascii=False, indent=1), "utf-8")


def configure_objects(xml: bytes, pieces: Sequence[Piece]) -> bytes:
    """物体に部品の名前を付け、設定を名前のすぐ後ろに足す。"""
    wanted = {assembled_name(i): p for i, p in enumerate(pieces, start=1)}
    root = ET.fromstring(xml)
    found: set[str] = set()
    for obj in root.iter("object"):
        title = obj.find("metadata[@key='name']")
        key = title.get("value", "") if title is not None else ""
        if title is None or key not in wanted:
            continue
        found.add(key)
        piece = wanted[key]
        title.set("value", piece.name)
        for part in obj.iter("part"):
            for label in part.findall("metadata[@key='name']"):
                label.set("value", piece.name)
        at = list(obj).index(title) + 1
        for k, (name, value) in enumerate(piece.settings.items()):
            obj.insert(at + k, ET.Element("metadata", {"key": name, "value": value}))
    missing = sorted(set(wanted) - found)
    if missing:
        msg = f"{MODEL_SETTINGS} に物体が見つからない: {missing}"
        raise LookupError(msg)
    out: bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return out


def mark_changed(data: bytes, changed: Sequence[str]) -> bytes:
    """標準と違う設定の名前を書く（工程・材料・機械の順・`;` 区切り）。"""
    project = json.loads(data)
    project[CHANGED] = list(changed)
    return json.dumps(project, ensure_ascii=False, indent=4).encode("utf-8")


def configure(path: Path, pieces: Sequence[Piece], changed: Sequence[str]) -> None:
    """3MF の物体と標準との差を書き換える。ほかの中身はそのまま書き戻す。"""
    with zipfile.ZipFile(path) as z:
        entries = [(i, z.read(i.filename)) for i in z.infolist()]
    names = {i.filename for i, _ in entries}
    for wanted in (MODEL_SETTINGS, PROJECT_SETTINGS):
        if wanted not in names:
            msg = f"{path} に {wanted} が無い"
            raise LookupError(msg)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in entries:
            if info.filename == MODEL_SETTINGS:
                z.writestr(info, configure_objects(data, pieces))
            elif info.filename == PROJECT_SETTINGS:
                z.writestr(info, mark_changed(data, changed))
            else:
                z.writestr(info, data)
