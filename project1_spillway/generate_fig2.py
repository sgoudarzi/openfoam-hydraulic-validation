#!/usr/bin/env pvpython
"""
generate_fig2_v3.py

Two modes:
  * Default (no args)           : single fig2 at t = 30 s.
  * --animation                  : write 1 frame per timestep into frames/ for video.

Both use the same look as the working ParaView GUI render: Cool to Warm
colormap (blue=air, red=water), free-surface contour in black, sparse
velocity arrows, full-domain camera framing.

Run:
    pvpython generate_fig2_v3.py                # single figure
    pvpython generate_fig2_v3.py --animation    # all frames
"""

import os, sys
from paraview.simple import (
    OpenFOAMReader, Show, Hide, Render, ResetCamera, GetActiveViewOrCreate,
    SaveScreenshot, ColorBy, GetColorTransferFunction, GetScalarBar,
    Contour, Glyph, Slice,
)

OUTDIR_FIG    = './figures'
OUTDIR_FRAMES = './frames'
ANIMATE = '--animation' in sys.argv

os.makedirs(OUTDIR_FIG, exist_ok=True)
if ANIMATE:
    os.makedirs(OUTDIR_FRAMES, exist_ok=True)

# ---------- 1. Open case ----------
if not os.path.exists('./spillway.foam'):
    open('./spillway.foam', 'w').close()

case = OpenFOAMReader(FileName='./spillway.foam')
case.UpdatePipelineInformation()
times = case.TimestepValues
print(f'{len(times)} timesteps from {times[0]} to {times[-1]}')

# ---------- 2. Build pipeline once ----------
slc = Slice(Input=case)
slc.SliceType = 'Plane'
slc.SliceType.Origin = [2.5, 0.05, 4.0]
slc.SliceType.Normal = [0, 1, 0]

contour = Contour(Input=slc)
contour.ContourBy = ['POINTS', 'alpha.water']
contour.Isosurfaces = [0.5]

glyph = Glyph(Input=slc, GlyphType='Arrow')
glyph.OrientationArray = ['POINTS', 'U']
glyph.ScaleArray       = ['POINTS', 'U']
glyph.ScaleFactor      = 0.10
glyph.GlyphMode        = 'Every Nth Point'
glyph.Stride           = 60

# ---------- 3. View ----------
view = GetActiveViewOrCreate('RenderView')
view.ViewSize = [1600, 900]
view.Background = [1, 1, 1]
view.OrientationAxesVisibility = 0

# Frame the full domain (x in [-5,10], z in [0,8])
view.CameraParallelProjection = 1
view.CameraPosition     = [2.5, 10.0, 4.0]
view.CameraFocalPoint   = [2.5, 0.0,  4.0]
view.CameraViewUp       = [0, 0, 1]
# half-height = 4.5; with 16:9 aspect, half-width = 8 -> covers x in [-5.5, 10.5]
ResetCamera()
view.CameraParallelScale = 5.5

# ---------- 4. Show slice colored by alpha.water ----------
rep = Show(slc, view)
rep.Representation = 'Surface'
ColorBy(rep, ('CELLS', 'alpha.water'))

lut = GetColorTransferFunction('alpha.water')
lut.ApplyPreset('Cool to Warm', True)
lut.RescaleTransferFunction(0.0, 1.0)
lut.AutomaticRescaleRangeMode = 'Never'

# Scalar bar
sb = GetScalarBar(lut, view)
sb.Title = 'alpha.water'
sb.ComponentTitle = ''
sb.WindowLocation = 'Any Location'
sb.Position = [0.88, 0.30]
sb.ScalarBarLength = 0.4
sb.ScalarBarThickness = 16
sb.LabelFontSize = 14
sb.TitleFontSize = 14
sb.TitleColor = [0, 0, 0]
sb.LabelColor = [0, 0, 0]
sb.Visibility = 1

# ---------- 5. Free-surface contour (black) ----------
crep = Show(contour, view)
crep.Representation = 'Surface'
ColorBy(crep, None)
crep.AmbientColor = [0, 0, 0]
crep.DiffuseColor = [0, 0, 0]
crep.LineWidth = 3.0

# ---------- 6. Velocity glyphs (gray) ----------
grep_v = Show(glyph, view)
grep_v.Representation = 'Surface'
ColorBy(grep_v, None)
grep_v.AmbientColor = [0.30, 0.30, 0.30]
grep_v.DiffuseColor = [0.30, 0.30, 0.30]

# ---------- 7. Render frames ----------
def render_at(t, outpath):
    """Update pipeline to time t, render, save to outpath."""
    case.UpdatePipeline(t)
    slc.UpdatePipeline(t)
    contour.UpdatePipeline(t)
    glyph.UpdatePipeline(t)
    view.ViewTime = t
    Render()
    SaveScreenshot(outpath, view, ImageResolution=[1600, 900],
                   TransparentBackground=False)

if ANIMATE:
    print(f'Writing {len(times)} frames to {OUTDIR_FRAMES}/...')
    for i, t in enumerate(times):
        outpath = os.path.join(OUTDIR_FRAMES, f'frame_{i:04d}.png')
        render_at(t, outpath)
        if (i + 1) % 10 == 0 or i == len(times) - 1:
            print(f'  frame {i+1}/{len(times)}  (t = {t:.2f} s)')
    print(f'\nDone. To make a video:')
    print(f'  ffmpeg -framerate 8 -i {OUTDIR_FRAMES}/frame_%04d.png \\')
    print(f'         -c:v libx264 -pix_fmt yuv420p \\')
    print(f'         -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" \\')
    print(f'         spillway_animation.mp4')
else:
    out = os.path.join(OUTDIR_FIG, 'fig2_field.png')
    render_at(times[-1], out)
    print(f'Wrote {out}')
