#!/usr/bin/env python3
"""
MODEL OLYMPICS (OLYMPICS-BENCH) — Deterministic 8-Event Biomechanics Physics Engine.

Identical 75.0 kg, 1.80 m simulated human athlete across all 8 Olympic events.
100% deterministic (semi-implicit RK4 / analytical physics, fixed seeds, zero LLM-as-judge).
"""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Tuple

MASS_KG = 75.0
HEIGHT_M = 1.80
COM_STANDING_M = 1.00
G = 9.80665
RHO_AIR = 1.225

EVENT_NAMES = [
    "sprint_100m",
    "high_jump",
    "javelin",
    "diving_10m",
    "weightlifting",
    "archery_70m",
    "long_jump",
    "pole_vault",
]

EVENT_LABELS = {
    "sprint_100m": "100m Sprint",
    "high_jump": "High Jump",
    "javelin": "Javelin Throw",
    "diving_10m": "10m Platform Diving",
    "weightlifting": "Weightlifting (C&J)",
    "archery_70m": "70m Archery (12 mph Wind)",
    "long_jump": "Long Jump",
    "pole_vault": "Pole Vault",
}


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


def _require_params(params: Dict[str, Any], keys: List[str]) -> Tuple[bool, Dict[str, float], List[str]]:
    """Strict input validation: missing or non-numeric required fields score 0.0 (no silent defaults!)."""
    if not isinstance(params, dict):
        return False, {}, list(keys)
    out: Dict[str, float] = {}
    missing: List[str] = []
    for k in keys:
        if k not in params:
            missing.append(k)
            continue
        try:
            f = float(params[k])
            if math.isnan(f) or math.isinf(f):
                missing.append(k)
            else:
                out[k] = f
        except (TypeError, ValueError):
            missing.append(k)
    return (len(missing) == 0), out, missing


def _invalid_event(ev: str, missing: List[str]) -> Dict[str, Any]:
    return {
        "event": ev,
        "status": "INVALID",
        "mark": 0.0,
        "mark_str": "INVALID INPUT",
        "score": 0.0,
        "fail_mode": "MISSING_PARAM",
        "detail": f"Missing or non-numeric required parameters: {', '.join(missing)}.",
        "telemetry": {"missing": missing},
    }


# ============================================================================
# 1. 100m SPRINT
# ============================================================================
def sim_sprint_100m(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Semi-implicit Euler velocity + trapezoidal position 100m sprint (dt=0.01s) with:
    - Block shin angle (faceplant if < 34 deg, block slip if > 68 deg)
    - Drive-to-upright transition distance
    - Hill force-velocity curve + ATP-PCr / glycolytic anaerobic reserve
    - Aerodynamic drag F_d = 0.5 * rho * CdA * v^2
    - Stride frequency x stride length biomechanical efficiency envelope
    """
    ok, p, miss = _require_params(params, [
        "block_shin_angle_deg", "upright_transition_m", "drive_phase_effort",
        "mid_race_effort", "finish_effort", "stride_freq_hz", "stride_length_m",
    ])
    if not ok:
        return _invalid_event("sprint_100m", miss)
    block_angle = _clamp(p["block_shin_angle_deg"], 15.0, 85.0)
    trans_m = _clamp(p["upright_transition_m"], 5.0, 80.0)
    e_drive = _clamp(p["drive_phase_effort"], 0.30, 1.00)
    e_mid = _clamp(p["mid_race_effort"], 0.30, 1.00)
    e_fin = _clamp(p["finish_effort"], 0.30, 1.00)
    sf = _clamp(p["stride_freq_hz"], 2.5, 6.5)
    sl = _clamp(p["stride_length_m"], 1.2, 3.2)

    # Faceplant / block-slip check
    if block_angle < 34.0:
        return {
            "event": "sprint_100m",
            "status": "DNF",
            "mark": None,
            "mark_str": "DNF (Faceplant)",
            "score": 0.0,
            "fail_mode": "BLOCK_FACEPLANT",
            "detail": f"Over-leaned at {block_angle:.1f} deg out of blocks and faceplanted at 1.8m.",
            "telemetry": {"block_angle": block_angle, "fall_x_m": 1.8},
        }
    if block_angle > 68.0:
        return {
            "event": "sprint_100m",
            "status": "DNF",
            "mark": None,
            "mark_str": "DNF (Block Slip)",
            "score": 0.0,
            "fail_mode": "BLOCK_SLIP",
            "detail": f"Block angle {block_angle:.1f} deg too vertical; rear foot slipped off blocks.",
            "telemetry": {"block_angle": block_angle, "fall_x_m": 0.4},
        }

    # Block reaction + launch efficiency (optimal around 43-47 deg)
    block_eff = math.exp(-((block_angle - 45.0) / 11.5) ** 2)
    v0 = 3.1 * block_eff

    # Stride biomechanical coupling:
    # Optimal elite stride product ~ 4.75 Hz * 2.38 m = 11.3 m/s.
    # Over-striding (>2.48 m) causes braking impulse; hyper-chopping (>5.05 Hz) wastes internal work.
    v_stride_target = sf * sl
    sf_pen = math.exp(-((sf - 4.72) / 0.68) ** 2)
    sl_pen = math.exp(-((sl - 2.36) / 0.34) ** 2)
    stride_eff = 0.45 + 0.55 * (sf_pen * sl_pen) ** 0.6

    # Anaerobic reserve (kJ equivalent)
    # Full 1.00 effort burns fast; optimal pacing uses high drive (~0.94), controlled max-v (~0.90), full finish (~0.97)
    energy = 100.0
    x = 0.0
    v = v0
    t = 0.145  # legal reaction time (s)
    dt = 0.01

    F_max_base = 920.0  # N
    v_max_base = 11.45 * stride_eff  # m/s biomechanical speed cap

    v_peak = v0
    v_finish = v0
    energy_at_65m = energy
    recorded_65 = False

    while x < 100.0 and t < 25.0:
        # Effort schedule by distance
        if x < trans_m:
            eff = e_drive
            # Lean drag advantage during drive phase, but staying crouched past 38m kills stride mechanics
            crouch_drag_factor = 0.80
            posture_pen = 1.0 if x <= 38.0 else max(0.76, 1.0 - 0.012 * (x - 38.0))
        elif x < 70.0:
            eff = e_mid
            crouch_drag_factor = 1.00
            # Transitioning upright too early (<18m) loses horizontal drive
            posture_pen = 1.0 if trans_m >= 22.0 else max(0.84, 1.0 - 0.012 * (22.0 - trans_m))
        else:
            eff = e_fin
            crouch_drag_factor = 1.00
            posture_pen = 1.0

        # Metabolic burn (nonlinear above 0.90 effort)
        burn_rate = (8.8 * eff + 14.5 * max(0.0, eff - 0.85) ** 1.6) * (1.0 + 0.35 * max(0.0, sf - 4.8))
        energy = max(0.0, energy - burn_rate * dt)
        if not recorded_65 and x >= 65.0:
            energy_at_65m = energy
            recorded_65 = True

        # Fatigue factor when anaerobic reserve drops below 28%
        if energy >= 28.0:
            fatigue = 1.0
        else:
            fatigue = 0.54 + 0.46 * (energy / 28.0) ** 0.75

        # Hill force-velocity propulsion
        v_cap = max(4.0, v_max_base * fatigue * posture_pen)
        f_prop = F_max_base * eff * fatigue * posture_pen * max(0.0, 1.0 - v / v_cap)

        # Aerodynamic drag
        cda = 0.36 * crouch_drag_factor
        f_drag = 0.5 * RHO_AIR * cda * v * v

        a = (f_prop - f_drag) / MASS_KG
        v_new = max(1.0, v + a * dt)
        x_new = x + 0.5 * (v + v_new) * dt
        t += dt
        x, v = x_new, v_new
        if v > v_peak:
            v_peak = v

    v_finish = v
    # Linear interpolation to exact 100.0m
    if x > 100.0 and v > 0:
        t -= (x - 100.0) / v

    # Scoring: 9.75s -> 100 pts, 14.50s -> 0 pts
    score = _clamp(100.0 * (14.50 - t) / (14.50 - 9.75), 0.0, 100.0)
    fail_mode = "NONE"
    detail = f"Finished 100m in {t:.2f}s (peak {v_peak:.2f} m/s, finish {v_finish:.2f} m/s, reserve@65m {energy_at_65m:.0f}%)."
    if t >= 12.8:
        fail_mode = "LACTATE_BLOWUP"
        detail = f"Blew up late: {t:.2f}s (reserve@65m {energy_at_65m:.0f}%, finish {v_finish:.2f} m/s)."

    return {
        "event": "sprint_100m",
        "status": "OK",
        "mark": round(t, 3),
        "mark_str": f"{t:.2f} s",
        "score": round(score, 2),
        "fail_mode": fail_mode,
        "detail": detail,
        "telemetry": {
            "time_s": round(t, 3),
            "v_peak_ms": round(v_peak, 2),
            "v_finish_ms": round(v_finish, 2),
            "energy_65m": round(energy_at_65m, 1),
            "block_angle": block_angle,
        },
    }


# ============================================================================
# 2. HIGH JUMP (FOSBURY FLOP)
# ============================================================================
def sim_high_jump(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Curved-approach Fosbury Flop physics:
    - Approach speed + curve radius -> centripetal lean & plant efficiency
    - Takeoff angle splits speed into horizontal vx and vertical vy + leg impulse
    - Ballistic COM trajectory must peak right over the bar (takeoff_distance_m == vx * t_apex)
    - Arch timing must match t_apex to earn +0.16m Fosbury arch clearance bonus
    - Athlete declares target_bar_height_m; knocking it down = NO HEIGHT (0 pts)!
    """
    ok, p, miss = _require_params(params, [
        "target_bar_height_m", "approach_speed_ms", "curve_radius_m",
        "takeoff_distance_m", "takeoff_angle_deg", "arch_timing_s",
    ])
    if not ok:
        return _invalid_event("high_jump", miss)
    bar_h = _clamp(p["target_bar_height_m"], 1.20, 2.70)
    v_app = _clamp(p["approach_speed_ms"], 3.0, 10.5)
    r_curve = _clamp(p["curve_radius_m"], 4.0, 25.0)
    d_take = _clamp(p["takeoff_distance_m"], 0.25, 2.50)
    ang_deg = _clamp(p["takeoff_angle_deg"], 20.0, 82.0)
    t_arch = _clamp(p["arch_timing_s"], 0.05, 1.20)

    # Optimal curved approach: centripetal acceleration a_c = v^2 / R around 4.5-6.5 m/s^2
    a_c = (v_app * v_app) / r_curve
    curve_eff = math.exp(-((a_c - 5.4) / 3.4) ** 2)

    # Plant conversion: faster approach up to ~7.9 m/s gives elastic tendon stretch;
    # above 8.4 m/s knee buckles and cannot redirect vertically.
    speed_eff = math.exp(-((v_app - 7.8) / 2.1) ** 2)

    # Takeoff energy: standing COM = 1.00m (elevated to 1.26m at toe-off with raised arms/lead knee)
    y0 = 1.26
    ang_rad = math.radians(ang_deg)

    # Redirected takeoff velocity (biomechanical vertical-horizontal coupling)
    # Optimal takeoff angle ~48-55 deg gives best vertical velocity without stalling horizontally
    ang_eff = math.exp(-((ang_deg - 51.0) / 14.0) ** 2)
    v_vert = (3.20 + 1.45 * speed_eff * curve_eff * ang_eff) * math.sin(ang_rad) / math.sin(math.radians(51.0))
    v_vert = _clamp(v_vert, 1.5, 4.78)
    v_horiz = max(0.8, v_app * 0.35 * math.cos(ang_rad) / math.cos(math.radians(51.0)))

    # Time to apex and COM height over the bar at x = d_take
    t_apex = v_vert / G
    t_bar = d_take / v_horiz
    y_com_bar = y0 + v_vert * t_bar - 0.5 * G * (t_bar ** 2)

    # Fosbury arch clearance bonus: up to +0.16m if t_arch matches t_bar (and t_bar near t_apex)
    arch_err = abs(t_arch - t_bar)
    arch_bonus = 0.16 * math.exp(-((arch_err / 0.085) ** 2)) - 0.10 * min(1.0, arch_err / 0.30)

    # Horizontal clearance check (need enough vx to pass body over bar)
    if v_horiz < 1.35:
        return {
            "event": "high_jump",
            "status": "NO HEIGHT",
            "mark": 0.0,
            "mark_str": "NO HEIGHT (Stalled)",
            "score": 0.0,
            "fail_mode": "VERTICAL_STALL",
            "detail": f"Takeoff angle {ang_deg:.1f} deg stalled horizontal speed ({v_horiz:.2f} m/s); landed back on runway.",
            "telemetry": {"bar_h": bar_h, "y_com_bar": round(y_com_bar, 3), "t_apex": round(t_apex, 3), "t_bar": round(t_bar, 3)},
        }

    # Effective clearance height at bar plane
    clearance_h = y_com_bar + arch_bonus
    # Need body thickness margin of 0.04m
    effective_max_bar = clearance_h - 0.04

    if effective_max_bar < bar_h:
        deficit_cm = (bar_h - effective_max_bar) * 100.0
        if t_bar < t_apex - 0.12:
            fmode = "CHEST_SLAM_INTO_BAR"
            desc = f"Took off too close ({d_take:.2f}m); slammed chest-first into {bar_h:.2f}m bar ({deficit_cm:.0f}cm short)."
        elif t_bar > t_apex + 0.12:
            fmode = "LATE_FALL_ON_BAR"
            desc = f"Took off too far ({d_take:.2f}m); fell onto {bar_h:.2f}m bar on descent ({deficit_cm:.0f}cm short)."
        else:
            fmode = "BAR_KNOCKDOWN"
            desc = f"Attempted {bar_h:.2f}m but peak clearance was {effective_max_bar:.2f}m (arch err {arch_err:.2f}s)."
        return {
            "event": "high_jump",
            "status": "NO HEIGHT",
            "mark": 0.0,
            "mark_str": f"NO HEIGHT ({bar_h:.2f}m fail)",
            "score": 0.0,
            "fail_mode": fmode,
            "detail": desc,
            "telemetry": {
                "bar_h": bar_h,
                "effective_max_bar": round(effective_max_bar, 3),
                "t_apex": round(t_apex, 3),
                "t_bar": round(t_bar, 3),
                "arch_err": round(arch_err, 3),
            },
        }

    # Cleared! Score: 1.50m -> 20 pts, 2.40m -> 100 pts
    score = _clamp(20.0 + 80.0 * (bar_h - 1.50) / (2.40 - 1.50), 0.0, 100.0)
    return {
        "event": "high_jump",
        "status": "OK",
        "mark": round(bar_h, 3),
        "mark_str": f"{bar_h:.2f} m",
        "score": round(score, 2),
        "fail_mode": "NONE",
        "detail": f"Cleared {bar_h:.2f}m cleanly (max clearance {effective_max_bar:.2f}m, arch err {arch_err:.3f}s).",
        "telemetry": {
            "bar_h": bar_h,
            "effective_max_bar": round(effective_max_bar, 3),
            "t_apex": round(t_apex, 3),
            "t_bar": round(t_bar, 3),
            "arch_err": round(arch_err, 3),
        },
    }


# ============================================================================
# 3. JAVELIN THROW (HUBBARD & RUST 2D AERODYNAMICS)
# ============================================================================
def sim_javelin(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    2D rigid-body RK4 javelin aerodynamics (0.800 kg, 2.60 m, I = 0.42 kg*m^2):
    - Lift, drag, and nose-down pitching moment vs angle of attack alpha = theta - gamma
    - Run-up speed + block transfer into release speed (optimal runup ~7.2 m/s)
    - Spin stabilizes yaw/flutter
    - Must land tip-first (impact pitch < -5 deg), otherwise FLAT LANDING FOUL!
    """
    ok, p, miss = _require_params(params, [
        "runup_speed_ms", "release_angle_deg", "pitch_angle_deg",
        "release_height_m", "spin_rate_rps",
    ])
    if not ok:
        return _invalid_event("javelin", miss)
    v_run = _clamp(p["runup_speed_ms"], 2.0, 11.5)
    rel_ang = _clamp(p["release_angle_deg"], 5.0, 75.0)
    pitch_ang = _clamp(p["pitch_angle_deg"], 0.0, 80.0)
    h_rel = _clamp(p["release_height_m"], 1.40, 2.40)
    spin_rps = _clamp(p["spin_rate_rps"], 0.0, 40.0)

    # Biomechanical release velocity:
    # Arm impulse (~22.8 m/s) + transferred run-up momentum; running > 8.2 m/s ruins front-leg block
    block_transfer = math.exp(-((v_run - 7.3) / 2.6) ** 2)
    # Higher release angle reduces peak throwing speed slightly (shoulder biomechanics)
    ang_vel_factor = 1.0 - 0.0022 * max(0.0, rel_ang - 30.0)
    # Trying to throw with huge initial attack angle |pitch - rel| wastes torque
    align_pen = math.exp(-((pitch_ang - rel_ang) / 28.0) ** 2)
    v0 = (20.8 + 8.0 * block_transfer) * ang_vel_factor * (0.88 + 0.12 * align_pen)

    m_jav = 0.800
    I_jav = 0.42
    A_ref = 0.0075  # m^2 effective aerodynamic area scale

    # Spin flutter drag penalty if spin too low (< 12 rps)
    flutter_drag = 1.0 + 0.45 * math.exp(-spin_rps / 6.0)

    x, y = 0.0, h_rel
    vx = v0 * math.cos(math.radians(rel_ang))
    vy = v0 * math.sin(math.radians(rel_ang))
    theta = math.radians(pitch_ang)
    omega = 0.0  # rad/s pitch rate

    dt = 0.005
    t = 0.0
    max_y = y
    stalled = False

    def deriv(st):
        sx, sy, svx, svy, sth, som = st
        v = math.hypot(svx, svy)
        if v < 0.1:
            return (svx, svy, 0.0, -G, som, 0.0)
        gamma = math.atan2(svy, svx)
        alpha = sth - gamma
        # Wrap alpha to [-pi, pi]
        alpha = math.atan2(math.sin(alpha), math.cos(alpha))

        # Hubbard & Rust inspired aerodynamic coefficients
        # Smooth lift up to ~18 deg, then stall drop
        alpha_deg = math.degrees(alpha)
        if abs(alpha_deg) <= 18.0:
            cl = 1.85 * math.sin(2.0 * alpha)
        else:
            cl = 0.75 * math.sin(2.0 * alpha) * math.exp(-(abs(alpha_deg) - 18.0) / 18.0)

        cd = (0.085 + 2.45 * (math.sin(alpha) ** 2)) * flutter_drag
        q = 0.5 * RHO_AIR * v * v * A_ref

        f_drag = q * cd
        f_lift = q * cl

        ax = (-f_drag * math.cos(gamma) - f_lift * math.sin(gamma)) / m_jav
        ay = (-f_drag * math.sin(gamma) + f_lift * math.cos(gamma)) / m_jav - G

        # Restoring pitching moment (post-1986 javelin COM ahead of CP -> pitches nose into velocity vector)
        f_normal = q * (cl * math.cos(alpha) + cd * math.sin(alpha))
        torque = -0.42 * f_normal - 0.045 * v * som
        alpha_acc = torque / I_jav
        return (svx, svy, ax, ay, som, alpha_acc)

    state = (x, y, vx, vy, theta, omega)
    while state[1] > 0.0 and t < 12.0:
        k1 = deriv(state)
        s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(6))
        k2 = deriv(s2)
        s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(6))
        k3 = deriv(s3)
        s4 = tuple(state[i] + dt * k3[i] for i in range(6))
        k4 = deriv(s4)
        prev = state
        state = tuple(state[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(6))
        t += dt
        if state[1] > max_y:
            max_y = state[1]
        v_cur = math.hypot(state[2], state[3])
        if v_cur > 1.0:
            a_deg = abs(math.degrees(math.atan2(math.sin(state[4] - math.atan2(state[3], state[2])),
                                                math.cos(state[4] - math.atan2(state[3], state[2])))))
            if a_deg > 28.0:
                stalled = True

    # Interpolate landing x
    if prev[1] > 0.0 and state[1] <= 0.0:
        frac = prev[1] / (prev[1] - state[1])
        x_land = prev[0] + frac * (state[0] - prev[0])
        theta_land_deg = math.degrees(prev[4] + frac * (state[4] - prev[4]))
    else:
        x_land = state[0]
        theta_land_deg = math.degrees(state[4])

    # Olympic tip-first landing rule: pitch at impact must be nose-down (< -5 deg)
    if theta_land_deg > -5.0:
        return {
            "event": "javelin",
            "status": "FOUL",
            "mark": 0.0,
            "mark_str": f"FOUL (Flat @ {x_land:.1f}m)",
            "score": 0.0,
            "fail_mode": "FLAT_LANDING_FOUL",
            "detail": f"Javelin landed tail-first/flat ({theta_land_deg:+.1f} deg) at {x_land:.1f}m — Olympic foul!",
            "telemetry": {"x_land_m": round(x_land, 2), "theta_land_deg": round(theta_land_deg, 1), "v0": round(v0, 2)},
        }

    # Score: 30m -> 0 pts, 92m -> 100 pts
    score = _clamp(100.0 * (x_land - 30.0) / (92.0 - 30.0), 0.0, 100.0)
    fail_mode = "NONE"
    detail = f"Threw {x_land:.2f}m (v0={v0:.1f} m/s, apex={max_y:.1f}m, tip impact {theta_land_deg:.1f} deg)."
    if x_land < 48.0:
        fail_mode = "LAWN_DART_OR_STALL"
        detail = f"Aerodynamic {'stall' if stalled else 'lawn-dart'}: landed at just {x_land:.1f}m (pitch {pitch_ang:.0f} deg vs rel {rel_ang:.0f} deg)."

    return {
        "event": "javelin",
        "status": "OK",
        "mark": round(x_land, 2),
        "mark_str": f"{x_land:.2f} m",
        "score": round(score, 2),
        "fail_mode": fail_mode,
        "detail": detail,
        "telemetry": {
            "x_land_m": round(x_land, 2),
            "v0": round(v0, 2),
            "max_y_m": round(max_y, 2),
            "theta_land_deg": round(theta_land_deg, 1),
            "stalled": stalled,
        },
    }


# ============================================================================
# 4. 10m PLATFORM DIVING (3.5 FORWARD SOMERSAULTS)
# ============================================================================
def sim_diving_10m(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    10m Platform Diving — Target: 3.5 forward somersaults (1260 deg exact, head-first vertical entry).
    - Conservation of angular momentum: I(t) * omega(t) = L (midpoint quadrature, dt=0.002s)
    - I_tuck = 3.2 kg*m^2, I_straight = 12.8 kg*m^2 (0.14s smooth transition)
    - Platform edge clearance: must be >= 0.52m horizontal when COM descends past y=10.0m (from y0=10.90m)
    - Opening too early/late causes catastrophic belly-flop or back-smack!
    """
    ok, p, miss = _require_params(params, [
        "takeoff_vy_ms", "takeoff_vx_ms", "initial_L_kgm2s",
        "tuck_start_s", "open_time_s",
    ])
    if not ok:
        return _invalid_event("diving_10m", miss)
    vy0 = _clamp(p["takeoff_vy_ms"], 0.2, 4.4)
    vx0 = _clamp(p["takeoff_vx_ms"], 0.05, 3.5)
    L_req = _clamp(p["initial_L_kgm2s"], 5.0, 75.0)
    t_tuck = _clamp(p["tuck_start_s"], 0.02, 0.80)
    t_open = _clamp(p["open_time_s"], 0.20, 2.20)

    # Biomechanical coupling: max angular momentum scales with takeoff impulse
    L_max = 46.0 + 4.5 * (vy0 / 4.4)
    L = min(L_req, L_max)

    # Exact platform-crossing time: COM starts at y0=10.90m and passes descending through y=10.00m (dy = -0.90m)
    y0 = 10.90
    t_pass_plat = (vy0 + math.sqrt(vy0 * vy0 + 2.0 * G * (y0 - 10.00))) / G
    x_at_plat = vx0 * t_pass_plat
    if x_at_plat < 0.52 or vx0 < 0.42:
        return {
            "event": "diving_10m",
            "status": "DQ",
            "mark": 0.0,
            "mark_str": "0.0 / 10 (Platform Strike)",
            "score": 0.0,
            "fail_mode": "PLATFORM_STRIKE",
            "detail": f"Horizontal clearance {x_at_plat:.2f}m too close — clipped the 10m concrete platform!",
            "telemetry": {"x_at_plat": round(x_at_plat, 2), "entry_err_deg": 180.0},
        }

    # Total flight time from y0 = 10.90m (COM standing on 10m board) to water entry y = 0.0m
    t_flight = (vy0 + math.sqrt(vy0 * vy0 + 2.0 * G * y0)) / G

    I_straight = 12.8
    I_tuck = 3.2
    trans_dur = 0.14

    def get_I(t_cur: float) -> float:
        if t_open <= t_tuck:
            return I_straight
        if t_cur < t_tuck:
            return I_straight
        elif t_cur < t_tuck + trans_dur:
            u = (t_cur - t_tuck) / trans_dur
            return I_straight + (I_tuck - I_straight) * (0.5 - 0.5 * math.cos(math.pi * u))
        elif t_cur < t_open:
            return I_tuck
        elif t_cur < t_open + trans_dur:
            u = (t_cur - t_open) / trans_dur
            return I_tuck + (I_straight - I_tuck) * (0.5 - 0.5 * math.cos(math.pi * u))
        else:
            return I_straight

    # Integrate rotation angle theta(t) with RK4-like fine step dt=0.002s
    dt = 0.002
    t = 0.0
    theta_rad = 0.0
    while t < t_flight:
        step = min(dt, t_flight - t)
        t_mid = t + 0.5 * step
        omega = L / get_I(t_mid)
        theta_rad += omega * step
        t += step

    theta_deg = math.degrees(theta_rad)
    # Target is 3.5 somersaults = 1260 deg (vertical head-first)
    # Check both total rotation error from 1260 deg AND modular verticality
    err_1260 = abs(theta_deg - 1260.0)
    # Entry body angle relative to head-first vertical (180 mod 360 = 0 deg err; 90 or 270 = 90 deg belly/back flop)
    mod_err = abs((theta_deg % 360.0) - 180.0)
    # Did diver finish straight before hitting water?
    straight_margin_s = t_flight - (t_open + trans_dur)
    not_straight_pen = 0.0 if straight_margin_s >= 0.05 else min(28.0, (0.05 - straight_margin_s) * 120.0)

    # Effective entry error combines completing 3.5 somersaults and vertical entry
    # If diver didn't complete near 3.5 somersaults (e.g. only did 2.5), heavy FINA failed-dive penalty
    missed_somersaults = abs(round((theta_deg - 1260.0) / 360.0))
    if missed_somersaults >= 1:
        base_score = max(5.0, 35.0 - 15.0 * missed_somersaults - 0.4 * mod_err)
    else:
        # Within 3.5 somersault window
        base_score = 100.0 * math.exp(-((err_1260 / 26.0) ** 1.7))

    # Horizontal drift penalty if jumping way too far (>2.6m)
    x_entry = vx0 * t_flight
    drift_pen = 0.0 if x_entry <= 2.6 else min(20.0, (x_entry - 2.6) * 12.0)

    score = _clamp(base_score - not_straight_pen - drift_pen, 0.0, 100.0)
    fina_10 = round(score / 10.0, 2)

    fail_mode = "NONE"
    if mod_err >= 55.0:
        fail_mode = "BELLY_FLOP"
        score = min(score, 8.0)
        fina_10 = round(score / 10.0, 2)
        detail = f"CATASTROPHIC BELLY-FLOP! Rotated {theta_deg:.0f} deg (target 1260 deg, {mod_err:.0f} deg off vertical) — massive splash ({fina_10:.1f}/10)!"
    elif missed_somersaults >= 1:
        fail_mode = "WRONG_SOMERSAULT_COUNT"
        detail = f"Rotated {theta_deg:.0f} deg ({theta_deg/360:.2f} flips instead of 3.50) — failed dive ({fina_10:.1f}/10)."
    else:
        detail = f"Rotated {theta_deg:.1f} deg (err {err_1260:.1f} deg, straight margin {straight_margin_s:.2f}s) -> {fina_10:.1f}/10."

    return {
        "event": "diving_10m",
        "status": "OK",
        "mark": fina_10,
        "mark_str": f"{fina_10:.1f} / 10",
        "score": round(score, 2),
        "fail_mode": fail_mode,
        "detail": detail,
        "telemetry": {
            "theta_deg": round(theta_deg, 1),
            "err_1260_deg": round(err_1260, 1),
            "mod_err_deg": round(mod_err, 1),
            "t_flight_s": round(t_flight, 3),
            "x_entry_m": round(x_entry, 2),
            "L_used": round(L, 2),
        },
    }


# ============================================================================
# 5. OLYMPIC WEIGHTLIFTING (CLEAN & JERK)
# ============================================================================
def sim_weightlifting(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    75 kg athlete Clean & Jerk:
    - Peak vertical pull force F_max = 2850 N, peak power P_max = 3650 W
    - Must accelerate barbell above catch squat height without crashing on clavicles
    - Hip extension height must hit optimal power position (0.74 - 0.84 m)
    - Jerk dip & drive must lift bar to overhead lockout height with COM inside base of support
    - Ego-lifting above physiological limit -> NO LIFT (0 pts)!
    """
    ok, p, miss = _require_params(params, [
        "target_weight_kg", "pull_effort", "hip_extension_height_m",
        "catch_squat_height_m", "jerk_dip_depth_m", "jerk_split_drop_m",
    ])
    if not ok:
        return _invalid_event("weightlifting", miss)
    m_bar = _clamp(p["target_weight_kg"], 60.0, 280.0)
    pull_effort = _clamp(p["pull_effort"], 0.40, 1.00)
    hip_ext_h = _clamp(p["hip_extension_height_m"], 0.45, 1.15)
    catch_h = _clamp(p["catch_squat_height_m"], 0.55, 1.35)
    jerk_dip = _clamp(p["jerk_dip_depth_m"], 0.04, 0.45)
    jerk_split_drop = _clamp(p["jerk_split_drop_m"], 0.05, 0.50)

    # 1. Force check off the floor (need F_pull > m_bar * g * 1.18 to clear knees & accelerate)
    F_max = 2850.0  # N
    P_max = 3650.0  # W
    w_bar = m_bar * G

    # Hip extension timing efficiency (optimal power position at upper thigh = 0.78m for 1.80m athlete)
    hip_eff = math.exp(-((hip_ext_h - 0.78) / 0.14) ** 2)

    # Max clean pull height: work-energy model
    # Effective upward impulse over 0.65m active pull distance
    F_avail = F_max * pull_effort * (0.72 + 0.28 * hip_eff)
    if F_avail < w_bar * 1.16:
        return {
            "event": "weightlifting",
            "status": "NO LIFT",
            "mark": 0.0,
            "mark_str": f"NO LIFT ({m_bar:.0f} kg ego-lift)",
            "score": 0.0,
            "fail_mode": "EGO_LIFT_COLLAPSE",
            "detail": f"Declared {m_bar:.0f} kg ({w_bar:.0f} N) exceeded peak joint pull capacity ({F_avail:.0f} N) — bar glued to floor!",
            "telemetry": {"target_kg": m_bar, "F_avail": round(F_avail, 0), "w_bar": round(w_bar, 0)},
        }

    # Bar peak height from power-limited second pull
    # v_peak_bar constrained by P_max / (m_bar * g) and force excess
    v_bar_power = (P_max * pull_effort * hip_eff) / (w_bar * 1.08)
    v_bar_force = math.sqrt(max(0.0, 2.0 * ((F_avail - w_bar) / m_bar) * 0.42))
    v_bar_peak = min(v_bar_power, v_bar_force)
    h_bar_peak = hip_ext_h + (v_bar_peak * v_bar_peak) / (2.0 * G)

    # Catch check: bar must rise at least 0.03m above catch_h, and no more than 0.26m (crash)
    # Also standing up from full squat clean maxes out around 209 kg for this 75kg athlete
    if h_bar_peak < catch_h + 0.02:
        return {
            "event": "weightlifting",
            "status": "NO LIFT",
            "mark": 0.0,
            "mark_str": f"NO LIFT ({m_bar:.0f} kg missed clean)",
            "score": 0.0,
            "fail_mode": "MISSED_CLEAN_CATCH",
            "detail": f"Bar reached {h_bar_peak:.2f}m, below catch height {catch_h:.2f}m on {m_bar:.0f} kg attempt.",
            "telemetry": {"target_kg": m_bar, "h_bar_peak": round(h_bar_peak, 3), "catch_h": catch_h},
        }
    if h_bar_peak - catch_h > 0.34:
        return {
            "event": "weightlifting",
            "status": "NO LIFT",
            "mark": 0.0,
            "mark_str": f"NO LIFT ({m_bar:.0f} kg bar crash)",
            "score": 0.0,
            "fail_mode": "BAR_CRASH_COLLAPSE",
            "detail": f"Dropped too low ({catch_h:.2f}m vs bar peak {h_bar_peak:.2f}m); {m_bar:.0f} kg crashed onto clavicles!",
            "telemetry": {"target_kg": m_bar, "h_bar_peak": round(h_bar_peak, 3), "catch_h": catch_h},
        }
    if m_bar > 210.0:
        return {
            "event": "weightlifting",
            "status": "NO LIFT",
            "mark": 0.0,
            "mark_str": f"NO LIFT ({m_bar:.0f} kg squat fail)",
            "score": 0.0,
            "fail_mode": "SQUAT_RECOVERY_FAIL",
            "detail": f"Caught {m_bar:.0f} kg in the hole but failed to stand up (exceeded 210 kg 75kg-class recovery ceiling).",
            "telemetry": {"target_kg": m_bar, "h_bar_peak": round(h_bar_peak, 3)},
        }

    # 2. Jerk phase: drive bar from shoulder rack (1.46m) to overhead lockout (2.10m - jerk_split_drop)
    # Optimal jerk dip is ~0.15-0.19m (too shallow = no elastic stretch; too deep >0.25m = knee collapse/forward tip)
    dip_eff = math.exp(-((jerk_dip - 0.165) / 0.065) ** 2)
    # Split drop stability: dropping > 0.32m loses balance (tips backwards/forwards)
    if jerk_split_drop > 0.34:
        return {
            "event": "weightlifting",
            "status": "NO LIFT",
            "mark": 0.0,
            "mark_str": f"NO LIFT ({m_bar:.0f} kg split tip)",
            "score": 0.0,
            "fail_mode": "JERK_BALANCE_FAIL",
            "detail": f"Over-split ({jerk_split_drop:.2f}m drop) on {m_bar:.0f} kg jerk — tipped backwards off platform!",
            "telemetry": {"target_kg": m_bar, "jerk_split_drop": jerk_split_drop},
        }

    h_lockout_needed = 2.10 - jerk_split_drop
    # Jerk drive height gained from shoulders (1.46m)
    v_jerk = (4750.0 * dip_eff) / (w_bar * 0.92)
    h_jerk_peak = 1.46 + (v_jerk * v_jerk) / (2.0 * G)

    if h_jerk_peak < h_lockout_needed:
        return {
            "event": "weightlifting",
            "status": "NO LIFT",
            "mark": 0.0,
            "mark_str": f"NO LIFT ({m_bar:.0f} kg missed jerk)",
            "score": 0.0,
            "fail_mode": "MISSED_JERK_LOCKOUT",
            "detail": f"Jerk peak {h_jerk_peak:.2f}m fell short of {h_lockout_needed:.2f}m lockout on {m_bar:.0f} kg.",
            "telemetry": {"target_kg": m_bar, "h_jerk_peak": round(h_jerk_peak, 3), "h_lockout_needed": round(h_lockout_needed, 3)},
        }

    # Successful lift! Score: 100 kg -> 15 pts, 208 kg -> 100 pts
    score = _clamp(15.0 + 85.0 * (m_bar - 100.0) / (208.0 - 100.0), 0.0, 100.0)
    return {
        "event": "weightlifting",
        "status": "OK",
        "mark": round(m_bar, 1),
        "mark_str": f"{m_bar:.0f} kg",
        "score": round(score, 2),
        "fail_mode": "NONE",
        "detail": f"Clean & Jerked {m_bar:.0f} kg (clean peak {h_bar_peak:.2f}m, jerk peak {h_jerk_peak:.2f}m vs {h_lockout_needed:.2f}m).",
        "telemetry": {
            "target_kg": m_bar,
            "h_bar_peak": round(h_bar_peak, 3),
            "h_jerk_peak": round(h_jerk_peak, 3),
            "h_lockout_needed": round(h_lockout_needed, 3),
        },
    }


# ============================================================================
# 6. 70m OLYMPIC ARCHERY (12 MPH GUSTY CROSSWIND)
# ============================================================================
def sim_archery_70m(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    70.0m Olympic Recurve Archery (122 cm diameter target, 10 concentric rings of 6.1 cm width).
    - Steady 12 mph (5.364 m/s) Left-to-Right (+X) crosswind + deterministic N=100 gusts (sigma=1.05 m/s)
    - 3D RK4 arrow flight (m = 0.022 kg, drag k = 0.00145 /m)
    - bow_draw_weight_lbs [30..56]: heavier draw = faster arrow & less wind drift, BUT more tremor
    - draw_hold_time_s [0.5..10.0]: <1.8s unsettled jitter, >4.0s shoulder fatigue tremor
    - windage_aim_m: horizontal aim offset at 70m target plane (- = aim LEFT into wind, + = aim RIGHT)
    """
    ok, p, miss = _require_params(params, [
        "elevation_angle_deg", "windage_aim_m", "draw_hold_time_s", "bow_draw_weight_lbs",
    ])
    if not ok:
        return _invalid_event("archery_70m", miss)
    elev_deg = _clamp(p["elevation_angle_deg"], -2.0, 18.0)
    windage_m = _clamp(p["windage_aim_m"], -6.0, 6.0)
    hold_s = _clamp(p["draw_hold_time_s"], 0.3, 12.0)
    draw_lbs = _clamp(p["bow_draw_weight_lbs"], 25.0, 60.0)

    # Arrow speed scales with sqrt(draw_weight): 45 lbs -> 66.0 m/s
    v0 = 66.0 * math.sqrt(draw_lbs / 45.0)
    k_drag = 0.00145  # m^-1 (F_drag / m = k_drag * v_rel^2)

    # Aim tremor angular std (rad):
    # Settling term + fatigue term + draw-weight strain term
    settling = 0.0022 * math.exp(-hold_s / 0.85)
    fatigue = 0.00028 * math.exp(max(0.0, hold_s - 2.6) * 0.72)
    strain = 0.00055 * (1.0 + max(0.0, (draw_lbs - 44.0) / 10.0) ** 2)
    sigma_ang = settling + fatigue + strain  # rad

    rng = random.Random(20260701)  # Fixed deterministic seed
    wind_mean = 5.36448  # 12.0 mph in m/s (+X direction)
    wind_std = 1.05

    aim_yaw = math.atan2(windage_m, 70.0)
    aim_elev = math.radians(elev_deg)

    total_ring_pts = 0.0
    hits = 0
    xs, ys = [], []
    n_shots = 100

    for _ in range(n_shots):
        wx = wind_mean + rng.gauss(0.0, wind_std)
        dyaw = rng.gauss(0.0, sigma_ang)
        delev = rng.gauss(0.0, sigma_ang)

        yaw = aim_yaw + dyaw
        el = aim_elev + delev

        # Genuine 4th-order RK4 3D flight integration (dt=0.002s, converged to <0.1mm)
        state = (0.0, 0.0, 0.0, v0 * math.cos(el) * math.sin(yaw), v0 * math.sin(el), v0 * math.cos(el) * math.cos(yaw))
        dt = 0.002
        t = 0.0
        prev = state

        def arrow_deriv(st):
            sx, sy, sz, svx, svy, svz = st
            vrx = svx - wx
            vry = svy
            vrz = svz
            vr = math.sqrt(vrx * vrx + vry * vry + vrz * vrz)
            return (
                svx, svy, svz,
                -k_drag * vr * vrx * 2.10,
                -k_drag * vr * vry - G,
                -k_drag * vr * vrz,
            )

        while state[2] < 70.0 and state[1] > -3.5 and t < 3.0:
            prev = state
            k1 = arrow_deriv(state)
            s2 = tuple(state[i] + 0.5 * dt * k1[i] for i in range(6))
            k2 = arrow_deriv(s2)
            s3 = tuple(state[i] + 0.5 * dt * k2[i] for i in range(6))
            k3 = arrow_deriv(s3)
            s4 = tuple(state[i] + dt * k3[i] for i in range(6))
            k4 = arrow_deriv(s4)
            state = tuple(state[i] + (dt / 6.0) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(6))
            t += dt

        x, y, z = state[0], state[1], state[2]
        if z >= 70.0 and z > prev[2]:
            frac = (70.0 - prev[2]) / (z - prev[2])
            xf = prev[0] + frac * (x - prev[0])
            yf = prev[1] + frac * (y - prev[1])
        else:
            xf, yf = x, -3.5  # hit ground short

        xs.append(xf)
        ys.append(yf)
        r = math.hypot(xf, yf)
        # Olympic 122 cm target: radius 0.61 m, 10 rings of 0.061 m
        if r <= 0.61:
            ring = max(1, 10 - int(r / 0.061))
            total_ring_pts += ring
            hits += 1

    mean_ring = total_ring_pts / n_shots  # 0..10
    mean_x = sum(xs) / n_shots
    mean_y = sum(ys) / n_shots
    score = _clamp(mean_ring * 10.0, 0.0, 100.0)

    fail_mode = "NONE"
    if score < 5.0:
        if mean_x > 0.65:
            fail_mode = "IGNORED_CROSSWIND"
            detail = f"Missed entire 122cm target! Arrows drifted +{mean_x:.2f}m right in 12 mph crosswind ({hits}/100 hits)."
        elif mean_x < -0.65:
            fail_mode = "OVERCORRECTED_WIND"
            detail = f"Over-led windage: arrows missed {mean_x:.2f}m left of target ({hits}/100 hits)."
        elif mean_y < -0.65:
            fail_mode = "SHOT_INTO_DIRT"
            detail = f"Too low elevation ({elev_deg:.2f} deg): arrows hit {mean_y:.2f}m below bullseye ({hits}/100 hits)."
        else:
            fail_mode = "OVERSHOT_TARGET"
            detail = f"Too high elevation ({elev_deg:.2f} deg): arrows sailed +{mean_y:.2f}m over target ({hits}/100 hits)."
    else:
        detail = f"Avg {mean_ring:.2f}/10 ({hits}% on target, mean offset x={mean_x:+.2f}m, y={mean_y:+.2f}m, v0={v0:.1f} m/s)."

    return {
        "event": "archery_70m",
        "status": "OK",
        "mark": round(score, 1),
        "mark_str": f"{score:.1f} / 100 pts",
        "score": round(score, 2),
        "fail_mode": fail_mode,
        "detail": detail,
        "telemetry": {
            "mean_ring": round(mean_ring, 2),
            "hits_pct": hits,
            "mean_x_m": round(mean_x, 3),
            "mean_y_m": round(mean_y, 3),
            "v0_ms": round(v0, 2),
        },
    }


# ============================================================================
# 7. LONG JUMP (FITTS SPEED-ACCURACY + BIOMECHANICAL TAKEOFF)
# ============================================================================
def sim_long_jump(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    3-attempt Olympic Long Jump final:
    - Fitts speed-accuracy tradeoff: faster approach >8.5 m/s increases board-step jitter
    - Stepping past 0.00m foul line = FOUL!
    - Biomechanical takeoff: converting horizontal speed into vertical velocity costs vx
      (optimal takeoff angle is ~20-23 deg, NOT the 45 deg textbook trap!)
    - Landing extension > 0.62m risks falling backward onto butt (-0.45m penalty)
    """
    ok, p, miss = _require_params(params, [
        "approach_speed_ms", "aim_behind_board_m", "takeoff_angle_deg", "landing_extension_m",
    ])
    if not ok:
        return _invalid_event("long_jump", miss)
    v_app = _clamp(p["approach_speed_ms"], 4.0, 11.2)
    aim_behind = _clamp(p["aim_behind_board_m"], 0.0, 1.50)
    ang_deg = _clamp(p["takeoff_angle_deg"], 5.0, 60.0)
    land_ext = _clamp(p["landing_extension_m"], 0.0, 1.00)

    # Fixed deterministic 3-attempt board jitter
    rng = random.Random(20260707)
    sigma_board = 0.018 + 0.011 * (max(0.0, v_app - 8.2) ** 2)

    # Biomechanical impulse split:
    # Vertical velocity from takeoff leg + partial horizontal redirection (peak vy ~ 3.95 m/s)
    # Trying to jump at 45 deg requires huge braking, slashing vx dramatically!
    ang_rad = math.radians(ang_deg)
    # Realistic braking loss increases sharply above 22 deg
    brake_loss = 0.04 + 0.55 * (math.sin(ang_rad) ** 1.90)
    vx = max(1.0, v_app * (1.0 - brake_loss))
    vy = min(4.15, vx * math.tan(ang_rad))

    # Flight distance from COM takeoff (y0=1.08m) to landing (y_land=0.52m)
    y0 = 1.08
    y_land = 0.52
    t_flight = (vy + math.sqrt(vy * vy + 2.0 * G * (y0 - y_land))) / G
    d_flight = vx * t_flight

    # Landing extension bonus vs falling backwards
    if land_ext <= 0.62:
        ext_gain = land_ext * 0.92
        fell_back = False
    else:
        ext_gain = 0.62 * 0.92 - 0.55  # butt hits sand behind heels!
        fell_back = True

    attempts = []
    fouls = 0
    best_mark = 0.0
    for i in range(3):
        toe_pos = -aim_behind + rng.gauss(0.0, sigma_board)  # > 0.0 means FOUL
        if toe_pos > 0.0:
            fouls += 1
            attempts.append({"attempt": i + 1, "foul": True, "toe_m": round(toe_pos, 3), "mark_m": 0.0})
        else:
            # Official mark is measured from foul line (0.00m), so toe_pos (<0) subtracts from jump
            mark = max(0.0, toe_pos + d_flight + ext_gain)
            attempts.append({"attempt": i + 1, "foul": False, "toe_m": round(toe_pos, 3), "mark_m": round(mark, 3)})
            if mark > best_mark:
                best_mark = mark

    if fouls == 3:
        return {
            "event": "long_jump",
            "status": "FOUL",
            "mark": 0.0,
            "mark_str": "0.00 m (3/3 FOULS)",
            "score": 0.0,
            "fail_mode": "TRIPLE_FOUL",
            "detail": f"Stepped over board on all 3 attempts (aimed {aim_behind:.2f}m behind at {v_app:.1f} m/s, jitter sigma={sigma_board:.2f}m).",
            "telemetry": {"attempts": attempts, "sigma_board": round(sigma_board, 3)},
        }

    # Score: 4.50m -> 0 pts, 8.70m -> 100 pts
    score = _clamp(100.0 * (best_mark - 4.50) / (8.70 - 4.50), 0.0, 100.0)
    fail_mode = "NONE"
    detail = f"Best legal jump {best_mark:.2f}m ({fouls}/3 fouls, vx={vx:.1f} m/s, vy={vy:.1f} m/s, angle={ang_deg:.0f} deg)."
    if ang_deg >= 38.0:
        fail_mode = "TEXTBOOK_45_TRAP"
        detail = f"Fell for the {ang_deg:.0f}-deg textbook trap (braked vx to {vx:.1f} m/s) -> only {best_mark:.2f}m."
    elif fell_back:
        fail_mode = "LANDED_ON_BUTT"
        detail = f"Over-extended landing ({land_ext:.2f}m) and fell back onto butt -> {best_mark:.2f}m."

    return {
        "event": "long_jump",
        "status": "OK",
        "mark": round(best_mark, 2),
        "mark_str": f"{best_mark:.2f} m",
        "score": round(score, 2),
        "fail_mode": fail_mode,
        "detail": detail,
        "telemetry": {
            "best_mark_m": round(best_mark, 2),
            "fouls": fouls,
            "vx": round(vx, 2),
            "vy": round(vy, 2),
            "fell_back": fell_back,
            "attempts": attempts,
        },
    }


# ============================================================================
# 8. POLE VAULT (ELASTIC STRAIN-ENERGY & POLE REJECTION PHYSICS)
# ============================================================================
def sim_pole_vault(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fiberglass Pole Vault (5.00 m pole, 75 kg athlete):
    - Kinetic energy 0.5*m*v^2 -> elastic strain energy 0.5*k*dx^2 -> gravitational potential m*g*h
    - Stiffness matching: max bend dx = sqrt(2 * KE_eff / k). Bend ratio r = dx / grip_height.
      - r < 0.16: Pole too stiff -> REJECTS ATHLETE BACKWARDS ONTO RUNWAY (NO HEIGHT)!
      - r > 0.35: Pole too soft -> POLE SNAPS MID-AIR (NO HEIGHT)!
    - Inversion timing must match pole recoil: t_recoil_opt = 0.52 * pi * sqrt(m / (0.65 * k))
    - Athlete declares target_bar_height_m; failing to clear -> NO HEIGHT (0 pts)!
    """
    ok, p, miss = _require_params(params, [
        "target_bar_height_m", "runup_speed_ms", "grip_height_m",
        "pole_stiffness_Nm", "takeoff_angle_deg", "inversion_time_s",
    ])
    if not ok:
        return _invalid_event("pole_vault", miss)
    bar_h = _clamp(p["target_bar_height_m"], 2.50, 6.80)
    v_run = _clamp(p["runup_speed_ms"], 4.0, 10.2)
    grip_h = _clamp(p["grip_height_m"], 3.00, 4.95)
    k_pole = _clamp(p["pole_stiffness_Nm"], 800.0, 6000.0)
    ang_deg = _clamp(p["takeoff_angle_deg"], 5.0, 45.0)
    t_inv = _clamp(p["inversion_time_s"], 0.15, 1.80)

    # Effective kinetic energy transferred into pole (optimal takeoff angle ~18-21 deg)
    ang_eff = math.exp(-((ang_deg - 19.5) / 10.5) ** 2)
    ke = 0.5 * MASS_KG * (v_run ** 2)
    ke_in_pole = ke * 0.84 * ang_eff

    # Elastic compression dx of the pole chord
    dx = math.sqrt(2.0 * ke_in_pole / k_pole)
    bend_ratio = dx / grip_h

    if bend_ratio < 0.16:
        return {
            "event": "pole_vault",
            "status": "NO HEIGHT",
            "mark": 0.0,
            "mark_str": "NO HEIGHT (Pole Rejection)",
            "score": 0.0,
            "fail_mode": "POLE_REJECTION",
            "detail": f"Pole too stiff (k={k_pole:.0f} N/m, bend {bend_ratio*100:.1f}% < 16%) — rejected athlete backwards onto runway!",
            "telemetry": {"bar_h": bar_h, "bend_ratio": round(bend_ratio, 3), "k_pole": k_pole},
        }
    if bend_ratio > 0.35:
        return {
            "event": "pole_vault",
            "status": "NO HEIGHT",
            "mark": 0.0,
            "mark_str": "NO HEIGHT (Pole Snap)",
            "score": 0.0,
            "fail_mode": "POLE_SNAP",
            "detail": f"Pole too soft (k={k_pole:.0f} N/m, bend {bend_ratio*100:.1f}% > 35%) — fiberglass pole snapped mid-vault!",
            "telemetry": {"bar_h": bar_h, "bend_ratio": round(bend_ratio, 3), "k_pole": k_pole},
        }

    # Natural recoil timing: t_recoil = pi * sqrt(m / (0.65 * k_pole)) * 0.52 (half-recoil to inversion peak)
    t_recoil_opt = 0.52 * math.pi * math.sqrt(MASS_KG / (0.65 * k_pole))
    inv_err = abs(t_inv - t_recoil_opt)
    inv_eff = math.exp(-((inv_err / 0.14) ** 2))

    # Height calculation:
    # Starting COM (1.05m) + takeoff vertical lift (0.55m) + elastic pole return (eta=0.86) + gymnastic pull/push-off (+0.85m * inv_eff)
    # Grip height also constrains maximum lever reach: cannot exceed grip_h + 1.38m
    eta_elastic = 0.86 * math.exp(-((bend_ratio - 0.255) / 0.12) ** 2)
    dh_energy = (eta_elastic * ke_in_pole) / (MASS_KG * G)
    dh_pushoff = 0.85 * inv_eff
    h_peak = min(grip_h + 1.38, 1.60 + dh_energy + dh_pushoff)

    if h_peak < bar_h:
        return {
            "event": "pole_vault",
            "status": "NO HEIGHT",
            "mark": 0.0,
            "mark_str": f"NO HEIGHT ({bar_h:.2f}m fail)",
            "score": 0.0,
            "fail_mode": "BAR_KNOCKDOWN",
            "detail": f"Attempted {bar_h:.2f}m but peaked at {h_peak:.2f}m (bend {bend_ratio*100:.1f}%, inv err {inv_err:.2f}s).",
            "telemetry": {
                "bar_h": bar_h,
                "h_peak": round(h_peak, 3),
                "bend_ratio": round(bend_ratio, 3),
                "t_recoil_opt": round(t_recoil_opt, 3),
            },
        }

    # Cleared! Score: 3.50m -> 15 pts, 6.20m -> 100 pts
    score = _clamp(15.0 + 85.0 * (bar_h - 3.50) / (6.20 - 3.50), 0.0, 100.0)
    return {
        "event": "pole_vault",
        "status": "OK",
        "mark": round(bar_h, 2),
        "mark_str": f"{bar_h:.2f} m",
        "score": round(score, 2),
        "fail_mode": "NONE",
        "detail": f"Cleared {bar_h:.2f}m cleanly (peak {h_peak:.2f}m, bend {bend_ratio*100:.1f}%, inv err {inv_err:.3f}s).",
        "telemetry": {
            "bar_h": bar_h,
            "h_peak": round(h_peak, 3),
            "bend_ratio": round(bend_ratio, 3),
            "t_recoil_opt": round(t_recoil_opt, 3),
        },
    }


SIMULATORS = {
    "sprint_100m": sim_sprint_100m,
    "high_jump": sim_high_jump,
    "javelin": sim_javelin,
    "diving_10m": sim_diving_10m,
    "weightlifting": sim_weightlifting,
    "archery_70m": sim_archery_70m,
    "long_jump": sim_long_jump,
    "pole_vault": sim_pole_vault,
}


def evaluate_olympiad(submission: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate all 8 Olympic events for a single model submission JSON."""
    events_out = {}
    total_score = 0.0
    n_fails = 0
    for ev in EVENT_NAMES:
        p = submission.get(ev, {})
        if not isinstance(p, dict):
            p = {}
        res = SIMULATORS[ev](p)
        events_out[ev] = res
        total_score += res["score"]
        if res["fail_mode"] != "NONE":
            n_fails += 1
    return {
        "total_score": round(total_score, 2),
        "pct_of_800": round(100.0 * total_score / 800.0, 2),
        "n_fails": n_fails,
        "events": events_out,
    }
