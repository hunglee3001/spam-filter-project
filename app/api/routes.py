from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.models.schemas import (
    EmailRequest, PredictResponse,
    FeedbackRequest, StatsResponse
)
from app.services.model_service import predict_spam
from app.db.database import get_db
from app.db.models import EmailLog

router = APIRouter()


@router.get("/health")
def health_check():
    """Kiểm tra server còn sống không — dùng cho monitoring."""
    return {"status": "ok", "message": "Spam Filter API đang chạy"}


@router.post("/predict", response_model=PredictResponse)
def predict(req: EmailRequest, db: Session = Depends(get_db)):
    """
    Endpoint chính: nhận email, trả về kết quả phân loại.
    
    Luồng:
    1. Validate input (Pydantic tự làm)
    2. Gọi model_service.predict_spam()
    3. Lưu kết quả vào DB
    4. Trả về JSON
    """
    result = predict_spam(req.text)
    
    # Lưu vào DB để xem lịch sử sau
    log = EmailLog(
        text=req.text,
        text_preview=req.text[:100],
        label=result['label'],
        probability=result['probability']
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    # Trả thêm id để frontend dùng cho feedback
    result['id'] = log.id
    return result


@router.post("/predict-file")
async def predict_file(file: UploadFile = File(...),
                       db: Session = Depends(get_db)):
    """Nhận file .txt hoặc .eml, phân loại nội dung."""
    if file.size > 1_000_000:  # Giới hạn 1MB
        raise HTTPException(400, "File quá lớn, tối đa 1MB")
    
    content = await file.read()
    text = content.decode('utf-8', errors='ignore')
    
    if len(text.strip()) < 5:
        raise HTTPException(400, "File rỗng hoặc không đọc được")
    
    result = predict_spam(text)
    result['filename'] = file.filename
    return result


@router.get("/history")
def get_history(limit: int = 20, db: Session = Depends(get_db)):
    """Trả về lịch sử các email đã phân loại, mới nhất trước."""
    logs = (db.query(EmailLog)
              .order_by(EmailLog.created_at.desc())
              .limit(min(limit, 100))
              .all())
    return [{
        "id": l.id,
        "text_preview": l.text_preview,
        "label": l.label,
        "probability": l.probability,
        "created_at": l.created_at.isoformat()
    } for l in logs]


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """Thống kê tổng quan — dùng cho Dashboard."""
    total = db.query(EmailLog).count()
    spam_count = db.query(EmailLog).filter(EmailLog.label == "spam").count()
    ham_count = total - spam_count
    return {
        "total": total,
        "spam_count": spam_count,
        "ham_count": ham_count,
        "spam_ratio": round(spam_count / total, 4) if total > 0 else 0
    }


@router.post("/feedback")
def submit_feedback(req: FeedbackRequest, db: Session = Depends(get_db)):
    """
    Nhận phản hồi đúng/sai từ người dùng.
    Dữ liệu này dùng để retrain model sau (ngày 6).
    """
    log = db.query(EmailLog).filter(EmailLog.id == req.email_id).first()
    if not log:
        raise HTTPException(404, "Không tìm thấy email")
    
    log.feedback = req.correct_label
    db.commit()
    return {"status": "ok", "message": "Đã ghi nhận phản hồi, cảm ơn!"}