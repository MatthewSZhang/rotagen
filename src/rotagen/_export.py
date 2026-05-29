import urllib.request
import zipfile
import pandas as pd
from pathlib import Path
from matplotlib import font_manager
import seaborn as sns
import matplotlib.pyplot as plt

def _use_font_from_url(url, font_file, font_size):

    font_dir = Path(".fonts")
    font_dir.mkdir(exist_ok=True)
    font_path = font_dir / font_file

    if not font_path.exists():
        zip_path = font_dir / "font.zip"
        urllib.request.urlretrieve(url, zip_path)

        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(font_dir)

    font_manager.fontManager.addfont(str(font_path))
    name = font_manager.FontProperties(fname=str(font_path)).get_name()

    sns.set_theme(
        rc={
            "font.family": "monospace",
            "font.monospace": [name],
            "font.size": font_size,
        }
    )


def export(
    df_rota,
    filename,
    start_date=None,
    end_date=None,
    font_url=None,
    font_file=None,
    font_size=8,
    height_scale=1.5,
    col_widths=None,
):
    if font_url and font_file:
        _use_font_from_url(font_url, font_file, font_size)
    else:
        _use_font_from_url(
            "https://github.com/subframe7536/maple-font/"
            "releases/download/v7.9/MapleMono-NF-CN-unhinted.zip",
            "MapleMono-NF-CN-ExtraLight.ttf",
            font_size,
        )
    if start_date:
        df_rota = df_rota[df_rota["日期"] >= pd.to_datetime(start_date)]
    if end_date:
        df_rota = df_rota[df_rota["日期"] <= pd.to_datetime(end_date)]

    df_rota["日期"] = df_rota["日期"].dt.strftime("%m-%d")

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.axis("off")

    table = ax.table(
        cellText=df_rota.values,
        colLabels=df_rota.columns,
        loc="center",
        cellLoc="center",
        colWidths=col_widths,
    )
    table.scale(1, height_scale)

    plt.savefig(filename, bbox_inches="tight")
    plt.show()