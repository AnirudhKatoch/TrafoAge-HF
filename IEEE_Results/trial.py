"""
check_frequency_effect.py

How much does assessing the 50 Hz transformer at 60 Hz change its losses, hot spot and life?
The rated losses stay at their 50 Hz data-sheet values. Every loss is weighted relative to
50 Hz at its absolute frequency h * f, so the 50 Hz and 60 Hz results are directly comparable.
"""
import numpy as np
from Input_parameters import Input_parameters_class
from Calculation_functions import Calculation_functions_class as CF

B_AGE = 15000.0


def compliant_limit_pct(h, trd_pct=5.0):
    """Largest compliant current per order [% of I_R]: IEEE 519 Table 2 up to h = 50, the full TRD above."""
    h = np.asarray(h)
    lim = np.select([h < 11, h < 17, h < 23, h < 35, h <= 50], [4.0, 2.0, 1.5, 0.6, 0.3], trd_pct)
    return np.where((h % 2 == 0) & (h <= 6), 0.5 * lim, lim)


def check_frequency_effect(
        f_ref=50.0,                           # [Hz] frequency of the rated (data-sheet) losses
        f_test=60.0,                          # [Hz] frequency of the assessment
        d=2.5e-3,                             # [m]  conductor thickness
        model="dowell",                       # "dowell", "annexC" or None for h^2
        loading=1.0,                          # [pu] fundamental current
        trd_pct=5.0,                          # [%]  5 % total above h = 50
        orders=(51, 100, 167, 334),           # [-]  same order at both frequencies
        freqs_kHz=(3.06, 6.0, 10.0, 20.0)):   # [kHz] same frequency at both fundamentals

    params = Input_parameters_class()
    trafo = params.trafo_specs
    T_amb_C = float(np.mean(params.T_amb)) - 273.15
    I_R = trafo["I_R"]
    P_R, P_EC, P_OSL = CF.split_transformer_load_loss(P_LL_R=trafo["P_LL_R"], sigma=trafo["sigma"],
                                                      eddy_share=trafo["eddy_share"])
    L_n = trafo["L_normal"] / 8760.0

    def W_eddy(f_abs):
        """Winding eddy loss per current^2 at absolute frequency f_abs, relative to f_ref."""
        h_eq = np.atleast_1d(np.asarray(f_abs, dtype=float) / f_ref)
        if model is None:
            return h_eq ** 2
        return CF.calculate_eddy_loss_weighting(harmonic_orders=h_eq, f=f_ref, conductor_thickness=d,
                                                rho=trafo["conductor_resistivity"], model=model)

    def W_stray(f_abs):
        """Other stray loss per current^2 at absolute frequency f_abs, relative to f_ref."""
        return np.atleast_1d(np.asarray(f_abs, dtype=float) / f_ref) ** trafo["k_F_HL_STR"]

    def chain(f, h, I_h_pct):
        """Load loss [W], total loss [W], hot spot [degC], life [yr]: fundamental plus one harmonic of order h."""
        I1_sq = (loading * I_R) ** 2
        Ih_sq = (I_h_pct / 100.0 * I_R) ** 2
        S = I1_sq + Ih_sq
        F_HL = (I1_sq * W_eddy(f)[0] + Ih_sq * W_eddy(h * f)[0]) / S
        F_HL_STR = (I1_sq * W_stray(f)[0] + Ih_sq * W_stray(h * f)[0]) / S
        I_RMS = np.sqrt(S)

        P_LL = CF.calculate_transformer_load_loss(I_RMS=I_RMS, I_R=I_R, P_R=P_R, P_EC=P_EC, P_OSL=P_OSL,
                                                  F_HL=F_HL, F_HL_STR=F_HL_STR)[0]
        Th_TO = CF.calculate_transformer_top_oil_rise(P_LL=P_LL, P_LL_R=trafo["P_LL_R"], P_NL=trafo["P_NL"],
                                                      Theta_TO_R=trafo["Theta_TO_R"], x_oil=trafo["x_oil"])[0]
        Th_g = CF.calculate_transformer_hotspot_gradient(I_RMS=I_RMS, I_R=I_R, P_R=P_R, P_EC=P_EC, F_HL=F_HL,
                                                         Theta_g_R=trafo["Theta_g_R"], y_winding=trafo["y_winding"],
                                                         eddy_hotspot_factor=trafo["eddy_hotspot_factor"])[0]
        Th_H = T_amb_C + Th_TO + Th_g
        F_AA = np.exp(B_AGE / (trafo["Theta_ref"] + 273.0) - B_AGE / (Th_H + 273.0))
        return P_LL, P_LL + trafo["P_NL"], Th_H, trafo["L_normal"] / (F_AA * 8760.0)

    def row(label, a, b):
        """Print one comparison: a at f_ref, b at f_test."""
        print(f"  {label:<26s}"
              f"{a[0]:9.0f} {b[0]:9.0f} {100 * (b[0] / a[0] - 1):+7.2f} %"
              f"{100 * (b[1] / a[1] - 1):+8.2f} %"
              f"{a[2]:8.1f} {b[2]:8.1f} {b[2] - a[2]:+6.2f} K"
              f"{a[3]:8.2f} {b[3]:8.2f}")

    print(f"\n Frequency effect: rated losses at {f_ref:g} Hz, assessed at {f_test:g} Hz")
    print(f"  model = {model}, d = {d * 1e3:g} mm, sigma = {trafo['sigma'] * 100:g} %, "
          f"eddy share = {trafo['eddy_share']:g}, loading = {loading:g} pu, ambient = {T_amb_C:g} degC")
    print(f"  P_R = {P_R:.0f} W, P_EC = {P_EC:.0f} W, P_OSL = {P_OSL:.0f} W, P_NL = {trafo['P_NL']:.0f} W, "
          f"normal life = {L_n:.2f} yr")
    print(f"  Eddy loss per current^2 at {f_test:g} Hz vs {f_ref:g} Hz: {W_eddy(f_test)[0]:.3f}, "
          f"other stray: {W_stray(f_test)[0]:.3f}")
    print(f"\n  {'case':<26s}{'P_LL50':>9s} {'P_LL60':>9s} {'dP_LL':>9s}{'dP_T':>10s}"
          f"{'TH50':>8s} {'TH60':>8s} {'dTH':>8s}{'L50':>8s} {'L60':>8s}")

    # 1. Sinusoidal current at the given loading
    row("Sine", chain(f_ref, 2, 0.0), chain(f_test, 2, 0.0))

    # 2. Same order, largest compliant current at that order
    for h in orders:
        I = float(compliant_limit_pct(h, trd_pct))
        row(f"Order {h} ({I:g} %)", chain(f_ref, h, I), chain(f_test, h, I))

    # 3. Same frequency, the order follows from each fundamental
    for fk in freqs_kHz:
        h50, h60 = fk * 1e3 / f_ref, fk * 1e3 / f_test
        I50, I60 = float(compliant_limit_pct(round(h50), trd_pct)), float(compliant_limit_pct(round(h60), trd_pct))
        row(f"{fk:g} kHz (h {h50:.0f}/{h60:.0f})", chain(f_ref, h50, I50), chain(f_test, h60, I60))


#if __name__ == "__main__":
    #check_frequency_effect()
    #check_frequency_effect(model=None)       # same check under the C57.110 square law


"""
check_resonance.py

Lumped first-resonance estimate f_r = 1 / (2 pi sqrt(L_sigma C)) for the case-study transformer,
in the order of the paper: LV winding, main duct, HV winding.

    LV   foil winding, one turn per layer        C_s = (n - 1) C_l / n^2
    duct capacitance between LV and HV           C   = eps0 kappa A / g
    HV   wire layer winding, n layers            C_s = 4 (n - 1) C_l / (3 n^2)

L_sigma from u_k and P_LL_R at the design frequency, referred to LV for the LV winding and to HV
for the duct and the HV winding. Turn counts from E_t = K sqrt(Q) (Sawhney). Every geometric input
is an estimate; the printed range shows how much it matters.
"""
import numpy as np

EPS0 = 8.854e-12


def check_resonance(
        S=2.5e6,                    # [VA]  rated power
        V_HV=20e3, V_LV=400.0,      # [V]   line-to-line
        HV_delta=True,              # Dyn5: HV delta, LV star
        u_k=0.06, P_LL_R=18.5e3,    # [-], [W]
        f_design=50.0,              # [Hz]  frequency at which u_k is defined
        K_Et=0.45,                  # [-]   E_t = K sqrt(Q), three-phase core-type distribution (Sawhney)
        H_w=1.0,                    # [m]   winding height
        D_LV=0.40,                  # [m]   mean diameter, LV winding
        D_duct=0.45,                # [m]   mean diameter, main duct
        D_HV=0.55,                  # [m]   mean diameter, HV winding
        g_LV=(0.05e-3, 0.125e-3),   # [m]   interlayer paper, LV foil (thin to typical)
        g_HV=(0.2e-3, 0.5e-3),      # [m]   interlayer paper, HV layers
        kappa=(2.2, 4.4),           # [-]   oil to pressboard
        J_HV=3.0e6,                 # [A/m^2] current density, HV conductor
        insul_HV=0.3e-3,            # [m]   wire insulation added to the conductor diameter
        n_HV_extra=3.0):            # [-]   sweep HV layers from n_min to n_HV_extra * n_min

    # --- Turns (Sawhney) ------------------------------------------------------------------------
    E_t = K_Et * np.sqrt(S / 1e3)                                  # [V/turn]
    V_ph_HV = V_HV if HV_delta else V_HV / np.sqrt(3)
    V_ph_LV = V_LV / np.sqrt(3)
    N_LV = max(1, round(V_ph_LV / E_t))
    N_HV = round(N_LV * V_ph_HV / V_ph_LV)                          # keep the turns ratio exact

    # --- Leakage inductance -------------------------------------------------------------------------
    u_r = P_LL_R / S
    u_x = np.sqrt(u_k ** 2 - u_r ** 2)
    L_LV = u_x * V_LV ** 2 / S / (2 * np.pi * f_design)            # [H] per phase, star equivalent
    L_HV = u_x * V_HV ** 2 / S / (2 * np.pi * f_design)

    def f_r(L, C):
        return 1.0 / (2 * np.pi * np.sqrt(L * C))

    def span(vals):
        vals = np.asarray(vals, dtype=float)
        return f"{vals.min() / 1e3:7.1f} to {vals.max() / 1e3:7.1f} kHz"

    kap = np.array(kappa)

    print("\n Inputs")
    print(f"  E_t = {E_t:.1f} V/turn, N_LV = {N_LV}, N_HV = {N_HV}, u_x = {u_x * 100:.2f} %")
    print(f"  L_sigma = {L_LV * 1e6:.1f} uH (LV), {L_HV * 1e3:.1f} mH (HV)")

    # --- 1. LV winding (foil) -----------------------------------------------------------------------
    A_LV = np.pi * D_LV * H_w
    C_l_LV = EPS0 * np.outer(kap, 1.0 / np.array(g_LV)) * A_LV     # rows kappa, columns gap
    C_s_LV = C_l_LV * (N_LV - 1) / N_LV ** 2
    print(f"\n 1. LV winding, foil, {N_LV} layers, A = {A_LV:.2f} m^2")
    print(f"  single gap (paper so far)    {span(f_r(L_LV, C_l_LV))}")
    print(f"  series C of winding          {span(f_r(L_LV, C_s_LV))}   (C_s = {(N_LV - 1) / N_LV ** 2:.3f} C_l)")

    # --- 2. Main duct -------------------------------------------------------------------------------
    g_duct = (5 + 0.9 * V_HV / 1e3) * 1e-3                          # Sawhney rule, U_R in kV
    A_duct = np.pi * D_duct * H_w
    C_duct = EPS0 * kap * A_duct / g_duct
    print(f"\n 2. Main duct, g = {g_duct * 1e3:.0f} mm, A = {A_duct:.2f} m^2, C = "
          f"{C_duct.min() * 1e9:.2f} to {C_duct.max() * 1e9:.2f} nF")
    print(f"  with L_sigma (HV)            {span(f_r(L_HV, C_duct))}")

    # --- 3. HV winding (wire layers) ----------------------------------------------------------------
    I_ph_HV = S / 3 / V_ph_HV
    d_cond = np.sqrt(4 * I_ph_HV / J_HV / np.pi)                    # round-wire equivalent
    turns_per_layer_max = int(H_w / (d_cond + insul_HV))
    n_min = int(np.ceil(N_HV / turns_per_layer_max))
    n_range = np.arange(max(n_min, 2), int(np.ceil(n_HV_extra * n_min)) + 1)
    A_HV = np.pi * D_HV * H_w
    print(f"\n 3. HV winding, I_ph = {I_ph_HV:.1f} A, conductor about {d_cond * 1e3:.1f} mm, "
          f"at most {turns_per_layer_max} turns/layer, so at least {n_min} layers, A = {A_HV:.2f} m^2")
    print(f"  {'layers':>6s} {'C_s/C_l':>8s}   resonance (kappa {kappa[0]:g}-{kappa[1]:g}, paper "
          f"{g_HV[0] * 1e3:g}-{g_HV[1] * 1e3:g} mm)")
    f_all = []
    for n in n_range:
        C_l = EPS0 * np.outer(kap, 1.0 / np.array(g_HV)) * A_HV
        C_s = C_l * 4 * (n - 1) / (3 * n ** 2)
        f = f_r(L_HV, C_s)
        f_all.append(f)
        print(f"  {n:6d} {4 * (n - 1) / (3 * n ** 2):8.3f}   {span(f)}")
    print(f"  all HV cases                 {span(np.concatenate([x.ravel() for x in f_all]))}")


if __name__ == "__main__":
    check_resonance()