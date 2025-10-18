import pandas as pd
import os
import json

# 1. 读取你的数据（根据实际文件类型选择）
df = pd.read_csv('news_data.csv')  # 如果是 Excel：pd.read_excel('news.xlsx')

# 确保列名正确
df.columns = ['title', 'date', 'url', 'publish', 'editor', 'content', 'contentId']

# 2. 设置输出目录
output_folder = 'data'
os.makedirs(output_folder, exist_ok=True)

# 3. 遍历每一行，保存为单独的 JSON 文件
for idx, row in df.iterrows():
    # 构造 JSON 数据
    doc = {
        "title": row['title'],
        "time": row['date'],  # date 列对应 time
        "url": row['url'],
        "content": row['content']
    }

    # 生成文件名（如 0000.json）
    filename = f"{idx:04d}.json"  # 0000, 0001, ...
    filepath = os.path.join(output_folder, filename)

    # 写入 JSON 文件
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)  # ensure_ascii=False 支持中文

print(f"✅ 已成功生成 {len(df)} 个 JSON 文件，保存到 {output_folder}/")