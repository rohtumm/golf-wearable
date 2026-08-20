import numpy as np
import matplotlib.pyplot as plt

# Synthetic data generation

def generate_synthetic_swing(
    duration_s=3.0,
    sample_rate_hz=50,
    backswing_peak_dps=150,
    downswing_peak_dps=600,
    swing_start_s=1.0,
    backswing_duration_s=0.8,
    downswing_duration_s=0.25,
    noise_std=5.0,
    seed=None,
):
    """
    Fabricate a gyro-magnitude time series shaped roughly like a golf
    swing: quiet (address) -> rise and fall (backswing) -> sharp spike
    (downswing/impact) -> quiet (finish).
 
    This is NOT physically accurate — it's just structurally swing-shaped,
    which is enough to develop and sanity-check detection logic against
    before real data exists.
 
    Returns a dict with 'time', 'gyro_mag', and the ground-truth event
    timestamps used to generate it (so you can check your detector
    against a known answer).
    """
    rng = np.random.default_rng(seed)
    n_samples = int(duration_s * sample_rate_hz)
    t = np.linspace(0, duration_s, n_samples)
 
    signal = np.zeros(n_samples)
 
    backswing_top_s = swing_start_s + backswing_duration_s
    impact_s = backswing_top_s + downswing_duration_s
 
    # Backswing: smooth rise from swing_start to backswing_top, using
    # a half-sine shape (0 -> peak -> back down partway)
    backswing_mask = (t >= swing_start_s) & (t < backswing_top_s)
    bt = (t[backswing_mask] - swing_start_s) / backswing_duration_s
    signal[backswing_mask] = backswing_peak_dps * np.sin(np.pi * bt)
 
    # Downswing: sharp rise to a much higher peak at impact, using a
    # half-sine compressed into a short window
    downswing_mask = (t >= backswing_top_s) & (t < impact_s)
    dt = (t[downswing_mask] - backswing_top_s) / downswing_duration_s
    signal[downswing_mask] = downswing_peak_dps * np.sin(np.pi * dt / 2)  # rising edge only
 
    # Follow-through: decay after impact
    follow_duration_s = 0.4
    follow_mask = (t >= impact_s) & (t < impact_s + follow_duration_s)
    ft = (t[follow_mask] - impact_s) / follow_duration_s
    signal[follow_mask] = downswing_peak_dps * (1 - ft)
 
    # Add sensor noise
    signal += rng.normal(0, noise_std, size=n_samples)
    signal = np.clip(signal, 0, None)  # gyro magnitude can't be negative
 
    return {
        "time": t,
        "gyro_mag": signal,
        "true_start_s": swing_start_s,
        "true_top_s": backswing_top_s,
        "true_impact_s": impact_s,
    }

# Swing event detection

def detect_swing_events(time, gyro_mag, quiet_threshold=30.0):
    """
    Given a gyro-magnitude time series, find three event timestamps:
    swing start, top-of-backswing, impact.
 
    Approach (simple, threshold/peak-based — good enough for a single
    isolated swing in a known window; NOT meant for continuous
    always-on detection over a long session):
 
      - start: first sample where signal rises above quiet_threshold
      - impact: the highest peak in the whole window (downswing peak
        is much higher than backswing peak by design)
      - top-of-backswing: the local peak between start and impact
 
    Returns a dict of detected timestamps, or None for any event it
    couldn't confidently find.
    """
    above_threshold = gyro_mag > quiet_threshold
    if not np.any(above_threshold):
        return {"start_s": None, "top_s": None, "impact_s": None}
 
    start_idx = np.argmax(above_threshold)  # first True
    start_s = time[start_idx]
 
    impact_idx = np.argmax(gyro_mag)
    impact_s = time[impact_idx]
 
    # Top-of-backswing is NOT a peak in angular velocity — physically,
    # it's the momentary pause where the golfer reverses direction, so
    # angular velocity dips toward a local MINIMUM between the
    # backswing's rise and the downswing's rise. Look for that dip
    # strictly between start and impact.
    between_mask = (time > start_s) & (time < impact_s)
    if np.any(between_mask):
        between_idx = np.where(between_mask)[0]
        top_idx = between_idx[np.argmin(gyro_mag[between_idx])]
        top_s = time[top_idx]
    else:
        top_s = None
 
    return {"start_s": start_s, "top_s": top_s, "impact_s": impact_s}
 

# Metric calculations

def compute_tempo_ratio(events):
    """
    Tempo ratio = backswing duration / downswing duration.
    Classic target is roughly 3:1.
    """
    if None in (events["start_s"], events["top_s"], events["impact_s"]):
        return None
    backswing_time = events["top_s"] - events["start_s"]
    downswing_time = events["impact_s"] - events["top_s"]
    if downswing_time <= 0:
        return None
    return backswing_time / downswing_time


def compute_session_consistency(tempo_ratios):
    """
    Given a list of tempo ratios across a session, return the mean and
    variance. High variance = inconsistent tempo across swings.
    """
    valid = [r for r in tempo_ratios if r is not None]
    if not valid:
        return {"mean": None, "variance": None, "n_valid": 0, "n_total": len(tempo_ratios)}
    return {
        "mean": float(np.mean(valid)),
        "variance": float(np.var(valid)),
        "n_valid": len(valid),
        "n_total": len(tempo_ratios),
    }