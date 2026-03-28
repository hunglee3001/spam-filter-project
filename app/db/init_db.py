from app.db.database import engine
from app.db import models

def init():
    models.Base.metadata.create_all(bind=engine)
    print("Tạo bảng thành công!")

if __name__ == "__main__":
    init()