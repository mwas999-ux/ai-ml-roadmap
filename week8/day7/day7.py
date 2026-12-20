import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

CEAS = "data/phishing/CEAS_08.csv"
SA = "data/phishing/SpamAssasin.csv"

# ---- Part 1: TF-IDF on three tiny sentences ----
tiny = [
    "verify your password now",
    "lab session moved to thursday",
    "verify the lab session",
]
tv = TfidfVectorizer()
M = tv.fit_transform(tiny).toarray()
words = tv.get_feature_names_out()
print("PART 1: TF-IDF scores on 3 tiny sentences")
print(pd.DataFrame(M, columns=words).round(2).to_string())
print()


# ---- Part 2: real data ----
def load(path):
    df = pd.read_csv(path)
    df["text"] = (
        df["subject"].fillna("") + " " + df["body"].fillna("").astype(str).str[:3000]
    )
    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df.dropna(subset=["label"])
    return df["text"].values, df["label"].astype(int).values


def scorecard(name, y, pred):
    spam, ham = y == 1, y == 0
    missed = ((pred == 0) & spam).sum() / spam.sum() * 10000
    fa = ((pred == 1) & ham).sum() / ham.sum() * 10000
    print(
        f"  {name:<32} acc {(pred == y).mean():.3f} | missed/10k spam {missed:6.0f} | false alarms/10k normal {fa:6.0f}"
    )


X_c, y_c = load(CEAS)
X_s, y_s = load(SA)
print(f"CEAS rows {len(y_c):,}  SpamAssassin rows {len(y_s):,}\n")

vec = TfidfVectorizer(max_features=20000, stop_words="english", min_df=3)

# Exam 1: shuffled CEAS 70/30 (flattering)
Xa, Xb, ya, yb = train_test_split(
    X_c, y_c, test_size=0.3, stratify=y_c, random_state=42
)
A = vec.fit_transform(Xa)
lr = LogisticRegression(max_iter=1000)
lr.fit(A, ya)
print("EXAM 1: shuffled CEAS split (flattering)")
scorecard("LogReg (CEAS->CEAS)", yb, lr.predict(vec.transform(Xb)))

# Exam 2: train on ALL CEAS, test on SpamAssassin (different source)
vec2 = TfidfVectorizer(max_features=20000, stop_words="english", min_df=3)
A2 = vec2.fit_transform(X_c)
lr2 = LogisticRegression(max_iter=1000)
lr2.fit(A2, y_c)
print("\nEXAM 2: train on ALL CEAS, test on SpamAssassin (honest)")
scorecard("LogReg (CEAS->SA)", y_s, lr2.predict(vec2.transform(X_s)))

# Which words push toward spam / toward normal
names = np.array(vec2.get_feature_names_out())
order = np.argsort(lr2.coef_[0])
print("\nTop 10 words pushing toward SPAM:", list(names[order[-10:][::-1]]))
print("Top 10 words pushing toward NORMAL:", list(names[order[:10]]))
