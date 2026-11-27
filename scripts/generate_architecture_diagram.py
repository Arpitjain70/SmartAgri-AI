"""Generate clean System Architecture diagram for IEEE paper and presentation."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figures" / "system_architecture.png"
OUT.parent.mkdir(parents=True, exist_ok=True)


def draw_box(ax, x, y, w, h, title, body, fc="#e9f5ec", ec="#1b4332", title_color="#1b4332"):
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.02", facecolor=fc, edgecolor=ec, lw=1.6)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=title_color)
    ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center", fontsize=8, color="#212529")


def main():
    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=240)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    draw_box(ax, 0.04, 0.76, 0.42, 0.17, "1. Farmer & Sensor Inputs", "Location, Soil (N,P,K,pH,Moisture),\nWeather, Crop Stage, Irrigation Method", fc="#f8f9fa", ec="#495057")
    draw_box(ax, 0.54, 0.76, 0.42, 0.17, "NASA POWER AG Telemetry", "Live / Cached Daily T2M, RH2M, WS2M,\nSolar Radiation & Precipitation", fc="#e7f3ff", ec="#1d3557", title_color="#1d3557")

    draw_box(ax, 0.22, 0.52, 0.56, 0.14, "2. Pydantic Validation & Provenance Layer", "Unit Checks • Range Bounds • Missing-Input Routing • Provenance Tags", fc="#d8f3dc", ec="#2d6a4f")

    draw_box(ax, 0.04, 0.24, 0.42, 0.19, "3A. Crop Recommendation (ML)", "Random Forest (22 Crops, 7 Features)\nSHAP TreeExplainer + Mahalanobis OOD", fc="#edf6f9", ec="#006d77", title_color="#006d77")
    draw_box(ax, 0.54, 0.24, 0.42, 0.19, "3B. Irrigation DSS (FAO-56 + FIS)", "Penman-Monteith ET0 × Kc -> ETc\nUSDA-SCS Rain + 27-Rule Mamdani FIS", fc="#fff3e6", ec="#bc6c25", title_color="#bc6c25")

    draw_box(ax, 0.14, 0.03, 0.72, 0.13, "4. React Web Platform, SQLite Audit DB & ReportLab PDF", "Separate Provenance Panels • Research Evaluation Dashboard • A4 Advisory PDF", fc="#1b4332", ec="#1b4332", title_color="#ffffff")
    # Re-draw bottom body text in light mint
    for txt in ax.texts[-1:]:
        txt.set_color("#d8f3dc")

    arrow_kw = dict(arrowstyle="-|>", lw=1.5, color="#343a40", mutation_scale=13)
    ax.annotate("", xy=(0.35, 0.66), xytext=(0.25, 0.76), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.65, 0.66), xytext=(0.75, 0.76), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.25, 0.43), xytext=(0.38, 0.52), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.75, 0.43), xytext=(0.62, 0.52), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.35, 0.16), xytext=(0.25, 0.24), arrowprops=arrow_kw)
    ax.annotate("", xy=(0.65, 0.16), xytext=(0.75, 0.24), arrowprops=arrow_kw)

    fig.tight_layout()
    fig.savefig(OUT, bbox_inches="tight", dpi=240)
    plt.close(fig)
    print(f"[OK] Saved {OUT}")


if __name__ == "__main__":
    main()
