"""Data preprocessing + model training.

Steps: load CSV -> clean (fill missing values, drop duplicates/outliers)
-> split train/test -> train Linear Regression -> evaluate -> save model.
"""
import json
import joblib
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["attendance", "study_hours", "previous_marks",
            "assignment_score", "sleep_hours"]
TARGET = "final_marks"

# ---- 1. Load ----
df = pd.read_csv("students.csv")
print("Rows loaded:", len(df))
print("Missing values per column:\n", df.isna().sum(), "\n")

# ---- 2. Preprocess ----
df = df.drop_duplicates()
df = df.dropna(subset=[TARGET])
df = df[(df[TARGET] >= 0) & (df[TARGET] <= 100)]

X = df[FEATURES]
y = df[TARGET]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42)

# ---- 3. Model (imputer + scaler + linear regression in one pipeline) ----
model = Pipeline([
    ("imputer", SimpleImputer(strategy="mean")),
    ("scaler", StandardScaler()),
    ("reg", LinearRegression()),
])
model.fit(X_train, y_train)

# ---- 4. Evaluate ----
pred = model.predict(X_test)
r2 = r2_score(y_test, pred)
mae = mean_absolute_error(y_test, pred)
print(f"R2 score : {r2:.3f}")
print(f"MAE      : {mae:.2f} marks")

# ---- 5. Save ----
joblib.dump(model, "model.pkl")

coefs = dict(zip(FEATURES, model.named_steps["reg"].coef_.round(3).tolist()))
stats = {
    "r2": round(r2, 3),
    "mae": round(mae, 2),
    "n_train": len(X_train),
    "n_test": len(X_test),
    "coefficients": coefs,
    "feature_means": X.mean().round(2).to_dict(),
}
with open("model_stats.json", "w") as f:
    json.dump(stats, f, indent=2)
print("Saved model.pkl and model_stats.json")
