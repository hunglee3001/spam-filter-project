import pandas as pd

# Đọc dữ liệu
df = pd.read_csv('data/SMSSpamCollection',
                 sep='\t',
                 names=['label', 'text'],
                 encoding='latin-1')

print("=== TỔNG QUAN ===")
print(f"Tổng số mẫu: {len(df)}")
print(df['label'].value_counts())
print()

print("=== ĐỘ DÀI EMAIL ===")
df['length'] = df['text'].apply(len)
print(df.groupby('label')['length'].describe().round(1))
print()

print("=== VÍ DỤ SPAM ===")
print(df[df['label']=='spam']['text'].head(3).values)
print()

print("=== VÍ DỤ HAM ===")
print(df[df['label']=='ham']['text'].head(3).values)
