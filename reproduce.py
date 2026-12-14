from pathlib import Path
import csv
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
BLUE, GOLD, TEAL, INK = "#21559a", "#b75519", "#00816d", "#142e48"


def canvas(*args, **kwargs):
    plt.rcParams.update(
        {
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.titlepad": 12,
            "axes.labelpad": 6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.edgecolor": "#9cacba",
            "axes.labelcolor": INK,
            "axes.axisbelow": True,
            "axes.grid": True,
            "grid.color": "#e6edf2",
            "text.color": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "legend.fontsize": 10,
            "legend.frameon": False,
            "lines.linewidth": 2.2,
            "lines.markersize": 5,
            "xtick.direction": "out",
            "ytick.direction": "out",
        }
    )
    return plt.subplots(*args, **kwargs, layout="constrained")


def save(fig, name):
    (ROOT / "figures").mkdir(exist_ok=True)
    fig.savefig(
        ROOT / "figures" / (name + ".png"),
        dpi=170,
        facecolor="white",
        bbox_inches="tight",
        pad_inches=0.16,
    )
    plt.close(fig)


def table(name, header, rows):
    (ROOT / "results").mkdir(exist_ok=True)
    with (ROOT / "results" / (name + ".csv")).open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header.split(","))
        writer.writerows(rows)


from optics import Relay, select_peak
from positioning import Arm


def simulation():
    arm = Arm()
    relay = Relay()
    rng = np.random.default_rng(126)
    scan = np.linspace(-2, 2, 81)
    x = np.arange(80.0, 181.0, 2.0)
    height = 1.15 * np.sin((x - 80) / 13) + 0.25 * np.cos((x - 80) / 4.3)
    output = []
    for position, h in zip(x, height):
        # The target plane is at z=75+h. The ideal optical head sits 30 mm above it.
        scores = [relay.contrast(s - h, 0.13) for s in scan] + rng.normal(
            0, 0.0015, scan.size
        )
        selected = select_peak(scan, scores, min_span=0.02)
        if selected is None:
            raise RuntimeError("The simulation did not bracket a focus peak")
        angles = arm.inverse(position, 105 + selected)
        tip = arm.forward(*angles)
        output.append(
            [
                position,
                h,
                selected,
                tip[1] - 105 - h,
                relay.width(selected - h) * 1000,
                *np.degrees(angles),
            ]
        )
    return np.array(output)


def run():
    relay = Relay()
    z, rays = relay.corner_rays()
    offsets = np.linspace(-2, 2, 101)
    width = np.array([relay.width(t) * 1000 for t in offsets])
    fig, (a, b) = canvas(1, 2, figsize=(11, 4), width_ratios=(1.15, 1))
    for j, col in enumerate((GOLD, GOLD, BLUE, BLUE)):
        a.plot(z, rays[:, j], color=col, ls=("-" if j % 2 else "--"), lw=1.8)
    for position in z[1:3]:
        a.plot([position, position], [-1.95, 1.95], color=INK, marker="|", lw=2)
    a.set(xlabel="Axial coordinate (mm)", ylabel="Ray height (mm)", ylim=(-2.2, 2.2))
    a.set_title("Marginal rays at focus", loc="left")
    b.plot(offsets, width, color=BLUE)
    b.scatter([0], [relay.width() * 1000], s=38, color=GOLD, zorder=3)
    b.set(xlabel="Object displacement (mm)", ylabel="Full geometric width (µm)")
    b.set_title("Defocus sensitivity", loc="left")
    save(fig, "relay")
    values = simulation()
    table(
        "virtual_scan",
        "x_mm,relief_mm,selected_mm,residual_mm,width_um,shoulder_deg,elbow_deg",
        [[f"{v:.6f}" for v in row] for row in values],
    )
    x, h, settings, errors, w = values[:, :5].T
    fig, (a, b) = canvas(2, 1, sharex=True, figsize=(9.6, 5.1), height_ratios=(1.6, 1))
    a.plot(x, h, color=BLUE, label="Surface relief")
    a.scatter(
        x,
        settings,
        facecolor="white",
        edgecolor=GOLD,
        zorder=3,
        label="Selected focus setting",
    )
    a.set_ylabel("Height (mm)")
    a.set_title("Simulated scan of a structured target", loc="left")
    a.legend(ncol=2, loc="upper right")
    a.set_ylim(-1.7, 2.25)
    b.plot(x, errors * 1e3, "o-", color=TEAL, ms=4, lw=1.3)
    b.axhline(0, color=INK, lw=0.8)
    b.set(xlabel="Lateral position (mm)", ylabel="Focus error (µm)")
    save(fig, "scan")
    print("RMS focus error (µm)", np.sqrt(np.mean(errors**2)) * 1e3)
    print("Maximum width (µm)", w.max())


if __name__ == "__main__":
    run()
