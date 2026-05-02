#!/usr/bin/env python3
"""
generate_sampleFreeSurface.py

Writes system/sampleFreeSurface — a 60-line vertical sampling dictionary
that we use to extract the free-surface profile after the run.

Run with:
    python3 generate_sampleFreeSurface.py
"""
import numpy as np
import os

xs = np.linspace(-3.0, 5.0, 60)

lines = [
    'type            sets;',
    'libs            (sampling);',
    '',
    'writeControl    onEnd;',
    'interpolationScheme cellPointFace;',
    'setFormat       raw;',
    'fields          ( alpha.water );',
    '',
    'sets',
    '(',
]

for i, x in enumerate(xs):
    lines.append(f'    line_{i:03d}')
    lines.append('    {')
    lines.append('        type        uniform;')
    lines.append('        axis        z;')
    lines.append(f'        start       ({x:.4f} 0.05 0.001);')
    lines.append(f'        end         ({x:.4f} 0.05 7.999);')
    lines.append('        nPoints     400;')
    lines.append('    }')

lines.append(');')

os.makedirs('system', exist_ok=True)
with open('system/sampleFreeSurface', 'w') as f:
    f.write('\n'.join(lines) + '\n')

print(f'Wrote system/sampleFreeSurface ({len(xs)} sampling lines from x={xs[0]} to x={xs[-1]})')
