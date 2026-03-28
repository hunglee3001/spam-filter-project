"""
MỤC ĐÍCH: Tách logic model ra khỏi API routes.
Lý do: Nếu sau này đổi model (từ Naive Bayes sang BERT chẳng hạn),
chỉ cần sửa file này, không cần đụng vào routes.
"""
import joblib
import numpy as np
from app.services.nlp_service import preprocess

# Load model 1 lần khi khởi động server, không load lại mỗi request
# Lý do: joblib.load tốn ~200ms, nếu load mỗi request thì rất chậm
_model = None

def get_model():
    global _model
    if _model is None:
        _model = joblib.load('ml/spam_model.pkl')
    return _model


def predict_spam(text: str) -> dict:
    """
    LUỒNG XỬ LÝ:
    1. NLP: preprocess(text) → text sạch
    2. NLP: TF-IDF vectorize → vector số (bên trong pipeline)
    3. Bayesian: predict_proba → xác suất spam
    4. Hậu xử lý: tính confidence, tìm keywords
    """
    model = get_model()
    
    # Bước 1+2: NLP pipeline
    text_clean = preprocess(text)
    
    # Bước 3: Bayesian Network dự đoán
    proba = model.predict_proba([text_clean])[0]
    spam_prob = float(proba[1])
    label = "spam" if spam_prob >= 0.5 else "ham"
    
    # Bước 4: Tính mức độ tin cậy
    if spam_prob >= 0.85 or spam_prob <= 0.15:
        confidence = "Cao"
    elif spam_prob >= 0.65 or spam_prob <= 0.35:
        confidence = "Trung bình"
    else:
        confidence = "Thấp"
    
    # Bước 4: Tìm top keywords spam trong email này
    vectorizer = model['tfidf']
    vec = vectorizer.transform([text_clean]).toarray()[0]
    feat_names = vectorizer.get_feature_names_out()
    top_indices = np.argsort(vec)[-8:][::-1]
    keywords = [feat_names[i] for i in top_indices if vec[i] > 0]
    
    # Tạo thông báo người dùng
    if label == "spam":
        message = f"Email này có {spam_prob*100:.1f}% khả năng là spam."
    else:
        message = f"Email này có {(1-spam_prob)*100:.1f}% khả năng là hợp lệ."
    
    return {
        "label": label,
        "probability": round(spam_prob, 4),
        "confidence": confidence,
        "keywords": keywords[:5],
        "message": message
    }