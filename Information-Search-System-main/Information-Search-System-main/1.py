from PIL import Image
import os

# 原始图片路径
src_path = r"D:\demo\pexels-googledeepmind-18069157.jpg"

# 目标保存目录
save_dir = r"D:\demo\photo"

# 确保目标文件夹存在
os.makedirs(save_dir, exist_ok=True)

# 打开图片
img = Image.open(src_path)

# 调整为指定像素大小（宽 658 × 高 1170）
resized_img = img.resize((658, 1170))

# 构造保存路径
save_path = os.path.join(save_dir, "pexels-googledeepmind-18069157_resized.jpg")

# 保存图片
resized_img.save(save_path)

print(f"图片已成功保存至: {save_path}")
