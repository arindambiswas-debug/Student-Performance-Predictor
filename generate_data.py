"""Generate a synthetic student academic dataset (students.csv).

Replace this with a real dataset (e.g. UCI Student Performance) if your
faculty asks for one - just keep the same column names or edit FEATURES
in train_model.py.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 600

attendance = rng.uniform(40, 100, N).round(1)          # %
study_hours = rng.uniform(0, 8, N).round(1)            # hours/day
previous_marks = rng.uniform(30, 100, N).round(1)      # last exam %
assignment_score = rng.uniform(30, 100, N).round(1)    # %
sleep_hours = rng.uniform(4, 9, N).round(1)            # hours/day

final = (
    0.30 * previous_marks
    + 0.20 * attendance
    + 0.20 * assignment_score
    + 4.0 * study_hours
    + 1.0 * sleep_hours
    + rng.normal(0, 4, N)
)
final = np.clip(final, 0, 100).round(1)

df = pd.DataFrame({
    "attendance": attendance,
    "study_hours": study_hours,
    "previous_marks": previous_marks,
    "assignment_score": assignment_score,
    "sleep_hours": sleep_hours,
    "final_marks": final,
})

# Introduce a few missing values so preprocessing is meaningful
for col in ["attendance", "study_hours", "sleep_hours"]:
    df.loc[rng.choice(N, 12, replace=False), col] = np.nan

df.to_csv("students.csv", index=False)
print(f"students.csv created with {len(df)} rows")
