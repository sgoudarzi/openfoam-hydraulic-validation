#!/usr/bin/env python3
"""
plot_freesurface.py  (v2)

Plot the free-surface profile from sample-line data (postProcessing/sampleFreeSurface/30/)
against the WES analytic spillway geometry.

Run AFTER: postProcess -func sampleFreeSurface -time 30
"""
import numpy as np
import matplotlib.pyplot as plt
import os
import glob

OUTDIR     = './figures'
SAMPLE_DIR = './postProcessing/sampleFreeSurface/30'
Hd         = 1.0
P          = 4.0

os.makedirs(OUTDIR, exist_ok=True)


def wes_z(x):
    """WES standard ogee surface, z(x) for x in [0, 2.5*Hd]."""
    return P - 0.5 * Hd * (x / Hd) ** 1.85


# Reproduce the same x stations the sampler used
xs_planned = np.linspace(-3.0, 5.0, 60)

fs_x = []
fs_z = []

for i, x in enumerate(xs_planned):
    fname = os.path.join(SAMPLE_DIR, f'line_{i:03d}_alpha.water.xy')
    if not os.path.exists(fname):
        # Try alternate naming
        candidates = sorted(glob.glob(os.path.join(SAMPLE_DIR, f'line_{i:03d}*.xy')))
        if candidates:
            fname = candidates[0]
        else:
            continue

    data = np.loadtxt(fname)
    if data.ndim != 2 or len(data) < 2:
        continue

    z = data[:, 0]
    a = data[:, 1]

    # Find alpha = 0.5 crossing — first one from below (the actual free surface,
    # not any spurious upper crossing in the air region)
    z_fs = None
    for j in range(len(a) - 1):
        if (a[j] - 0.5) * (a[j + 1] - 0.5) < 0:
            z_fs = z[j] + (z[j + 1] - z[j]) * (0.5 - a[j]) / (a[j + 1] - a[j])
            break

    if z_fs is not None:
        fs_x.append(x)
        fs_z.append(z_fs)

fs_x = np.array(fs_x)
fs_z = np.array(fs_z)

print(f'Free-surface points found: {len(fs_x)}')
if len(fs_x) > 0:
    print(f'  x range: [{fs_x.min():.2f}, {fs_x.max():.2f}]')
    print(f'  z range: [{fs_z.min():.3f}, {fs_z.max():.3f}]')


# ---------------- Plot ----------------
fig, ax = plt.subplots(figsize=(10, 5))

# Concrete spillway polygon: outline = upstream face, WES curve, tangent to toe, floor back to start
xs_wes = np.linspace(0.0, 2.5 * Hd, 200)
zs_wes = wes_z(xs_wes)

x_end = 2.5 * Hd
z_end = wes_z(x_end)
slope = -0.5 * 1.85 * (x_end / Hd) ** 0.85 / Hd
x_toe = x_end - z_end / slope

# Polygon vertices going CCW: start at base of upstream face
poly_x = np.concatenate([[0], [0], xs_wes, [x_toe]])
poly_z = np.concatenate([[0], [P], zs_wes, [0]])

ax.fill(poly_x, poly_z, color='0.85', edgecolor='0.4', linewidth=0.8,
        label='Spillway (WES profile)', zorder=1)

# Floor (downstream of toe and upstream of upstream face)
ax.plot([-3, 0], [0, 0], color='0.4', linewidth=0.8, zorder=0)
ax.plot([x_toe, 5], [0, 0], color='0.4', linewidth=0.8, zorder=0)

# Simulated free surface
if len(fs_x) > 0:
    ax.plot(fs_x, fs_z, color='C0', linewidth=2.0,
            label='Simulated free surface (alpha = 0.5)',
            zorder=3, marker='o', markersize=3.5)

# Design water level
ax.axhline(y=P + Hd, color='C1', linestyle='--', linewidth=1.2,
           label=f'Design water level z = P + H_d = {P + Hd:.1f} m', zorder=2)

# Crest reference line (subtle)
ax.axhline(y=P, color='0.5', linestyle=':', linewidth=0.6, zorder=0)
ax.text(-2.8, P + 0.1, f'Crest z = {P:.1f} m', fontsize=9, color='0.4')

ax.set_xlabel('x [m]')
ax.set_ylabel('z [m]')
ax.set_xlim(-3, 5)
ax.set_ylim(0, 6)
ax.set_aspect('equal')
ax.grid(True, alpha=0.3, zorder=0)
ax.legend(loc='upper right', fontsize=9, framealpha=0.95)
ax.set_title('Free-surface profile: simulation vs WES geometry')

plt.tight_layout()
plt.savefig(os.path.join(OUTDIR, 'fig3_freesurface.png'), dpi=200, bbox_inches='tight')
plt.savefig(os.path.join(OUTDIR, 'fig3_freesurface.pdf'),               bbox_inches='tight')
print(f'Wrote {OUTDIR}/fig3_freesurface.png and .pdf')
