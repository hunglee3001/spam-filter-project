"""
MỤC ĐÍCH: Định nghĩa cấu trúc bảng DB bằng Python class.
SQLAlchemy tự chuyển class này thành câu lệnh SQL CREATE TABLE.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime
from app.db.database import Base

class EmailLog(Base):
    __tablename__ = "email_logs"
    
    id           = Column(Integer, primary_key=True, index=True)
    text         = Column(Text)                      # Nội dung đầy đủ
    text_preview = Column(String(200))               # 100 ký tự đầu để hiển thị
    label        = Column(String(10))                # "spam" hoặc "ham"
    probability  = Column(Float)                     # Xác suất spam (0.0-1.0)
    feedback     = Column(String(10), nullable=True) # Phản hồi người dùng
    created_at   = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<EmailLog id={self.id} label={self.label} prob={self.probability:.2f}>"
        