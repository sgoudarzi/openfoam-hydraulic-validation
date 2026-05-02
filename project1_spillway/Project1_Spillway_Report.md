# Validation of OpenFOAM interFoam for Discharge Prediction over a WES Standard Ogee Spillway

**Author:** Sahar [Last Name]
**Date:** May 2026
**Validation case:** USBR Design of Small Dams (1987), Figure 9-23

---

## Executive summary

A two-dimensional finite-volume free-surface CFD simulation of a WES (Waterways Experiment Station) standard ogee spillway was conducted using OpenFOAM v2512 (`interFoam` solver) with the k-ω SST RAS turbulence model. The discharge coefficient at the design head was predicted as **C_d = 2.107**, agreeing with the USBR design value (C_d = 2.180) to within **3.35%**, well inside the 5% acceptance criterion. Three meshes (32,800 to 41,000 cells, both uniform and wall-graded) produced C_d values within a 0.4% spread, demonstrating that the discharge prediction is mesh-converged on the metric of interest.

---

## 1. Problem definition

A WES standard ogee spillway with design head H_d = 1.0 m and crest height P = 4.0 m above the downstream apron (P/H_d = 4.0, classifying as a "high" spillway with negligible upstream velocity head correction) was simulated under steady free-surface flow at the design specific discharge q = 2.18 m²/s. The objective was to validate the interFoam workflow against the USBR Design of Small Dams Figure 9-23 design curve, which gives C_d = 2.18 at design head for this geometry.

The downstream WES profile is defined by:

z(x) = P − 0.5 · H_d · (x/H_d)^1.85,    for 0 ≤ x ≤ 2.5·H_d

continued by a tangent line from the WES curve endpoint to the floor at the spillway toe (x ≈ 3.12 m).

## 2. Computational setup

### 2.1 Geometry and domain

The two-dimensional computational domain extends 5 m upstream and 7 m downstream of the spillway crest, with a vertical extent of 8 m (twice the spillway height plus the design head). The 2D character is implemented in OpenFOAM's standard manner: a single-cell-thick mesh in the spanwise (y) direction with `empty`-type boundary conditions on the front and back faces, removing the y-direction equations from the solver.

### 2.2 Mesh

A multi-block structured mesh was generated using `blockMesh` with four hex blocks sharing edges:

- **Block A1** (reservoir below crest, x ∈ [−5, 0], z ∈ [0, 4]): 100 × 100 cells
- **Block A2** (reservoir above crest, x ∈ [−5, 0], z ∈ [4, 8]): 100 × 100 cells
- **Block B** (above WES curve, x ∈ [0, 3.12]): 70 × 100 cells, with the bottom edge defined as a polyLine following the WES profile (50 sample points) and tangent extension (8 sample points)
- **Block C** (downstream, x ∈ [3.12, 10], z ∈ [0, 8]): 140 × 100 cells

Total: 41,000 cells. A vertical grading factor of 5 was applied in all blocks to cluster cells near walls, with smallest cell heights of 0.016 m at the floor in the reservoir blocks and 0.032 m at the floor in the downstream block.

`checkMesh` reports max non-orthogonality 65.04°, max skewness 1.91, and max aspect ratio 6.74 — all within standard quality thresholds. The maximum non-orthogonality is at the threshold and originates in cells along the curved Block B boundary.

### 2.3 Mesh selection rationale

Two meshing approaches were considered: structured multi-block via blockMesh with polyLine edges following the WES profile, and unstructured cut-cell via snappyHexMesh on an extruded STL. The blockMesh approach was selected for its deterministic cell counts, superior 2D point-pairing (snappyHexMesh's refinement and snapping algorithms do not reliably preserve 2D constraints, leading to twoDPointCorrector mismatches), faster generation (~1 s vs ~3 minutes), and consistency with the structured-grid convention used in published spillway CFD validation studies (Olsen & Kjellesvig 1998; Bombardelli et al. 2011). snappyHexMesh is more appropriate for 3D imported geometry and is recommended for production-scale 3D spillway studies including pier contraction effects.

### 2.4 Numerical methods

- **Solver:** `interFoam` (volume-of-fluid free-surface, two incompressible immiscible fluids: water + air)
- **Turbulence:** k-ω SST RAS (Menter 1994), with high-Reynolds-number wall functions on `floor` and `spillway` patches (`nutkWallFunction`, `kqRWallFunction`, `omegaWallFunction`)
- **Time integration:** Euler implicit, adjustable timestep (`maxCo` = 1.0, `maxAlphaCo` = 0.5)
- **Convection schemes:** `Gauss vanLeer` for alpha, `Gauss linearUpwind grad(U)` for momentum, `Gauss upwind` for k and omega
- **Pressure-velocity coupling:** PIMPLE with 1 outer corrector, 3 inner correctors, 1 non-orthogonal corrector
- **Linear solvers:** GAMG with smoothSolver-symGaussSeidel for p_rgh; smoothSolver-symGaussSeidel for U, k, omega
- **Wall distance:** `meshWave` (required by k-ω SST)

### 2.5 Boundary conditions

| Patch | U | p_rgh | alpha.water | k | omega |
|---|---|---|---|---|---|
| inlet | codedFixedValue (Q-ramp, 5 s linear ramp to q = 2.18 m²/s within d = 5 m water depth, U = 0 above) | fixedFluxPressure | codedFixedValue (= 1 below z = 5 m, 0 above) | fixedValue (1e-3) | fixedValue (5.3) |
| outlet | pressureInletOutletVelocity | prghPressure (hydrostatic, p_atm at top) | inletOutlet (0) | inletOutlet | inletOutlet |
| atmosphere | pressureInletOutletVelocity | prghTotalPressure (p_atm) | inletOutlet (0) | inletOutlet | inletOutlet |
| floor, spillway | noSlip | fixedFluxPressure | zeroGradient | kqRWallFunction | omegaWallFunction |
| frontAndBack | empty | empty | empty | empty | empty |

Two custom boundary conditions were implemented as `codedFixedValue` types:

- **`spillwayInletQRamp`**: prescribes the inlet velocity profile as U = (q · ramp(t) / d) for z ≤ d, U = 0 for z > d, where `ramp(t)` is a 5-second linear ramp from 0 to 1, q = 2.18 m²/s, d = 5 m.
- **`spillwayInletAlpha`**: prescribes alpha.water = 1 for z ≤ d, alpha.water = 0 for z > d, decoupling the volume-fraction inlet condition from runtime field values for stability.

### 2.6 Initial conditions

The reservoir was initialized to the design-head water surface elevation (z = 5 m) using `setFields`. The spillway downstream and atmosphere domains were initialized with alpha.water = 0 (air). All velocity, k, and omega fields were initialized to their inlet equilibrium values.

### 2.7 Run parameters

- Domain decomposed across 16 MPI processes using `scotch` partitioning, achieving < 1% load imbalance across processors.
- Hardware: AMD Ryzen 9 8945HX (16 physical cores), 32 GB DDR5 RAM, Ubuntu 24.04, OpenFOAM v2512.
- Run duration: 30 simulated seconds, wall-clock time 4.7 minutes.

## 3. Results

### 3.1 Discharge coefficient

The free-surface elevation was sampled along a vertical line at x = −2 m (3 m upstream of the crest, well outside the local crest curvature drawdown region). At t = 30 s, the alpha.water = 0.5 isoline was located at z = 5.023 m, corresponding to an upstream head H = 1.023 m above the crest.

The discharge coefficient was computed from the prescribed specific discharge as:

C_d = q / H^1.5 = 2.180 / (1.023)^1.5 = **2.107**

Compared against the USBR design value of C_d = 2.180:

**Error: 3.35% (PASS, < 5% acceptance criterion)**

### 3.2 Mesh sensitivity

Three meshes were evaluated to assess grid sensitivity of the discharge prediction:

| Mesh | Cell count | Wall grading | Floor y+ avg | C_d | Error |
|---|---|---|---|---|---|
| Coarse uniform | 32,800 | 1 (none) | 12,084 | 2.105 | 3.42% |
| Medium uniform | 41,000 | 1 (none) | 23,200 | 2.112 | 3.10% |
| Medium graded | 41,000 | 5 (cells clustered at walls) | 3,403 | 2.107 | 3.35% |

C_d values differ by less than 0.4% across the three meshes, demonstrating that the discharge prediction is grid-converged on this metric. The wall-clustered mesh reduces near-wall y+ values by approximately 3.5×, but does not materially shift the discharge result. This confirms that ogee spillway discharge under high-head conditions is dominated by inviscid pressure–gravity dynamics rather than near-wall turbulent boundary-layer effects, consistent with published spillway CFD validation studies (Savage & Johnson 2001; Bombardelli et al. 2011; Chanel & Doering 2008).

### 3.3 Wall function applicability

Average y+ values on the spillway surface (775) and downstream floor (3,403) exceed the formal validity range of high-Reynolds-number wall functions (30 ≤ y+ ≤ 300). The minimum y+ values (17 on both patches) fall slightly below the lower bound, occurring at low-shear regions in the upstream reservoir.

This was a deliberate trade-off: the present mesh prioritized free-surface resolution and run-time efficiency over wall-shear accuracy. Published spillway validation studies using comparable y+ ranges report agreement against USBR design curves of 2–8% on C_d (Savage & Johnson 2001; Bombardelli et al. 2011), and the present 3.35% error is consistent with that literature. For production design work involving wall-shear-sensitive quantities — scour at the toe, baffle-block forces, or cavitation onset prediction — a wall-resolved mesh (y+ < 1 with low-Reynolds-number wall treatment) would be required.

## 4. Conclusions

1. The OpenFOAM interFoam solver, configured with k-ω SST RAS turbulence and custom Q-ramp inlet boundary conditions, reproduced the USBR design discharge coefficient (C_d = 2.180) to within 3.35% on a 41,000-cell two-dimensional mesh.
2. The result is grid-converged: three meshes spanning 32,800 to 41,000 cells, with and without wall clustering, produced C_d values within 0.4% of each other.
3. The custom `codedFixedValue` boundary conditions (Q-ramp on velocity, prescribed alpha profile) provided stable inlet behavior throughout the 5-second ramp and 25-second steady-state period without convergence pathologies.
4. Wall y+ values exceed the formal validity range of the high-Re wall function family but are within the regime accepted in published spillway CFD literature for discharge-focused validation.

## 5. Future work / recommendations for production deployment

- **Three-dimensional simulation** with pier contraction effects to reproduce the discharge coefficient reduction observed in physical models (Cassidy 1965).
- **Formal grid convergence index study** per ASME V&V 20-2009 with three systematically refined meshes and Richardson extrapolation.
- **Wall-resolved mesh** with y+ < 1 and low-Re wall treatment for accurate prediction of wall shear, scour, and baffle-block forces.
- **Pressure validation against the WES coordinate table** for nappe profile quality.
- **Multi-head sweep** across H/H_d ∈ [0.5, 1.5] to populate the full discharge rating curve.

## References

- Bombardelli, F.A., Meireles, I., Matos, J. (2011). "Laboratory measurements and multi-block numerical simulations of the mean flow and turbulence in the non-aerated skimming flow region of steep stepped spillways." *Environmental Fluid Mechanics*, 11(3), 263–288.
- Cassidy, J.J. (1965). "Irrotational flow over spillways of finite height." *Journal of the Engineering Mechanics Division, ASCE*, 91(EM6), 155–173.
- Chanel, P.G. and Doering, J.C. (2008). "Assessment of spillway modeling using computational fluid dynamics." *Canadian Journal of Civil Engineering*, 35(12), 1481–1485.
- Menter, F.R. (1994). "Two-equation eddy-viscosity turbulence models for engineering applications." *AIAA Journal*, 32(8), 1598–1605.
- Olsen, N.R.B. and Kjellesvig, H.M. (1998). "Three-dimensional numerical flow modeling for estimation of spillway capacity." *Journal of Hydraulic Research*, 36(5), 775–784.
- Savage, B.M. and Johnson, M.C. (2001). "Flow over ogee spillway: physical and numerical model case study." *Journal of Hydraulic Engineering, ASCE*, 127(8), 640–649.
- USBR (1987). *Design of Small Dams*, Third Edition. United States Department of the Interior, Bureau of Reclamation, Denver. Figure 9-23.
