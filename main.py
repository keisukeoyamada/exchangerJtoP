import os
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

import img2pdf
from PyPDF2 import PdfReader

# Use the location of this script as the base directory
script_dir = Path(__file__).resolve().parent

jpg_root = script_dir / "jpg"
output_root = script_dir / "output"
processed_root = jpg_root / "processed"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def is_image(path):
    return path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS


def natural_key(path):
    """Compare digit runs as numbers, so that 2.jpg comes before 10.jpg."""
    key = []
    for token in re.findall(r"[0-9]+|[^0-9]", path.stem.lower()):
        if token.isdecimal():
            # Rank numbers where "0" sits, so symbols like "#" still come first
            key.append((ord("0"), int(token)))
        else:
            key.append((ord(token), 0))
    return key


def order_pages(images):
    """Preprocessing: decide the page order without renaming the originals."""
    keys = {tuple(natural_key(p)) for p in images}
    if len(keys) == len(images):
        return sorted(images, key=natural_key)

    # e.g. 0001.jpg and 001.jpg are both "1", so numeric order would interleave
    # two series. Split them by digit width and put the smaller one (usually
    # the cover pages) first. This is a heuristic, hence the warning.
    print("  注意: 番号が重複しています。少数派の桁数を表紙とみなし先頭に置きます（要目視確認）")

    def digit_width(path):
        return max((len(run) for run in re.findall(r"[0-9]+", path.stem)), default=0)

    series_size = Counter(digit_width(p) for p in images)
    return sorted(
        images,
        key=lambda p: (series_size[digit_width(p)], digit_width(p), natural_key(p), p.name),
    )


def convert_folder(subdir):
    """Merge all images in a folder into one PDF and return the page count."""
    images = order_pages([p for p in subdir.iterdir() if is_image(p)])
    if not images:
        raise ValueError("直下に画像がありません")

    nested_count = sum(is_image(p) for p in subdir.rglob("*")) - len(images)
    if nested_count:
        print(f"  注意: サブフォルダ内の画像{nested_count}枚は対象外です")

    destination = processed_root / subdir.name
    if destination.exists():
        raise FileExistsError(f"processed に同名フォルダがあります: {subdir.name}")

    # Write to a temporary name so a failure never leaves a broken PDF behind
    output_pdf = output_root / f"{subdir.name}.pdf"
    temp_pdf = output_root / f"{subdir.name}.pdf.tmp"
    try:
        with open(temp_pdf, "wb") as file:
            img2pdf.convert([str(p) for p in images], outputstream=file)

        # Every image must have become exactly one page
        page_count = len(PdfReader(str(temp_pdf)).pages)
        if page_count != len(images):
            raise RuntimeError(f"ページ数不一致: 画像{len(images)}枚 / PDF {page_count}ページ")
        os.replace(temp_pdf, output_pdf)
    finally:
        temp_pdf.unlink(missing_ok=True)

    shutil.move(str(subdir), str(destination))
    return page_count


def main():
    output_root.mkdir(exist_ok=True)
    processed_root.mkdir(parents=True, exist_ok=True)

    failed = []
    for subdir in sorted(jpg_root.iterdir()):
        if not subdir.is_dir() or subdir.name == "processed":
            continue
        print(subdir.name)
        try:
            print(f"  OK: {convert_folder(subdir)}ページ")
        except Exception as error:
            # Keep the failed folder in jpg/ and continue with the next one
            print(f"  失敗: {error}")
            failed.append(subdir.name)

    print(f"変換終了（失敗 {len(failed)}件）")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
