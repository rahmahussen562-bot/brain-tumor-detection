import os
import glob
import cv2
import numpy as np
import warnings

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
warnings.filterwarnings("ignore")

from braintumor.pipeline import BrainTumorPipeline
from braintumor.preprocessing import load_rgb

print("جاري تحميل الموديل...")
pipe = BrainTumorPipeline(verbose=False)

image_path = sorted(glob.glob("Datasets/archive (2)/Testing/glioma/*.jpg"))[0]
print(f"جاري فحص الصورة: {image_path}")

out = pipe.analyze(image_path, make_figures=False)
result = out["result"]

print(f"التشخيص: {result.prediction} (بنسبة {result.confidence:.2f})")

# 1. تحميل الصورة الأصلية
img = cv2.resize(load_rgb(image_path), (260, 260))

# 2. البحث الذكي عن الخريطة الحرارية
xai = result.xai_summary
if hasattr(xai, 'heatmap'):
    hm_array = xai.heatmap
elif hasattr(xai, 'map'):
    hm_array = xai.map
elif hasattr(xai, 'cam'):
    hm_array = xai.cam
else:
    print(f"الخصائص المتاحة في الـ XAI هي: {dir(xai)}")
    hm_array = np.zeros((260, 260)) # fallback

heatmap = cv2.resize(hm_array, (260, 260))
heatmap_uint8 = np.uint8(255 * heatmap)
heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
overlay = cv2.addWeighted(img, 0.6, heatmap_color, 0.4, 0)

# 3. رسم خط السيجمنتاشن الأخضر بذكاء
seg = result.segmentation_summary
mask_array = seg.mask if hasattr(seg, 'mask') else seg.segmentation_mask
mask = cv2.resize(mask_array, (260, 260))

# تحويل الماسك لـ uint8 عشان دوال الرسم
if mask.dtype != np.uint8:
    mask = mask.astype(np.uint8)

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cv2.drawContours(overlay, contours, -1, (0, 255, 0), 2)

output_filename = "Final_Result_Visual.jpg"
cv2.imwrite(output_filename, cv2.cvtColor(overlay, cv2.COLOR_RGB2BGR))
print(f"الإنجاز تم! الصورة اتحفظت باسم {output_filename}")