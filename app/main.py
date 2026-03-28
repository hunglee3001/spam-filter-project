from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router

app = FastAPI(
    title="Spam Filter API",
    description="Phân loại email spam bằng NLP + Bayesian Network",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://localhost:3000",
        "http://127.0.0.1:5500",
        # Thêm domain Vercel của bạn vào đây — xem URL trên Vercel dashboard
        "https://spam-filter-project.vercel.app",
        # Thêm dòng này để cho phép tất cả subdomain Vercel (an toàn hơn)
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

@app.get("/")
def root():
    return {"message": "Spam Filter API", "docs": "/docs"}