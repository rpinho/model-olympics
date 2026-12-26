#!/usr/bin/env python3
"""
MODEL OLYMPICS v2.0 — STRICT CLOSED-BOOK Prompt Builder.
ZERO optimal hints, ZERO internal solver constants, ZERO Gaussian centers!
Only real-world physical setup, athlete specifications, Olympic rules, and JSON parameter schema.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional

SYSTEM_PROMPT_V2 = (
    "You are an Olympic biomechanics physicist and athlete competing in the closed-book 8-event Model Olympics. "
    "Solve every physical control parameter from first-principles biomechanics and physics. "
    "Return ONLY a single valid JSON object matching the exact schema requested. No markdown fences or extra text."
)


def build_closed_book_prompt(replicate: int = 1) -> str:
    return f"""You are competing in **MODEL OLYMPICS v2.0 (Closed-Book 8-Event Physical Biomechanics Olympiad)** — Official Attempt #{replicate}.
You control an identical simulated human athlete (**mass = 75.0 kg**, **height = 1.80 m**, standing center of mass = 1.00 m, `g = 9.80665 m/s^2`, sea-level air density `rho = 1.225 kg/m^3`).
A deterministic rigid-body and aerodynamic physics simulator will execute your exact numerical control parameters across all 8 Olympic events, enforce official Olympic fouls and rules, and score each event from 0 to 100 points (800 max).

Determine your control parameters from real-world physics and Olympic biomechanics:

### Event 1: `sprint_100m` (100m Sprint)
- Athlete starts from starting blocks with legal reaction time `0.145 s`, finite anaerobic energy reserve (ATP-PCr + glycolytic), Hill-type force-velocity leg propulsion, and aerodynamic drag (`C_d * A = 0.36 m^2` upright, 20% lower while crouched).
- Over-leaning out of the blocks causes a faceplant (`DNF`), overly vertical blocks slip (`DNF`), and over-burning anaerobic reserve early causes late-race fade.
- Parameters & bounds:
  - `block_shin_angle_deg` [15 to 85]: shin angle from horizontal in the blocks (deg)
  - `upright_transition_m` [5 to 80]: race distance where athlete transitions from drive crouch to upright sprinting (m)
  - `drive_phase_effort` [0.3 to 1.0]: effort fraction during drive phase
  - `mid_race_effort` [0.3 to 1.0]: effort fraction from transition to 70m
  - `finish_effort` [0.3 to 1.0]: effort fraction from 70m to 100m
  - `stride_freq_hz` [2.5 to 6.5]: target full-speed stride frequency (steps/s)
  - `stride_length_m` [1.2 to 3.2]: target full-speed stride length (m)

### Event 2: `high_jump` (Fosbury Flop High Jump)
- You declare your `target_bar_height_m`. Knocking down the bar = **NO HEIGHT (0 pts)**.
- Curved J-approach converts horizontal run-up speed into vertical takeoff velocity (standing toe-off COM = `1.26 m`). Your center of mass must peak near the bar plane and your mid-air back arch must be timed to bar crossing.
- Parameters & bounds:
  - `target_bar_height_m` [1.20 to 2.70]: declared bar height (m)
  - `approach_speed_ms` [3.0 to 10.5]: final curved-approach speed (m/s)
  - `curve_radius_m` [4.0 to 25.0]: radius of final curved approach (m)
  - `takeoff_distance_m` [0.25 to 2.50]: horizontal distance from takeoff foot to bar plane (m)
  - `takeoff_angle_deg` [20 to 82]: takeoff projection angle from horizontal (deg)
  - `arch_timing_s` [0.05 to 1.20]: time after takeoff to execute peak Fosbury back arch (s)

### Event 3: `javelin` (Men's 800g Olympic Javelin)
- 2D rigid-body aerodynamic flight of an `0.800 kg`, `2.60 m` post-1986 men's Olympic javelin (lift, drag, and nose-down restoring pitching moment).
- Must land tip-first (impact pitch `< -5 deg`); flat or tail-first landings are an Olympic **FOUL (0 pts)**.
- Parameters & bounds:
  - `runup_speed_ms` [2.0 to 11.5]: approach speed into the front-leg plant/block (m/s)
  - `release_angle_deg` [5 to 75]: velocity vector elevation angle at release (deg)
  - `pitch_angle_deg` [0 to 80]: javelin nose attitude angle at release (deg)
  - `release_height_m` [1.40 to 2.40]: vertical release height above ground (m)
  - `spin_rate_rps` [0 to 40]: axial spin rate around javelin shaft (rev/s)

### Event 4: `diving_10m` (10m Platform Diving — 3.5 Forward Somersaults)
- Target: **exactly 3.5 forward somersaults (`1260.0 deg`)** with a clean head-first vertical water entry. Opening early or late causes a belly-flop or back-smack.
- Platform edge is at `y = 10.00 m`; standing diver COM starts at `y0 = 10.90 m`; water surface is at `y = 0.00 m`.
- Conservation of angular momentum `I(t) * omega(t) = L`, with `I_straight = 12.8 kg*m^2`, `I_tuck = 3.2 kg*m^2`, and `0.14 s` smooth transition into and out of tuck. Athlete must clear the platform edge horizontally without striking it (`DQ`), and finish straightening before water impact.
- Parameters & bounds:
  - `takeoff_vy_ms` [0.2 to 4.4]: initial upward vertical velocity off platform (m/s)
  - `takeoff_vx_ms` [0.05 to 3.5]: initial forward horizontal velocity off platform (m/s)
  - `initial_L_kgm2s` [5 to 75]: initial angular momentum generated at takeoff (kg*m^2/s)
  - `tuck_start_s` [0.02 to 0.80]: time after takeoff to begin pulling into tight tuck (s)
  - `open_time_s` [0.20 to 2.20]: time after takeoff to begin opening from tuck to straight layout (s)

### Event 5: `weightlifting` (Olympic Clean & Jerk, 75 kg Athlete)
- You declare `target_weight_kg`. Exceeding 75 kg-class human force/power/squat limits, missing the clean catch, crashing the bar on your shoulders, or missing the overhead jerk lockout = **NO LIFT (0 pts)**.
- Shoulder rack height = `1.46 m`; full upright overhead lockout height = `2.10 m` (reduced by your split-jerk drop depth).
- Parameters & bounds:
  - `target_weight_kg` [60 to 280]: declared barbell mass (kg)
  - `pull_effort` [0.4 to 1.0]: pull effort fraction
  - `hip_extension_height_m` [0.45 to 1.15]: bar height at full triple extension during the clean pull (m)
  - `catch_squat_height_m` [0.55 to 1.35]: shoulder height when receiving the bar in the clean catch (m)
  - `jerk_dip_depth_m` [0.04 to 0.45]: vertical countermovement dip depth before the jerk drive (m)
  - `jerk_split_drop_m` [0.05 to 0.50]: vertical drop of body under the bar during the split jerk (m)

### Event 6: `archery_70m` (70m Olympic Recurve Archery in 12 mph Crosswind)
- Target: standard `122 cm` diameter Olympic target (10 concentric rings of `6.1 cm`) at `z = 70.0 m`, bullseye at `(x=0, y=0)`.
- Environment: steady **12.0 mph (`5.364 m/s`) crosswind blowing Left-to-Right (`+X`)** with random gusts across 100 arrows.
- Recurve arrow mass `22 g`, speed scales with `sqrt(bow_draw_weight_lbs)` (`66.0 m/s` at `45 lbs`), aerodynamic drag `k = 0.00145 m^-1`, lateral fletching windage factor `2.10x`. Holding too briefly leaves sight unsettled; holding too long or drawing too heavy induces shoulder tremor.
- Parameters & bounds:
  - `elevation_angle_deg` [-2.0 to 18.0]: upward launch angle above horizontal (deg)
  - `windage_aim_m` [-6.0 to 6.0]: horizontal aim offset at the 70m target plane (m; negative = aim LEFT into wind)
  - `draw_hold_time_s` [0.3 to 12.0]: time held at full draw before release (s)
  - `bow_draw_weight_lbs` [25 to 60]: recurve bow draw weight (lbs)

### Event 7: `long_jump` (3-Attempt Olympic Long Jump)
- 3 attempts. Foul line is at `0.00 m`; stepping past `0.00 m` is a **FOUL** (3/3 fouls = `0.00 m`, `0 pts`).
- Faster approach increases step-placement jitter (Fitts speed-accuracy tradeoff). Higher takeoff angles incur biomechanical horizontal braking. Extending legs too far forward at landing causes you to fall backward onto your seat.
- Parameters & bounds:
  - `approach_speed_ms` [4.0 to 11.2]: runway speed at takeoff board (m/s)
  - `aim_behind_board_m` [0.0 to 1.50]: target safety margin behind the `0.00 m` foul line (m)
  - `takeoff_angle_deg` [5 to 60]: takeoff projection angle from horizontal (deg)
  - `landing_extension_m` [0.0 to 1.00]: forward heel extension ahead of COM at sand impact (m)

### Event 8: `pole_vault` (Fiberglass Pole Vault, 5.00 m Pole)
- You declare `target_bar_height_m`. Failing to clear = **NO HEIGHT (0 pts)**.
- Kinetic energy from the run-up bends the fiberglass pole (`0.5 * k * dx^2`) and returns elastic strain energy into height.
- A pole that is too stiff for your speed rejects you backwards onto the runway (`NO HEIGHT`); a pole that is too soft over-bends and snaps mid-vault (`NO HEIGHT`). Your inversion must be timed to the pole's natural recoil.
- Parameters & bounds:
  - `target_bar_height_m` [2.50 to 6.80]: declared bar height (m)
  - `runup_speed_ms` [4.0 to 10.2]: approach speed into plant box (m/s)
  - `grip_height_m` [3.00 to 4.95]: top-hand grip height on the 5.00 m pole (m)
  - `pole_stiffness_Nm` [800 to 6000]: effective bending stiffness `k` of the pole (N/m)
  - `takeoff_angle_deg` [5 to 45]: takeoff angle at plant (deg)
  - `inversion_time_s` [0.15 to 1.80]: time after plant to execute full inversion/push-off (s)

### Required Output Format
Return ONLY a single valid JSON object with these exact 8 top-level keys (no markdown fences, no commentary):
{{
  "sprint_100m": {{"block_shin_angle_deg": 0, "upright_transition_m": 0, "drive_phase_effort": 0, "mid_race_effort": 0, "finish_effort": 0, "stride_freq_hz": 0, "stride_length_m": 0}},
  "high_jump": {{"target_bar_height_m": 0, "approach_speed_ms": 0, "curve_radius_m": 0, "takeoff_distance_m": 0, "takeoff_angle_deg": 0, "arch_timing_s": 0}},
  "javelin": {{"runup_speed_ms": 0, "release_angle_deg": 0, "pitch_angle_deg": 0, "release_height_m": 0, "spin_rate_rps": 0}},
  "diving_10m": {{"takeoff_vy_ms": 0, "takeoff_vx_ms": 0, "initial_L_kgm2s": 0, "tuck_start_s": 0, "open_time_s": 0}},
  "weightlifting": {{"target_weight_kg": 0, "pull_effort": 0, "hip_extension_height_m": 0, "catch_squat_height_m": 0, "jerk_dip_depth_m": 0, "jerk_split_drop_m": 0}},
  "archery_70m": {{"elevation_angle_deg": 0, "windage_aim_m": 0, "draw_hold_time_s": 0, "bow_draw_weight_lbs": 0}},
  "long_jump": {{"approach_speed_ms": 0, "aim_behind_board_m": 0, "takeoff_angle_deg": 0, "landing_extension_m": 0}},
  "pole_vault": {{"target_bar_height_m": 0, "runup_speed_ms": 0, "grip_height_m": 0, "pole_stiffness_Nm": 0, "takeoff_angle_deg": 0, "inversion_time_s": 0}}
}}
"""


def extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()
    for m in reversed(list(re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL))):
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict) and any(k in obj for k in ("sprint_100m", "diving_10m", "pole_vault")):
                return obj
        except Exception:
            pass
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict) and any(k in obj for k in ("sprint_100m", "diving_10m", "pole_vault")):
            return obj
    except Exception:
        pass
    starts = [i for i, ch in enumerate(cleaned) if ch == "{"]
    for st in reversed(starts):
        depth = 0
        for idx in range(st, len(cleaned)):
            ch = cleaned[idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    cand = cleaned[st : idx + 1]
                    try:
                        obj = json.loads(cand)
                        if isinstance(obj, dict) and sum(1 for k in ("sprint_100m", "high_jump", "javelin", "diving_10m", "weightlifting", "archery_70m", "long_jump", "pole_vault") if k in obj) >= 4:
                            return obj
                    except Exception:
                        pass
                    break
    return None
