"""
MỤC ĐÍCH: Khi người dùng gửi đủ feedback, retrain lại model.
Đây là vòng lặp học liên tục (continuous learning).
"""
import joblib, pandas as pd
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.db.models import EmailLog
from app.services.nlp_service import preprocess
from sklearn.naive_bayes import ComplementNB
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline

def retrain_if_needed(min_feedback: int = 50):
    db = SessionLocal()
    feedbacks = db.query(EmailLog).filter(
        EmailLog.feedback != None
    ).all()
    db.close()
    
    if len(feedbacks) < min_feedback:
        print(f"Chưa đủ feedback ({len(feedbacks)}/{min_feedback}), bỏ qua.")
        return False
    
    print(f"Có {len(feedbacks)} feedback, bắt đầu retrain...")
    
    # Ghép dữ liệu cũ + feedback mới
    df_old = pd.read_csv('data/SMSSpamCollection', sep='\t',
                          names=['label','text'], encoding='latin-1')
    df_old['label_num'] = (df_old['label'] == 'spam').astype(int)
    
    df_new = pd.DataFrame([{
        'text': f.text,
        'label_num': 1 if f.feedback == 'spam' else 0
    } for f in feedbacks])
    
    all_text  = pd.concat([df_old['text'].apply(preprocess), df_new['text'].apply(preprocess)])
    all_label = pd.concat([df_old['label_num'], df_new['label_num']])
    
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(max_features=5000, ngram_range=(1,2))),
        ('clf',   ComplementNB(alpha=0.1))
    ])
    pipeline.fit(all_text, all_label)
    joblib.dump(pipeline, 'ml/spam_model.pkl')
    
    print("Retrain xong! Model mới đã lưu.")
    return True

if __name__ == "__main__":
    retrain_if_needed()