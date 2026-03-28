"""
MỤC ĐÍCH CỦA FILE NÀY:
- Load dữ liệu đã chuẩn bị từ ngày 1
- Chạy NLP pipeline để biến text thành số
- Huấn luyện Bayesian Network (MultinomialNB / ComplementNB)
- Đánh giá hiệu quả
- Lưu model để backend dùng

LÝ THUYẾT BAYESIAN NETWORK:
Model tính P(spam | email) bằng công thức Bayes:
P(spam | w1,w2,...wn) ∝ P(spam) × P(w1|spam) × P(w2|spam) × ... × P(wn|spam)

Trong đó:
- P(spam) = xác suất prior (tỉ lệ spam trong training set)
- P(wi|spam) = xác suất từ wi xuất hiện trong email spam
- "Naive" vì giả định các từ độc lập với nhau
"""

import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import joblib
from sklearn.naive_bayes import MultinomialNB, ComplementNB
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from app.services.nlp_service import preprocess

print("=" * 50)
print("HUẤN LUYỆN MÔ HÌNH SPAM FILTER")
print("=" * 50)

# ============================================================
# BƯỚC 1: ĐỌC VÀ CHUẨN BỊ DỮ LIỆU
# ============================================================
print("\n[1/5] Đọc dữ liệu...")

df = pd.read_csv('data/SMSSpamCollection',
                 sep='\t',
                 names=['label', 'text'],
                 encoding='latin-1')

# Chuyển nhãn thành số: spam=1, ham=0
df['label_num'] = (df['label'] == 'spam').astype(int)

print(f"    Tổng mẫu: {len(df)}")
print(f"    Spam: {df['label_num'].sum()} ({df['label_num'].mean()*100:.1f}%)")
print(f"    Ham:  {(1-df['label_num']).sum()} ({(1-df['label_num'].mean())*100:.1f}%)")

# ============================================================
# BƯỚC 2: TIỀN XỬ LÝ NLP
# ============================================================
# ĐÂY LÀ PHẦN NLP — biến text thô thành text sạch
print("\n[2/5] Tiền xử lý NLP...")

df['text_clean'] = df['text'].apply(preprocess)

# Xem thử kết quả NLP
print("\n    Ví dụ NLP transformation:")
for i in [0, 4825]:  # 1 ham, 1 spam
    orig = df['text'].iloc[i][:60]
    clean = df['text_clean'].iloc[i][:60]
    label = df['label'].iloc[i].upper()
    print(f"    [{label}] '{orig}'")
    print(f"           → '{clean}'")

# ============================================================
# BƯỚC 3: CHIA DỮ LIỆU
# ============================================================
print("\n[3/5] Chia train/test (80/20)...")

X_train, X_test, y_train, y_test = train_test_split(
    df['text_clean'],
    df['label_num'],
    test_size=0.2,
    random_state=42,
    stratify=df['label_num']  # Giữ tỉ lệ spam/ham như nhau ở 2 tập
)

print(f"    Train: {len(X_train)} mẫu")
print(f"    Test:  {len(X_test)} mẫu")

# ============================================================
# BƯỚC 4: XÂY DỰNG VÀ HUẤN LUYỆN BAYESIAN NETWORK
# ============================================================
# ĐÂY LÀ PHẦN BAYESIAN NETWORK
print("\n[4/5] Huấn luyện Bayesian Network...")

"""
TF-IDF (vẫn là NLP): Chuyển text → vector số
  - max_features=5000: Chỉ giữ 5000 từ quan trọng nhất
  - ngram_range=(1,2): Dùng cả từ đơn ("free") và cặp từ ("click here")
  - sublinear_tf=True: Dùng log(tf) thay vì tf thô, giảm ảnh hưởng từ lặp quá nhiều

ComplementNB (Bayesian): Phân loại
  - Cải tiến của MultinomialNB, tốt hơn với dữ liệu mất cân bằng
  - alpha=0.1: Laplace smoothing — tránh xác suất = 0 khi từ không có trong training
"""

pipeline = Pipeline([
    ('tfidf', TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
        strip_accents='unicode'
    )),
    ('clf', ComplementNB(alpha=0.1))
])

pipeline.fit(X_train, y_train)

# ============================================================
# BƯỚC 5: ĐÁNH GIÁ MÔ HÌNH
# ============================================================
print("\n[5/5] Đánh giá mô hình...")

y_pred = pipeline.predict(X_test)
y_prob = pipeline.predict_proba(X_test)[:, 1]

print("\n    Classification Report:")
print(classification_report(y_test, y_pred, target_names=['Ham', 'Spam']))

print("    Confusion Matrix:")
cm = confusion_matrix(y_test, y_pred)
print(f"    TN={cm[0,0]} FP={cm[0,1]}")
print(f"    FN={cm[1,0]} TP={cm[1,1]}")
print(f"\n    ROC-AUC Score: {roc_auc_score(y_test, y_prob):.4f}")

# Cross-validation (đánh giá tin cậy hơn)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_scores = cross_val_score(pipeline, df['text_clean'], df['label_num'],
                             cv=cv, scoring='f1')
print(f"    F1 Cross-val (5 fold): {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

# Xem top từ khóa spam nhất
print("\n    Top 15 từ khóa spam nhất:")
feat_names = pipeline['tfidf'].get_feature_names_out()
clf = pipeline['clf']
# ComplementNB: feature_log_prob_ thấp hơn = spam hơn
spam_idx = np.argsort(clf.feature_log_prob_[1])[::-1][:15]
for i, idx in enumerate(spam_idx):
    print(f"    {i+1:2d}. '{feat_names[idx]}'")

# Lưu model
os.makedirs('ml', exist_ok=True)
joblib.dump(pipeline, 'ml/spam_model.pkl')
print(f"\n    Model lưu tại: ml/spam_model.pkl")
print("\nHOAN THANH! Ngay 2 xong.")
