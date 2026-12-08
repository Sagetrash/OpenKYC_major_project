"""Generates fig_calibration.png (Figure 4.2). Run: uv run --with matplotlib python gen_calibration.py
Knots mirror backend/src/backend/services/decision_service.py and the default thresholds in core/config.py."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 12})
PANELS = [
    ("Face Similarity (SFace 128-d)", [(0.0, 0), (0.30, 60), (0.45, 100)], (-0.15, 0.65), "face"),
    ("Speaker Similarity (ECAPA-TDNN 192-d)", [(0.30, 0), (0.65, 60), (0.85, 100)], (0.14, 1.0), "voice"),
]
fig, axs = plt.subplots(1, 2, figsize=(9.1, 3.95), dpi=200, sharey=True)
for ax, (title, k, xl, name) in zip(axs, PANELS):
    tau = k[1][0]
    ax.plot([xl[0]] + [p[0] for p in k] + [xl[1]], [0] + [p[1] for p in k] + [100], color="#3b4fb8", lw=2.2)
    ax.axvline(tau, ls="--", color="#555", lw=1)
    ax.axhline(60, ls="--", color="#555", lw=1)
    ax.scatter([p[0] for p in k], [p[1] for p in k], color="#222", zorder=5, s=40)
    ax.annotate(f"({k[0][0]:.2f}, 0)", k[0], xytext=(8, 8), textcoords="offset points", fontsize=10)
    ax.annotate(rf"$(\tau_{{{name}}} = {tau:.2f}$, 60)", (tau, 60), xytext=(10, -16), textcoords="offset points", fontsize=11)
    ax.annotate(f"({k[2][0]:.2f}, 100)", k[2], xytext=(-35, -18), textcoords="offset points", fontsize=10)
    ax.set_xlim(*xl)
    ax.set_ylim(-6, 110)
    ax.grid(ls=":", color="#ccc")
    ax.set_title(title, fontweight="bold")
    ax.set_xlabel("Raw cosine similarity")
axs[0].set_ylabel("Calibrated score (0–100)")
fig.tight_layout()
fig.savefig("fig_calibration.png", facecolor="white")
