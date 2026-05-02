import numpy as np

P  = 4.0      # spillway height [m]
Hd = 1.0      # design head [m]
q  = 2.18     # specific discharge [m^2/s]
Cd_target = 2.18

data = np.loadtxt('postProcessing/sampleSurface/30/upstreamLine_alpha.water.xy')
z = data[:, 0]
a = data[:, 1]

z_fs = None
for i in range(len(a) - 1):
    if (a[i] - 0.5) * (a[i+1] - 0.5) < 0:
        z_fs = z[i] + (z[i+1] - z[i]) * (0.5 - a[i]) / (a[i+1] - a[i])
        break

if z_fs is None:
    print('ERROR: no alpha=0.5 crossing found at x=-2')
    print(f'Min alpha: {a.min():.3f}, Max alpha: {a.max():.3f}')
    raise SystemExit(1)

H = z_fs - P
Cd = q / H**1.5
err = abs(Cd - Cd_target) / Cd_target * 100

print(f'Free surface at x=-2 m:  z = {z_fs:.4f} m')
print(f'Head above crest:        H = {H:.4f} m  (target Hd = {Hd:.4f} m)')
print(f'Discharge coefficient:   Cd = q/H^1.5 = {q:.3f} / {H:.4f}^1.5 = {Cd:.3f}')
print(f'USBR target:             Cd = {Cd_target:.3f}')
print(f'Error:                   {err:.2f}%')
print(f'5% acceptance:           {"PASS" if err < 5 else "FAIL"}')
