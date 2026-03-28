"""
MỤC ĐÍCH: Định nghĩa "hợp đồng dữ liệu" giữa frontend và backend.
Pydantic tự động validate — nếu frontend gửi sai kiểu dữ liệu,
FastAPI trả lỗi 422 ngay lập tức, không cần tự viết if/else kiểm tra.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class EmailRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000,
                      description="Nội dung email cần kiểm tra")

class PredictResponse(BaseModel):
    id:int            # THÊM DÒNG NÀY
    label: str               # "spam" hoặc "ham"
    probability: float       # Xác suất là spam (0.0 → 1.0)
    confidence: str          # "Cao" / "Trung bình" / "Thấp"
    keywords: List[str]      # Top từ khóa spam tìm thấy
    message: str             # Thông báo cho người dùng

class FeedbackRequest(BaseModel):
    email_id: int
    correct_label: str       # "spam" hoặc "ham"

class HistoryItem(BaseModel):
    id: int
    text_preview: str        # 100 ký tự đầu
    label: str
    probability: float
    created_at: datetime

class StatsResponse(BaseModel):
    total: int
    spam_count: int
    ham_count: int
    spam_ratio: float