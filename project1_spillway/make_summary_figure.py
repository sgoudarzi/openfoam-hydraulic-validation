#!/usr/bin/env python3
"""
make_summary_figure.py  (v4)

Composites fig1_mesh.png, fig2_field.png, and fig3_freesurface.png into a
single presentation summary panel.

Key v4 change: auto-crops white borders from all three images BEFORE placing,
so each panel sits tight to its content. This fixes the issue where fig2's
scalar bar created extra whitespace and made it look misaligned.

Fig1 and Fig2 are mirrored horizontally to match Fig3 orientation.

Output: figures/summary.png (and .pdf)
"""
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from matplotlib.patches import FancyBboxPatch

OUTDIR = './figures'
os.makedirs(OUTDIR, exist_ok=True)


def crop_white(img, threshold=0.985, padding=2):
    """Crop near-white borders from an image array.

    Treats any pixel with all RGB channels > threshold as 'white' and
    trims off the surrounding white margin. Adds a small uniform padding
    so content does not touch the panel edges.
    """
    if img.ndim == 3:
        rgb = img[:, :, :3]
        non_white = np.any(rgb < threshold, axis=2)
    else:
        non_white = img < threshold

    rows = np.any(non_white, axis=1)
    cols = np.any(non_white, axis=0)
    if not rows.any() or not cols.any():
        return img

    rmin, rmax = np.where(rows)[0][[0, -1]]
    cmin, cmax = np.where(cols)[0][[0, -1]]

    rmin = max(rmin - padding, 0)
    rmax = min(rmax + padding, img.shape[0] - 1)
    cmin = max(cmin - padding, 0)
    cmax = min(cmax + padding, img.shape[1] - 1)
    return img[rmin:rmax + 1, cmin:cmax + 1]


# Load, crop white borders, then mirror fig1/fig2 horizontally
fig1 = (crop_white(mpimg.imread(os.path.join(OUTDIR, 'fig1_mesh.png'))))
fig2 = (crop_white(mpimg.imread(os.path.join(OUTDIR, 'fig2_field.png'))))
fig3 =          crop_white(mpimg.imread(os.path.join(OUTDIR, 'fig3_freesurface.png')))


def aspect(img):
    return img.shape[0] / img.shape[1]


ar1, ar2, ar3 = aspect(fig1), aspect(fig2), aspect(fig3)
print(f'Cropped sizes:  fig1={fig1.shape[1]}x{fig1.shape[0]}  '
      f'fig2={fig2.shape[1]}x{fig2.shape[0]}  '
      f'fig3={fig3.shape[1]}x{fig3.shape[0]}')
print(f'Aspect ratios:  fig1={ar1:.3f}  fig2={ar2:.3f}  fig3={ar3:.3f}')

# ---------- Layout (inches) ----------
fig_w        = 11.0
side_margin  = 0.5
plot_w       = fig_w - 2 * side_margin   # 10.0 inches — same for all panels

img_h1 = plot_w * ar1
img_h2 = plot_w * ar2
img_h3 = plot_w * ar3

title_h    = 0.8
caption_h  = 0.55
result_h   = 1.4
top_pad    = 0.20
bottom_pad = 0.20
panel_gap  = 0.30

fig_h = (
    top_pad + title_h + panel_gap +
    img_h1 + caption_h + panel_gap +
    img_h2 + caption_h + panel_gap +
    img_h3 + caption_h + panel_gap +
    result_h + bottom_pad
)
print(f'Output figure size: {fig_w} x {fig_h:.2f} inches')

fig = plt.figure(figsize=(fig_w, fig_h), facecolor='white')

def xn(x): return x / fig_w
def yn(y): return y / fig_h

x_left = side_margin

# ---------- Title ----------
y_top = fig_h - top_pad
y_bot_title = y_top - title_h
ax_title = fig.add_axes([xn(x_left), yn(y_bot_title), xn(plot_w), yn(title_h)])
ax_title.axis('off')
ax_title.text(0.5, 0.62, 'Project 1 — 2D Ogee Spillway Validation',
              ha='center', va='center', fontsize=20, fontweight='bold')
ax_title.text(0.5, 0.15,
              'OpenFOAM v2512  —  interFoam  —  k-ω SST RAS  —  USBR DSD Fig. 9-23',
              ha='center', va='center', fontsize=11, color='#555555')
y = y_bot_title - panel_gap


def add_panel(img, label, caption, y_top_panel):
    h = plot_w * aspect(img)
    y_img_bot = y_top_panel - h
    ax = fig.add_axes([xn(x_left), yn(y_img_bot), xn(plot_w), yn(h)])
    ax.imshow(img)
    ax.axis('off')
    ax.text(0.0, 1.01, label,
            ha='left', va='bottom', fontsize=13, fontweight='bold',
            transform=ax.transAxes)
    y_cap_top = y_img_bot - 0.02
    y_cap_bot = y_cap_top - caption_h
    ax_cap = fig.add_axes([xn(x_left), yn(y_cap_bot), xn(plot_w), yn(caption_h)])
    ax_cap.axis('off')
    ax_cap.text(0.0, 1.0, caption,
                ha='left', va='top', fontsize=9.5, color='#444444',
                wrap=True, transform=ax_cap.transAxes)
    return y_cap_bot


cap1 = ('41,000 hex cells in 4 blocks. Vertical grading 1:5 toward walls. '
        'Max non-orthogonality 65°, max skewness 1.91, max aspect ratio 6.7.')
y = add_panel(fig1, '(a)  Computational mesh', cap1, y) - panel_gap

cap2 = ('Red = water (alpha = 1), blue = air (alpha = 0). Free surface (alpha = 0.5 '
        'contour) visible at the spillway nappe and downstream tailwater. '
        'Velocity vectors show flow accelerating over the crest.')
y = add_panel(fig2, '(b)  alpha.water field at t = 30 s', cap2, y) - panel_gap

cap3 = ('alpha = 0.5 isoline extracted at 60 stations from x = -3 to x = 5. '
        'Reservoir surface at design head, drawdown over crest, nappe along WES '
        'profile, supercritical jet downstream at z = 0.25 m.')
y = add_panel(fig3, '(c)  Free-surface profile vs WES geometry', cap3, y) - panel_gap

y_bot_res = y - result_h
ax_res = fig.add_axes([xn(x_left), yn(y_bot_res), xn(plot_w), yn(result_h)])
ax_res.axis('off')
box = FancyBboxPatch(
    (0.0, 0.0), 1.0, 1.0,
    boxstyle="round,pad=0.012,rounding_size=0.015",
    transform=ax_res.transAxes,
    facecolor='#F4F4F2', edgecolor='#999999', linewidth=0.8,
)
ax_res.add_patch(box)
ax_res.text(0.5, 0.83, 'Validation result',
            ha='center', va='center', fontsize=12, fontweight='bold')
ax_res.text(0.5, 0.58,
            'C_d = 2.107   vs USBR target 2.180   →   error 3.35%   (PASS, < 5%)',
            ha='center', va='center', fontsize=11.5, color='#1f4f7a',
            fontweight='bold')
ax_res.text(0.5, 0.32,
            'Three meshes (32,800 / 41,000 / 41,000-graded)   →   '
            'C_d in [2.105, 2.112]   →   convergence within 0.4%',
            ha='center', va='center', fontsize=10, color='#444444')
ax_res.text(0.5, 0.10,
            'Custom codedFixedValue inlet: q-ramp (5 s) on U + prescribed alpha profile.   '
            'Wall y+ avg 775 (spillway), 3403 (floor) — see report.',
            ha='center', va='center', fontsize=9, color='#666666')

out_png = os.path.join(OUTDIR, 'summary.png')
out_pdf = os.path.join(OUTDIR, 'summary.pdf')
fig.savefig(out_png, dpi=180, facecolor='white')
fig.savefig(out_pdf,            facecolor='white')
print(f'Wrote {out_png}')
print(f'Wrote {out_pdf}')
