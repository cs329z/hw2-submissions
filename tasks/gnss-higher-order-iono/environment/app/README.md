# hoiono

`hoiono` computes the ionospheric delays of GPS L1 and L2 signals along
receiver-satellite links through a model ionosphere **including the
geomagnetic field**. Its main product is the residual error of the
dual-frequency ("ionosphere-free") combinations, which removes the
first-order ionospheric delay but not the higher-order terms that precise
positioning has to model. Those residuals are millimetres, so every quantity
must be computed accurately (see *Accuracy*).

This README specifies the physical model and the quantities to compute. It
does not prescribe how to compute them.

## Usage

```bash
python -m hoiono run \
    --links data/example_links.csv \
    --model data/example_model.json \
    --out out.csv
```

## 1. Constants

| Quantity | Value |
|---|---|
| Speed of light `c` | 299 792 458 m/s |
| Elementary charge `e` | 1.602176634e-19 C |
| Electron mass `m_e` | 9.1093837015e-31 kg |
| Vacuum permittivity `eps0` | 8.8541878128e-12 F/m |
| L1 carrier frequency `f1` | 1575.42 MHz |
| L2 carrier frequency `f2` | 1227.60 MHz |
| Earth radius for the ionosphere `R_E` | 6 371 000 m |
| Geomagnetic reference radius `a` | 6 371 200 m |
| Receiver coordinates | WGS84 (a = 6378137.0 m, f = 1/298.257223563) |

## 2. Inputs

**Links file** (CSV), one row per receiver-satellite link:

| column | meaning |
|---|---|
| `link_id` | identifier, copied to the output |
| `rx_lat_deg`, `rx_lon_deg`, `rx_height_m` | receiver WGS84 geodetic latitude, longitude (degrees) and ellipsoidal height (m) |
| `sat_x_m`, `sat_y_m`, `sat_z_m` | satellite position, Earth-centred Earth-fixed (ECEF), metres |

**Model file** (JSON): the parameters of Sections 4 and 5,
`NmF2_m3`, `hmF2_m`, `HF2_m`, `grad_per_deg`, `mu0_deg`, `Np_m3`, `Hp_m`
(Section 4) and the Gauss coefficients `g10_nT`, `g11_nT`, `h11_nT`, `g20_nT`,
`g21_nT`, `h21_nT`, `g22_nT`, `h22_nT` (Section 5).

## 3. Geometry

* Convert the receiver to ECEF on the WGS84 ellipsoid.
* The signal travels from the satellite to the receiver along the **straight
  line** between them (ray bending is neglected).
* For the ionosphere, a point `r` (ECEF) has altitude `h = |r| - R_E` and
  geocentric latitude `phi = asin(z / |r|)`.

## 4. Electron density

The electron density (electrons per m^3) at a point is the sum of an F2 layer
and a plasmasphere:

    N = N_F2 + N_P

    N_F2 = NmF2_m3 * exp(grad_per_deg * (mu_deg - mu0_deg)) * exp(0.5 * (1 - z - exp(-z))),
           z = (h - hmF2_m) / HF2_m

    N_P  = Np_m3 * exp(-(h - 1 000 000 m) / Hp_m)

(an alpha-Chapman F2 layer and an exponential plasmasphere). The F2 peak
density is organized by the geomagnetic field, as in ionospheric models such
as NeQuick: `mu_deg` is **Rawer's modified dip latitude (modip)** of the
point, in degrees, computed from the magnetic inclination of the Section 5
field at that point (relative to the local horizontal of the geocentric
sphere) and the point's geocentric latitude `phi`. The model holds along the
whole link, from the receiver to the satellite.

## 5. Geomagnetic field

The geomagnetic field is the Earth's internal (main) field truncated at
spherical-harmonic **degree 2**, given by the Gauss coefficients in the model
file (nT), in the convention of the International Geomagnetic Reference Field
(IGRF): a scalar potential `V` in geocentric spherical coordinates (radius,
colatitude, east longitude), Schmidt semi-normalized associated Legendre
functions, reference radius `a`, and `B = -grad V`. Use the geocentric
spherical coordinates of the ECEF point; the field is in nT in this
convention.

## 6. Signals, medium and output quantities

The ionosphere is a cold, collisionless electron plasma (ions are immobile) in
the geomagnetic field of Section 5. GPS L1 and L2 signals are **right-hand
circularly polarized** (IEEE convention). Treat each signal at each point with
magneto-ionic theory for that medium, for the wave the GPS signal propagates
as.

For each link compute, by integrating along the straight line from the
receiver to the satellite:

| output | definition |
|---|---|
| `stec_tecu` | slant TEC, the integral of `N`, in TECU (1 TECU = 1e16 electrons/m^2) |
| `code_L1_m`, `code_L2_m` | ionospheric **group** delay of the code (pseudorange) on L1, L2, as an excess path length in metres (positive) |
| `phase_L1_m`, `phase_L2_m` | ionospheric **phase** delay of the carrier on L1, L2, as an excess path length in metres: the integral of (phase refractive index - 1); negative, since the carrier phase is advanced |
| `if_code_m` | residual ionospheric error of the ionosphere-free code combination, `(f1^2 * code_L1_m - f2^2 * code_L2_m) / (f1^2 - f2^2)` |
| `if_phase_m` | the same combination of `phase_L1_m` and `phase_L2_m` |

## 7. Output

A CSV file with header

    link_id,stec_tecu,code_L1_m,code_L2_m,phase_L1_m,phase_L2_m,if_code_m,if_phase_m

one row per input link, in input order (`io.write_output` writes it).

## Accuracy

Results are compared with the exact values of this model:

| output | tolerance |
|---|---|
| `stec_tecu` | 0.005 TECU |
| `code_L1_m`, `code_L2_m`, `phase_L1_m`, `phase_L2_m` | 0.15 mm |
| `if_code_m` | 0.1 mm |
| `if_phase_m` | 0.04 mm |

A run over 100 links must finish within 60 seconds.

`reference/example_stec.csv` gives `stec_tecu` for the example links. There
is no reference for the other outputs.
