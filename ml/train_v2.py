"""
MỤC ĐÍCH: Kết hợp TF-IDF (NLP) với đặc trưng thủ công (NLP)
rồi đưa vào Bayesian Network (hoặc Logistic Regression).

Lý do cần feature bổ sung:
- TF-IDF chỉ nhìn từng từ, không nhìn "hành vi" của email
- Spam thường có nhiều dấu "!", nhiều CHỮ HOA, nhiều URL
- Những đặc trưng này TF-IDF bỏ sót
"""
import pandas as pd
import numpy as np
import joblib
from scipy.sparse import hstack, csr_matrix
from sklearn.naive_bayes import ComplementNB
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from app.services.nlp_service import preprocess, extract_extra_features

df = pd.read_csv('data/SMSSpamCollection', sep='\t',
                 names=['label', 'text'], encoding='latin-1')
df['label_num'] = (df['label'] == 'spam').astype(int)
df['clean'] = df['text'].apply(preprocess)

X_train_text, X_test_text, y_train, y_test = train_test_split(
    df['clean'], df['label_num'], test_size=0.2,
    random_state=42, stratify=df['label_num']
)

# TF-IDF features (NLP)
tfidf = TfidfVectorizer(max_features=5000, ngram_range=(1,2), sublinear_tf=True)
X_train_tfidf = tfidf.fit_transform(X_train_text)
X_test_tfidf  = tfidf.transform(X_test_text)

# Extra features thủ công (NLP)
train_idx = X_train_text.index
test_idx  = X_test_text.index

extra_train = pd.DataFrame([extract_extra_features(df['text'].iloc[i]) for i in train_idx])
extra_test  = pd.DataFrame([extract_extra_features(df['text'].iloc[i]) for i in test_idx])

# Ghép TF-IDF + extra features
X_train_full = hstack([X_train_tfidf, csr_matrix(extra_train.values)])
X_test_full  = hstack([X_test_tfidf,  csr_matrix(extra_test.values)])

# Logistic Regression thường tốt hơn Naive Bayes khi có nhiều loại feature
model = LogisticRegression(C=1.0, max_iter=1000, class_weight='balanced')
model.fit(X_train_full, y_train)

print(classification_report(y_test, model.predict(X_test_full)))

# Lưu cả tfidf lẫn model riêng biệt
joblib.dump({'tfidf': tfidf, 'model': model}, 'ml/spam_model_v2.pkl')
print("Lưu model v2 xong!")