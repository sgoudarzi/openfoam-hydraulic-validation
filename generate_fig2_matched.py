#!/usr/bin/env pvpython
"""
generate_fig2_matched.py

Regenerates fig2_field.png with the SAME camera and viewport as fig1_mesh.png,
so the two figures align perfectly when stacked vertically in the summary
composite. Specifically:

    ViewSize             = [1600, 700]    (matches fig1)
    CameraParallelScale  = 4.5            (matches fig1)
    Camera position      = [2.5, 10, 4]   (matches fig1)
    Camera focal point   = [2.5, 0.05, 4] (matches fig1)

Also uses the working Cool to Warm preset, slice at y=0.05, free-surface
contour, and sparse velocity arrows.

Output: figures/fig2_field.png  (1600 x 700)

Run:
    pvpython generate_fig2_matched.py
"""

import os
from paraview.simple import (
    OpenFOAMReader, Show, Hide, Render, GetActiveViewOrCreate,
    SaveScreenshot, ColorBy, GetColorTransferFunction, GetScalarBar,
    Contour, Glyph, Slice,
)

OUTDIR = './figures'
os.makedirs(OUTDIR, exist_ok=True)

# ---------- 1. Open case ----------
if not os.path.exists('./spillway.foam'):
    open('./spillway.foam', 'w').close()

case = OpenFOAMReader(FileName='./spillway.foam')
case.UpdatePipelineInformation()
times = case.TimestepValues
t_final = times[-1]
print(f'Rendering at t = {t_final}')

# ---------- 2. Slice at y = 0.05 ----------
slc = Slice(Input=case)
slc.SliceType = 'Plane'
slc.SliceType.Origin = [2.5, 0.05, 4.0]
slc.SliceType.Normal = [0, 1, 0]
slc.UpdatePipeline(t_final)

# ---------- 3. View — MATCHED to fig1 exactly ----------
view = GetActiveViewOrCreate('RenderView')
view.ViewSize = [1600, 700]                    # same as fig1
view.Background = [1, 1, 1]
view.OrientationAxesVisibility = 0

view.CameraParallelProjection = 1
view.CameraPosition     = [2.5, 10.0, 4.0]    # same as fig1
view.CameraFocalPoint   = [2.5, 0.05, 4.0]    # same as fig1
view.CameraViewUp       = [0, 0, 1]
view.CameraParallelScale = 4.5                 # same as fig1

# ---------- 4. Show slice colored by alpha.water ----------
rep = Show(slc, view)
rep.Representation = 'Surface'
ColorBy(rep, ('CELLS', 'alpha.water'))

lut = GetColorTransferFunction('alpha.water')
lut.ApplyPreset('Cool to Warm', True)
lut.RescaleTransferFunction(0.0, 1.0)
lut.AutomaticRescaleRangeMode = 'Never'

# Scalar bar — placed inside the figure to avoid expanding viewport
sb = GetScalarBar(lut, view)
sb.Title = 'alpha.water'
sb.ComponentTitle = ''
sb.WindowLocation = 'Any Location'
sb.Position = [0.78, 0.30]
sb.ScalarBarLength = 0.4
sb.ScalarBarThickness = 16
sb.LabelFontSize = 14
sb.TitleFontSize = 14
sb.TitleColor = [0, 0, 0]
sb.LabelColor = [0, 0, 0]
sb.Visibility = 1

# ---------- 5. Free-surface contour (alpha = 0.5, black) ----------
contour = Contour(Input=slc)
contour.ContourBy = ['POINTS', 'alpha.water']
contour.Isosurfaces = [0.5]
contour.UpdatePipeline(t_final)

crep = Show(contour, view)
crep.Representation = 'Surface'
ColorBy(crep, None)
crep.AmbientColor = [0, 0, 0]
crep.DiffuseColor = [0, 0, 0]
crep.LineWidth = 3.0

# ---------- 6. Velocity glyphs (sparse, dark gray) ----------
glyph = Glyph(Input=slc, GlyphType='Arrow')
glyph.OrientationArray = ['POINTS', 'U']
glyph.ScaleArray       = ['POINTS', 'U']
glyph.ScaleFactor      = 0.10
glyph.GlyphMode        = 'Every Nth Point'
glyph.Stride           = 60
glyph.UpdatePipeline(t_final)

grep_v = Show(glyph, view)
grep_v.Representation = 'Surface'
ColorBy(grep_v, None)
grep_v.AmbientColor = [0.30, 0.30, 0.30]
grep_v.DiffuseColor = [0.30, 0.30, 0.30]

# ---------- 7. Render and save ----------
Render()
out = os.path.join(OUTDIR, 'fig2_field.png')
SaveScreenshot(out, view, ImageResolution=[1600, 700], TransparentBackground=False)
print(f'Wrote {out}')
print('Image dimensions: 1600 x 700 (matched to fig1)')
