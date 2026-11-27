"""
Frequency_map.py  (revised)

Frequency map of the research gap (Fig. 1). One row per item, frequency on the
bottom axis, harmonic order on the top axis (60 Hz unless Input_parameters says otherwise).

Rows and sources
    Inverters      large (>= 100 kVA): 3 kHz and multiples 6, 9 kHz       [3] Chicco 2015, [4] Varatharajan 2014,
                                                                           [11] Yaghoobi 2020, [20] Unger 2005
                   small: 10 to 25 kHz (10, 16, 25 kHz in [4];
                   16-17 kHz in [11]; 15-20 kHz single-phase, CIGRE C4/C6.29)
    Data centres   UPS switching at 4, 5.5 (5.4/5.6) and 6 kHz,            [8] Sutaria 2022
                   multiples 8, 11, 12 kHz; cooling chopper at 6 kHz        [9] Raic Raguz 2022
                   (broadband 60-70 and 120-140 kHz lies off the axis, noted with an arrow)
    C57.110        Annex C illustrated up to the 25th order (Fig. C.2, after Elmoudi et al.)
    IEEE 1547      per-order limits for h < 50, then the 5 % TRD only (TRD includes all frequencies)
    IEEE 519       per-order limits up to h = 50, no limit above by default
                   (TDD covers h <= 50; higher orders "may be included when necessary")
    IEC 61000-2-2  informative compatibility levels 2-9 kHz (optional row, show_iec=True)
    This paper     Dowell diffusion up to 20 kHz; first winding (duct) resonance 19-27 kHz (Section III)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

try:
    from Input_parameters import Input_parameters_class
    F_FUND = Input_parameters_class().f
except ImportError:
    F_FUND = 60.0

FIG_DIR = Path(__file__).resolve().parent / "Figures"

X = 13
plt.rcParams.update({"font.size": X, "font.family": ["Calibri"], "axes.labelsize": X,
                     "xtick.labelsize": X, "ytick.labelsize": X, "legend.fontsize": X,
                     "hatch.linewidth": 0.8})


def plot_frequency_map(
        f_max_kHz=25.0,                          # [kHz] right end of the x axis (shows where sources go past the study)
        h_per_order_519=50,                      # [-] IEEE 519 Table 2: 35 <= h <= 50
        h_per_order_1547=49,                     # [-] IEEE 1547 Table 26: 35 <= h < 50
        h_annexC=25,                             # [-] last order in C57.110 Fig. C.2
        large_inv_kHz=(3.0, 6.0, 9.0),           # [kHz] large inverters: switching frequency and multiples
        small_inv_kHz=(10.0, 25.0),              # [kHz] small inverters
        dc_main_kHz=(4.0, 5.5, 6.0),             # [kHz] data-centre UPS / cooling switching frequencies
        dc_mult_kHz=(8.0, 11.0, 12.0),           # [kHz] their multiples
        study_kHz=20.0,                          # [kHz] upper end of this study
        resonance_kHz=(19.0, 27.0),              # [kHz] HV duct resonance estimate (Section III)
        show_iec=False,                          # add IEC 61000-2-2 informative compatibility row (2-9 kHz)
        bar_height=0.6,
        line_width_kHz=0.25,
        figsize=(6.4, 4.8 * 0.62),
        color_limit="grey",
        color_total="orange",
        color_annexC="green",
        color_source="red",
        color_study="blue",
        color_iec="mediumpurple",
        dpi=600,
        fname="frequency_map",
        figures_dir=FIG_DIR):

    f519 = h_per_order_519 * F_FUND / 1e3
    f1547 = h_per_order_1547 * F_FUND / 1e3
    f25 = h_annexC * F_FUND / 1e3

    rows = ["Inverters", "Data centres", "C57.110", "IEEE 1547", "IEEE 519"]
    if show_iec:
        rows.append("IEC 61000-2-2")
    rows.append("This paper")
    y = {name: len(rows) - 1 - i for i, name in enumerate(rows)}
    h, w = bar_height, line_width_kHz

    fig, ax = plt.subplots(figsize=figsize, constrained_layout=True)

    def line(row, f, alpha=1.0):
        ax.barh(y[row], w, height=h, left=f - w / 2, color=color_source, alpha=alpha, lw=0, zorder=2)

    # Sources
    for f in large_inv_kHz:
        line("Inverters", f)
    ax.barh(y["Inverters"], small_inv_kHz[1] - small_inv_kHz[0], height=h, left=small_inv_kHz[0],
            color=color_source, lw=0, zorder=2)
    for f in dc_main_kHz:
        line("Data centres", f)
    for f in dc_mult_kHz:
        line("Data centres", f, alpha=0.4)
    ax.annotate("to 140 kHz", xy=(f_max_kHz, y["Data centres"]), xytext=(f_max_kHz - 6, y["Data centres"]),
                va="center", fontsize=X - 2, color=color_source,
                arrowprops=dict(arrowstyle="->", color=color_source, lw=1.2))

    # Standards
    ax.barh(y["C57.110"], f25, height=h, left=0, color=color_annexC, lw=0, zorder=2)
    ax.barh(y["IEEE 1547"], f1547, height=h, left=0, color=color_limit, lw=0, zorder=2)
    ax.barh(y["IEEE 1547"], f_max_kHz - f1547, height=h, left=f1547, color=color_total, lw=0, zorder=2)
    ax.barh(y["IEEE 519"], f519, height=h, left=0, color=color_limit, lw=0, zorder=2)
    ax.barh(y["IEEE 519"], f_max_kHz - f519, height=h, left=f519, facecolor="white",
            edgecolor=color_limit, hatch="////", lw=0.8, zorder=2)
    if show_iec:
        ax.barh(y["IEC 61000-2-2"], 7.0, height=h, left=2.0, color=color_iec, lw=0, zorder=2)

    # This paper and the resonance band
    ax.barh(y["This paper"], study_kHz, height=h, left=0, color=color_study, lw=0, zorder=2)
    ax.barh(y["This paper"], resonance_kHz[1] - resonance_kHz[0], height=h, left=resonance_kHz[0],
            facecolor="none", edgecolor="black", hatch="xxx", lw=0.8, zorder=3)

    ax.axvline(f519, color="black", linestyle="--", linewidth=1.25, zorder=3)

    ax.set_yticks([y[r] for r in rows])
    ax.set_yticklabels(rows)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlim(0, f_max_kHz)
    ax.set_xlabel("Frequency [kHz]")
    top = ax.secondary_xaxis("top", functions=(lambda x: x * 1e3 / F_FUND, lambda o: o * F_FUND / 1e3))
    top.set_xlabel("Harmonic order $h$")

    handles = [Patch(color=color_source, label="Emission"),
               Patch(color=color_source, alpha=0.4, label="Multiples"),
               Patch(color=color_annexC, label="Annex C illustrated"),
               Patch(color=color_limit, label="Per-order limits"),
               Patch(color=color_total, label="5 % total only"),
               Patch(facecolor="white", edgecolor=color_limit, hatch="////", label="No limit by default"),
               Patch(color=color_study, label="Dowell diffusion"),
               Patch(facecolor="white", edgecolor="black", hatch="xxx", label="First resonance")]
    if show_iec:
        handles.insert(6, Patch(color=color_iec, label="IEC compatibility"))
    ax.legend(handles=handles, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.3),
              frameon=True, fontsize=X , handlelength=1.0, handleheight=0.5/2,
              handletextpad=0.5/2, columnspacing=0.75/2, borderpad=0.5/2, labelspacing=0.25/2)

    Path(figures_dir).mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(Path(figures_dir) / f"{fname}.{ext}", dpi=dpi, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


if __name__ == "__main__":
    plot_frequency_map()