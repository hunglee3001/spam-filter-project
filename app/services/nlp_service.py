import re
import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

stemmer = PorterStemmer()
STOP_WORDS = set(stopwords.words('english'))

def preprocess(text: str) -> str:
    """
    MỤC ĐÍCH: Biến text thô thành text sạch để đưa vào model.
    ĐÂY LÀ PHẦN NLP — bước 1 trong pipeline.
    
    Ví dụ:
    Input:  "FREE MONEY!!! Click HERE to WIN $1000 prize!!!"
    Output: "free money click win prize"
    """
    
    # 1. Chuyển toàn bộ về chữ thường
    # Lý do: "FREE" và "free" là cùng một từ, model không nên phân biệt
    text = text.lower()
    
    # 2. Xóa URL
    # Lý do: URL không mang nghĩa, chỉ gây nhiễu
    text = re.sub(r'http\S+|www\S+', ' url ', text)
    
    # 3. Xóa số điện thoại và số tiền
    # Lý do: Spam hay chứa số điện thoại lạ, số tiền lớn
    text = re.sub(r'\b\d{10,}\b', ' phonenumber ', text)
    text = re.sub(r'\$\d+', ' moneysign ', text)
    
    # 4. Xóa ký tự đặc biệt, giữ lại chữ và số
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    
    # 5. Tách thành danh sách từ (tokenize)
    tokens = text.split()
    
    # 6. Xóa stopword và stemming
    # Stopword: từ phổ biến không mang nghĩa ("the", "is", "at", "which")
    # Stemming: đưa về gốc từ ("clicking" → "click", "winner" → "winner")
    tokens = [
        stemmer.stem(word) 
        for word in tokens 
        if word not in STOP_WORDS and len(word) > 2
    ]
    
    return ' '.join(tokens)


def extract_extra_features(text: str) -> dict:
    """
    MỤC ĐÍCH: Trích xuất đặc trưng thủ công bổ sung cho TF-IDF.
    ĐÂY VẪN LÀ PHẦN NLP — đặc trưng ngôn ngữ học.
    
    Lý do cần phần này: TF-IDF chỉ nhìn vào từ ngữ,
    nhưng spam còn có đặc điểm hành văn đặc trưng.
    """
    return {
        'length': len(text),
        'num_exclamation': text.count('!'),
        'num_question': text.count('?'),
        'num_caps_ratio': sum(1 for c in text if c.isupper()) / max(len(text), 1),
        'has_free': int('free' in text.lower()),
        'has_win': int('win' in text.lower()),
        'has_click': int('click' in text.lower()),
        'has_url': int('http' in text.lower() or 'www' in text.lower()),
        'num_digits': sum(1 for c in text if c.isdigit()),
    }