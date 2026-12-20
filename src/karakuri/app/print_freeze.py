"""Bambu の標準のシステムプリセットを凍結し直す（task print:freeze）。"""

from karakuri.infra.bambu.freeze import freeze


def main() -> None:
    """書いたファイルを出す。"""
    for path in freeze():
        print(f"  {path.name}")


if __name__ == "__main__":
    main()
