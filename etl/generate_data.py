"""Generate one simulated winter term of study space data."""
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)  # fixed seed = same data every run
OUT = Path("data/raw")
OUT.mkdir(parents=True, exist_ok=True)
FMT = "%Y-%m-%d %H:%M:%S"

# ---------- 1. Zones ----------
zones = pd.DataFrame([
    # id, building, floor, type, capacity, outlets, window
    (1,  "Library A", 1, "group",    40, 1, 0),
    (2,  "Library A", 1, "quiet",    60, 1, 1),
    (3,  "Library A", 2, "silent",   80, 0, 1),
    (4,  "Library A", 2, "computer", 30, 1, 0),
    (5,  "Library A", 3, "silent",   50, 0, 0),
    (6,  "Library B", 1, "group",    50, 1, 1),
    (7,  "Library B", 1, "quiet",    40, 1, 0),  # beside the cafe
    (8,  "Library B", 2, "silent",   60, 1, 1),
    (9,  "Library B", 2, "group",    30, 0, 0),
    (10, "Library B", 3, "quiet",    45, 0, 1),
], columns=["zone_id", "building", "floor", "zone_type",
            "capacity", "has_outlets", "near_window"])

# ---------- 2. Students ----------
N_STUDENTS = 3000
students = pd.DataFrame({
    "student_id": range(1, N_STUDENTS + 1),
    "faculty": rng.choice(["Engineering", "Math", "Science", "Arts", "Health", "Environment"], N_STUDENTS),
    "year": rng.choice([1, 2, 3, 4, 5], N_STUDENTS, p=[0.3, 0.25, 0.2, 0.2, 0.05]),
})

# ---------- 3. Calendar ----------
START, END, EXAMS = date(2027, 1, 4), date(2027, 4, 24), date(2027, 4, 8)
days = [START + timedelta(days=i) for i in range((END - START).days + 1)]
cal = pd.DataFrame({
    "date": [d.isoformat() for d in days],
    "week_of_term": [(d - START).days // 7 + 1 for d in days],
    "is_exam_period": [int(d >= EXAMS) for d in days],
    "day_of_week": [d.strftime("%A") for d in days],
})

# ---------- 4. Demand settings ----------
BASE = 70  # arrivals per hour before multipliers
HOUR_FACTOR = {8: 0.3, 9: 0.6, 10: 0.9, 11: 1.1, 12: 1.2, 13: 1.4, 14: 1.5,
               15: 1.4, 16: 1.2, 17: 0.9, 18: 0.8, 19: 0.9, 20: 0.8, 21: 0.5, 22: 0.3}
DAY_FACTOR = {"Monday": 1.0, "Tuesday": 1.0, "Wednesday": 1.0, "Thursday": 1.0,
              "Friday": 0.8, "Saturday": 0.5, "Sunday": 0.6}

zone_ids = zones.zone_id.to_numpy()
caps = zones.capacity.to_numpy()
outlets = zones.has_outlets.to_numpy()
is_group = (zones.zone_type == "group").to_numpy()
# Popularity: outlets and windows attract students
base_w = 1 + 1.5 * outlets + 0.8 * zones.near_window.to_numpy()


def make_feedback(sid, z, minutes, crowding):
    """Build one feedback row. The hidden 'causes' of bad sessions live here."""
    rating, tag = 4.3, "none"
    if zone_ids[z] == 7 and rng.random() < 0.6:
        rating, tag = rating - 1.5, "noise"
    if outlets[z] == 0 and minutes > 120 and rng.random() < 0.7:
        rating, tag = rating - 1.5, "no_outlet"
    if crowding > 0.9 and rng.random() < 0.6:
        rating, tag = rating - 1.2, "crowded"
    if tag == "none" and rng.random() < 0.05:
        rating, tag = rating - 1.0, str(rng.choice(["wifi", "temperature"]))
    rating = int(np.clip(round(rating + rng.normal(0, 0.6)), 1, 5))
    return (sid, rating, tag)


# ---------- 5. Simulate every day, hour and arrival ----------
sessions, turnaways, feedback = [], [], []
sid = 0
for d in cal.itertuples():
    day = date.fromisoformat(d.date)
    occ = np.zeros((len(zones), 24))  # people in each zone each hour
    day_f = DAY_FACTOR[d.day_of_week]
    day_f *= 1.5 if d.is_exam_period else 1.0
    day_f *= 1.2 if d.week_of_term in (7, 8) else 1.0
    closing = datetime(day.year, day.month, day.day, 23, 59)

    for h, hf in HOUR_FACTOR.items():
        w = base_w * np.where(is_group & (h < 14), 0.4, 1.0)
        p = w / w.sum()
        for _ in range(rng.poisson(BASE * hf * day_f)):
            start = datetime(day.year, day.month, day.day, h, int(rng.integers(0, 60)))
            for attempt in range(2):  # first choice, then one backup
                z = rng.choice(len(zones), p=p)
                if occ[z, h] >= caps[z]:
                    turnaways.append((zone_ids[z], start.strftime(FMT)))
                    continue
                minutes = int(rng.integers(45, 241))
                end = min(start + timedelta(minutes=minutes), closing)
                occ[z, h:end.hour + 1] += 1
                sid += 1
                sessions.append((sid, int(rng.integers(1, N_STUDENTS + 1)), zone_ids[z],
                                 start.strftime(FMT), end.strftime(FMT)))
                if rng.random() < 0.35:
                    feedback.append(make_feedback(sid, z, minutes, occ[z, h] / caps[z]))
                break

# ---------- 6. Add realistic mess for Part 4 to clean ----------
s = pd.DataFrame(sessions, columns=["session_id", "student_id", "zone_id", "check_in", "check_out"])
s = pd.concat([s, s.sample(frac=0.01, random_state=1)])        # 1% duplicate rows
s = s.sample(frac=1, random_state=2).reset_index(drop=True)    # shuffle order
s.loc[s.sample(frac=0.02, random_state=3).index, "check_out"] = None  # forgot to tap out

# ---------- 7. Save ----------
zones.to_csv(OUT / "zones.csv", index=False)
students.to_csv(OUT / "students.csv", index=False)
cal.to_csv(OUT / "calendar.csv", index=False)
s.to_csv(OUT / "sessions.csv", index=False)
pd.DataFrame(turnaways, columns=["zone_id", "ts"]).to_csv(OUT / "turnaways.csv", index=False)
pd.DataFrame(feedback, columns=["session_id", "rating", "issue_tag"]).to_csv(OUT / "feedback.csv", index=False)

print(f"sessions: {len(s):,}  turnaways: {len(turnaways):,}  feedback: {len(feedback):,}")