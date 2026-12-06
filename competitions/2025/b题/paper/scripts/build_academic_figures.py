from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from build_paper import font, make_figures


PROJECT = Path(__file__).resolve().parents[2]
SOURCE = PROJECT / "paper" / "figures"
OUTPUT = PROJECT / "paper" / "figures-academic"
RESULTS = PROJECT / "experiments" / "results"


def crop(
    source: str,
    output: str,
    top: int = 105,
    bottom: int = 20,
    side: int = 35,
    pad_bottom: int = 0,
) -> None:
    image = Image.open(SOURCE / source).convert("RGB")
    width, height = image.size
    cropped = image.crop((side, top, width - side, height - bottom))
    if pad_bottom:
        padded = Image.new("RGB", (cropped.width, cropped.height + pad_bottom), "white")
        padded.paste(cropped, (0, 0))
        cropped = padded
    cropped.save(OUTPUT / output, quality=96, dpi=(300, 300))


def academic_line_plot(
    output: str,
    x_values: list[float],
    series: list[tuple[str, list[float], str]],
    xlabel: str,
    ylabel: str,
    log_y: bool = False,
    x_decimals: int = 0,
) -> None:
    width, height = 1500, 760
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = 145, 70, 1440, 650
    transform = (lambda value: math.log10(max(value, 1e-12))) if log_y else (lambda value: value)
    all_y = [transform(value) for _, values, _ in series for value in values]
    ymin, ymax = min(all_y), max(all_y)
    pad = max((ymax - ymin) * 0.08, 1e-6)
    ymin, ymax = ymin - pad, ymax + pad
    xmin, xmax = min(x_values), max(x_values)
    for index in range(6):
        yy = bottom - (bottom - top) * index / 5
        value = ymin + (ymax - ymin) * index / 5
        label = f"{10 ** value:.1e}" if log_y else f"{value:.4f}"
        draw.line((left, yy, right, yy), fill="#D9DEE3", width=1)
        draw.text((25, yy - 12), label, font=font(18), fill="#30363B")
    for index in range(6):
        xx = left + (right - left) * index / 5
        value = xmin + (xmax - xmin) * index / 5
        draw.line((xx, top, xx, bottom), fill="#ECEFF1", width=1)
        draw.text((xx - 35, bottom + 12), f"{value:.{x_decimals}f}", font=font(18), fill="#30363B")
    draw.line((left, top, left, bottom), fill="black", width=2)
    draw.line((left, bottom, right, bottom), fill="black", width=2)
    for series_index, (label, values, color) in enumerate(series):
        points = []
        for x_value, raw_y in zip(x_values, values):
            xx = left + (x_value - xmin) / (xmax - xmin) * (right - left)
            yy = bottom - (transform(raw_y) - ymin) / (ymax - ymin) * (bottom - top)
            points.append((xx, yy))
        draw.line(points, fill=color, width=4)
        for xx, yy in points:
            draw.ellipse((xx - 5, yy - 5, xx + 5, yy + 5), fill=color)
        legend_x, legend_y = 1010, 90 + 36 * series_index
        draw.line((legend_x, legend_y + 10, legend_x + 55, legend_y + 10), fill=color, width=4)
        draw.text((legend_x + 67, legend_y), label, font=font(19), fill="#202428")
    draw.text(((left + right) // 2 - 85, 705), xlabel, font=font(20), fill="#202428")
    draw.text((20, 25), ylabel, font=font(20), fill="#202428")
    image.save(OUTPUT / output, quality=96, dpi=(300, 300))


def make_diagnostic_figures() -> None:
    result = json.loads((RESULTS / "EXP008-si-convergence.json").read_text(encoding="utf-8"))
    traces = []
    max_length = max(len(run["trace"]) for run in result["multistart"])
    x_values = list(range(1, max_length + 1))
    colors = ["#1F5A91", "#B43C45", "#3E7B5B"]
    for run, color in zip(result["multistart"], colors):
        values = [float(item["search_loss"]) for item in run["trace"]]
        values.extend([values[-1]] * (max_length - len(values)))
        traces.append((f"随机种子 {run['seed']}", values, color))
    academic_line_plot("fig6-si-solver-traces.png", x_values, traces, "迭代次数", "全频段均方误差", log_y=True)

    profile = result["conditional_thickness_profile"]
    profile_x = [float(item["thickness_um"]) for item in profile]
    profile_y = [float(item["mean_squared_residual"]) for item in profile]
    academic_line_plot(
        "fig7-si-thickness-profile.png",
        profile_x,
        [("条件厚度剖面", profile_y, "#1F5A91")],
        "厚度 / μm",
        "均方残差",
        log_y=False,
        x_decimals=3,
    )

    bands = [(450, 1000), (1000, 1500), (1500, 2000), (2000, 2500), (2500, 3000), (3000, 3500), (3500, 4000.1)]
    rows: list[dict[str, str]] = []
    with (RESULTS / "EXP008-si-convergence-predictions.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    centers = [(low + high) / 2 for low, high in bands]
    residual_series = []
    labels = {"constant_airy": "常折射率 Airy", "drude_double": "双 Drude 双光束", "drude_airy": "双 Drude-Air y"}
    for model, color in zip(("constant_airy", "drude_double", "drude_airy"), colors):
        values = []
        selected = [row for row in rows if row["model"] == model]
        for low, high in bands:
            residuals = [
                float(row["observed_reflectance"]) - float(row["fitted_reflectance"])
                for row in selected
                if low <= float(row["wavenumber_cm1"]) < high
            ]
            values.append(math.sqrt(sum(value * value for value in residuals) / len(residuals)))
        residual_series.append((labels[model].replace("Air y", "Airy"), values, color))
    academic_line_plot("fig8-si-band-rmse.png", centers, residual_series, "波段中心 / cm^-1", "分波段 RMSE", log_y=True)


def main() -> None:
    make_figures()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    # The source canvases place the lower x-axis labels at the very edge.  Keep
    # the full lower edge and add paper-white padding so LaTeX captions do not
    # collide with or visually clip the tick labels.
    crop("fig1-spectra.png", "fig1-raw-spectra.png", bottom=0, pad_bottom=55)
    crop("fig2-fits.png", "fig2-main-fits.png", bottom=0, pad_bottom=55)
    crop("fig6-si-convergence.png", "fig3-si-convergence.png", bottom=15)
    crop("fig5-extrema-triangulation.png", "fig4-extrema-check.png", bottom=25)
    crop("fig3-sensitivity.png", "fig5-sensitivity.png", bottom=25)
    make_diagnostic_figures()
    print(OUTPUT)


if __name__ == "__main__":
    main()
