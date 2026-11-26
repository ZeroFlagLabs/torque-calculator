import math

# -------------------------
# Flange
# -------------------------
def calculate_flange_torque(row, sy, f, uf, debug=False, *, trace=None):

    D = float(row["nominal_diameter"])
    K = .125
    H = 1.5 * D + 0.125
    P = 1 / float(row["tpi"])
    E = D - 0.6495 * P
    if math.pi * E <= P * f / math.cos(math.pi / 6):
        raise ValueError("Torque denominator must be positive.")
    As = math.pi / 4 * (D - 0.9743 * P) ** 2
    S = sy * uf
    F = sy * uf * As

    T = (
        (
            F * E * (
                P + (math.pi * f * E) / math.cos(math.pi / 6)
            )
        ) / (
            2 * (math.pi * E - (P * f) / math.cos(math.pi / 6))
        )
        + F * f * ((H + D + K) / 4)
    )

    T_ft = T / 12

    if debug:
        print("\n--- Flange Calculation ---")
        print(f"Maximum Allowable Stud Stress (psi): {round(S)}")
        print(f"Hex Size (in): {H:.3f}")
        print(f"Stud Pitch (in): {P:.3f}")
        print(f"Stress Area (in²): {As:.3f}")
        print(f"Force per Stud (lbf): {round(F)}")

        # Torque
        if T_ft < 10:
            print(f"Torque (ft·lbf): {T_ft:.1f}")
        else:
            print(f"Torque (ft·lbf): {round(T_ft)}")

    if trace is not None:
        trace.update({'D': D, 'E': E, 'K': K, 'H': H, 'P': P, 'As': As, 'S': S, 'F': F, 'T': T, 'T_ft': T_ft})
    return T_ft


# -------------------------
# Bonnet
# -------------------------
def calculate_bonnet_torque(row, Pt, Sy, G, Nb, f, debug=False, *, trace=None):

    # -------------------------
    # Geometry
    # -------------------------
    D = float(row["nominal_diameter"])

    n = float(row["tpi"])
    P = 1 / n
    E = D - 0.6495 * P
    Dm = float(row["ext_pitch_min"]) - 0.64951905 * P

    K = 0.125
    H = 1.5 * D + 0.125

    UF = 0.83

    # -------------------------
    # Areas
    # -------------------------
    As_total = math.pi * (Dm ** 2) / 4 * Nb   # total stud area
    As_single = As_total / Nb

    # -------------------------
    # Loads
    # -------------------------
    Wmt = Pt * math.pi * (G ** 2) / 4

    sigma_min = Wmt / As_total
    sigma_max = Sy * UF

    # -------------------------
    # Forces per stud
    # -------------------------
    F_min = sigma_min * As_single
    F_max = sigma_max * As_single

    # -------------------------
    # Torque function (same form as flange)
    # -------------------------
    def calc_T(F):
        return (
            (
                F * E * (
                    P + (math.pi * f * E) / math.cos(math.pi / 6)
                )
            ) / (
                2 * (math.pi * E - (P * f) / math.cos(math.pi / 6))
            )
            + F * f * ((H + D + K) / 4)
        )

    T_min = calc_T(F_min)
    T_max = calc_T(F_max)

    # Convert to ft·lbf
    T_min_ft = T_min / 12
    T_max_ft = T_max / 12
    T_mean_ft = (T_min_ft + T_max_ft) / 2

    # -------------------------
    # Debug (same style as flange)
    # -------------------------
    if debug:
        print("\n--- Bonnet Calculation ---")

        print(f"Test Pressure (psi): {round(Pt)}")
        print(f"Gasket Diameter (in): {G:.3f}")

        print(f"Basic Stud Pitch Diameter (in): {E:.4f}")
        print(f"Design Minimum Stud Minor Diameter (in): {Dm:.4f}")
        print(f"Total Stud Area (in²): {As_total:.3f}")

        print(f"Pressure Load (lbf): {round(Wmt)}")

        print(f"σmin (psi): {round(sigma_min)}")
        print(f"σmax (psi): {round(sigma_max)}")

        print(f"Force per Stud Min (lbf): {round(F_min)}")
        print(f"Force per Stud Max (lbf): {round(F_max)}")

        print(f"Hex Size (in): {H:.4f}")
        print(f"Stud Pitch (in): {P:.3f}")

        # Torque outputs
        if T_min_ft < 10:
            print(f"Tmin (ft·lbf): {T_min_ft:.1f}")
        else:
            print(f"Tmin (ft·lbf): {round(T_min_ft)}")

        if T_max_ft < 10:
            print(f"Tmax (ft·lbf): {T_max_ft:.1f}")
        else:
            print(f"Tmax (ft·lbf): {round(T_max_ft)}")

        if T_mean_ft < 10:
            print(f"Tmean (ft·lbf): {T_mean_ft:.1f}")
        else:
            print(f"Tmean (ft·lbf): {round(T_mean_ft)}")

    if trace is not None:
        trace.update({'D': D, 'E': E, 'Dm': Dm, 'n': n, 'P': P, 'K': K, 'H': H, 'UF': UF, 'As_total': As_total, 'As_single': As_single, 'Wmt': Wmt, 'sigma_min': sigma_min, 'sigma_max': sigma_max, 'F_min': F_min, 'F_max': F_max, 'T_min': T_min, 'T_max': T_max, 'T_min_ft': T_min_ft, 'T_mean_ft': T_mean_ft, 'T_max_ft': T_max_ft})
    return T_min_ft, T_mean_ft, T_max_ft


# -------------------------
# Capscrew
# -------------------------
def calculate_capscrew_torque(row, Pt, Sy_int, Sy_ext, G, Nb, f, H, Dh, debug=False, *, trace=None):

    # -------------------------
    # Geometry
    # -------------------------
    D = float(row["nominal_diameter"])
    n = float(row["tpi"])
    P = 1 / n
    E = D - 0.6495 * P
    Dm = float(row["ext_pitch_min"]) - 0.64951905 * P


    Dsmin = float(row["ext_major_min"])
    Esmin = float(row["ext_pitch_min"])

    Enmax = float(row["int_pitch_max"])
    Knmax = float(row["int_minor_max"])

    # -------------------------
    # Constants
    # -------------------------
    if Dm <= 0:raise ValueError("Design minimum minor diameter must be positive.")
    UF = 0.83
    mu_t = f
    mu_n = f   # same as Mathcad

    # -------------------------
    # Thread geometry
    # -------------------------
    H_thread = 0.866025 / n

    # -------------------------
    # Tensile stress area
    # -------------------------
    At = math.pi / 4 * (D - 0.9743 * P) ** 2

    # -------------------------
    # Length of engagement
    # -------------------------
    term_s = (1 / (2 * n)) + 0.57735 * (Esmin - Knmax)
    term_n = (1 / (2 * n)) + 0.57735 * (Dsmin - Enmax)
    
    Le = (2 * At) / (math.pi * n * Knmax * term_s)

    # -------------------------
    # Shear areas
    # -------------------------
    A_tau_s = math.pi * n * Le * Knmax * term_s

    A_tau_n = math.pi * n * Le * Dsmin * term_n

    # -------------------------
    # Relative strength factor
    # -------------------------
    # Equal shear-to-tensile yield ratios cancel in the relative factor.
    J = (A_tau_s * Sy_ext) / (A_tau_n * Sy_int)

    # Required engagement
    Q = Le if J <= 1 else J * Le

    # -------------------------
    # Minimum cross-sectional area total
    # -------------------------
    As_total = math.pi * (Dm ** 2) / 4 * Nb
    As_single = As_total / Nb

    # -------------------------
    # Load
    # -------------------------
    Wmt = Pt * math.pi * (G ** 2) / 4

    sigma_min = Wmt / As_total
    sigma_max = Sy_ext * UF

    # -------------------------
    # Forces
    # -------------------------
    F_min = sigma_min * As_single
    F_max = sigma_max * As_single

    # -------------------------
    # Bearing diameter
    # -------------------------
    De = (H + Dh) / 2

    # -------------------------
    # Torque function
    # -------------------------
    def calc_T(F):
        T = (F / 2) * (
            (P / math.pi)
            + (f * E / math.cos(math.radians(30)))
            + (De * f)
        )
        return T

    T_min = calc_T(F_min)
    T_max = calc_T(F_max)

    T_min_ft = T_min / 12
    T_max_ft = T_max / 12
    T_mean_ft = (T_min_ft + T_max_ft) / 2

    # -------------------------
    # Debug
    # -------------------------
    if debug:
        print("\n--- Capscrew Calculation ---")

        print(f"Thread Height (in): {H_thread:.4f}")
        print(f"Length of Engagement (in): {Le:.4f}")
        print(f"Required Engagement (in): {Q:.4f}")

        print(f"A_tau_s (in²): {A_tau_s:.4f}")
        print(f"A_tau_n (in²): {A_tau_n:.4f}")
        print(f"J: {J:.3f}")

        print(f"Minimum Cross-sectional Area Total (in²): {As_total:.4f}")
        print(f"Pressure Load (lbf): {round(Wmt)}")

        print(f"σmin (psi): {round(sigma_min)}")
        print(f"σmax (psi): {round(sigma_max)}")

        print(f"F_min (lbf): {round(F_min)}")
        print(f"F_max (lbf): {round(F_max)}")

        print(f"Bearing Dia (in): {De:.4f}")

        print(f"Tmin (ft·lbf): {round(T_min_ft)}")
        print(f"Tmax (ft·lbf): {round(T_max_ft)}")
        print(f"Tmean (ft·lbf): {round(T_mean_ft)}")

    if trace is not None:
        trace.update({'D': D, 'n': n, 'P': P, 'E': E, 'Dsmin': Dsmin, 'Esmin': Esmin, 'Dm': Dm, 'Enmax': Enmax, 'Knmax': Knmax, 'UF': UF, 'H_thread': H_thread, 'At': At, 'term_s': term_s, 'term_n': term_n, 'Le': Le, 'A_tau_s': A_tau_s, 'A_tau_n': A_tau_n, 'J': J, 'Q': Q, 'As_total': As_total, 'As_single': As_single, 'Wmt': Wmt, 'sigma_min': sigma_min, 'sigma_max': sigma_max, 'F_min': F_min, 'F_max': F_max, 'De': De, 'T_min': T_min, 'T_max': T_max, 'T_min_ft': T_min_ft, 'T_mean_ft': T_mean_ft, 'T_max_ft': T_max_ft})
    return T_min_ft, T_mean_ft, T_max_ft, Q
