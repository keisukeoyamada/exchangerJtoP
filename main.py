# https://kimamani89.com/2019/05/06/post-475/
import datetime
import glob
import os
from pathlib import Path
import re
import shutil


import img2pdf
import PyPDF2
from PIL import Image

# このスクリプトの場所を基点にする
script_dir = Path(__file__).parent

jpg_root = script_dir / "jpg"
pdf_root = script_dir / "pdf"
output_root = script_dir / "output"
processed_root = jpg_root / "processed"

# 必要なフォルダがなければ作成
os.makedirs(pdf_root, exist_ok=True)
os.makedirs(output_root, exist_ok=True)
os.makedirs(processed_root, exist_ok=True)

# 画像を読み込み、pdfファイルに変換
for subdir in jpg_root.iterdir():
    # processedフォルダは処理対象外
    if not subdir.is_dir() or subdir.name == "processed":
        continue
    # サブフォルダごとにpdf保存先を作成
    pdf_path = pdf_root / subdir.name
    os.makedirs(pdf_path, exist_ok=True)

    for i in os.listdir(subdir):
        # 画像ファイルのみ処理
        if not i.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        img_path = subdir / i
        pdf_name = pdf_path / ("PDF_" + i + ".pdf")
        img = Image.open(img_path)
        cov_pdf = img2pdf.convert(str(img_path))
        with open(pdf_name, "wb") as file:
            file.write(cov_pdf)
        img.close()

    # 複数のpdfファイルを結合する
    merge = PyPDF2.PdfMerger()
    # Compare digit runs as numbers so that 2 comes before 10
    pdf_files = sorted(
        os.listdir(pdf_path),
        key=lambda name: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)],
    )
    for j in pdf_files:
        pdf_file_path = pdf_path / j
        if os.path.getsize(pdf_file_path) == 0:
            continue
        merge.append(pdf_file_path)

    # Stop before writing if any page was lost
    image_count = sum(i.lower().endswith((".jpg", ".jpeg", ".png")) for i in os.listdir(subdir))
    if len(merge.pages) != image_count:
        raise RuntimeError(f"{subdir.name}: 画像{image_count}枚 / PDF {len(merge.pages)}ページ")

    now = datetime.datetime.now()
    # output_pdf = output_root / f"{subdir.name}_output_{now.strftime('%Y%m%d_%H%M%S')}.pdf"
    output_pdf = output_root / f"{subdir.name}.pdf"
    merge.write(output_pdf)
    merge.close()

    # 結合素材となったpdfを削除
    for file in pdf_path.glob("PDF_*.pdf"):
        os.remove(file)

    # 処理済みサブフォルダを processed フォルダに移動
    # os.rename(subdir, processed_root / subdir.name)
    shutil.move(str(subdir), str(processed_root / subdir.name))


print("変換終了")
