import matplotlib.pyplot as plt
import cv2
import numpy as np

# 1. إعداد قائمة الحالات الـ 5
cases = ['Glioma', 'Meningioma', 'Pituitary', 'No-Tumor', 'Challenging Boundary']

# يمكنك استبدال هذه المسارات بمسارات الصور والماسك الحقيقي لديك
# original_images = [path1, path2, ...]
# medsam_masks = [mask1, mask2, ...]
# clinician_masks = [c_mask1, c_mask2, ...]

fig, axes = plt.subplots(nrows=5, ncols=3, figsize=(10, 14))

# عناوين الأعمدة
titles = ['(a) Original MRI', '(b) MedSAM Prompted', '(c) Clinician Refined']
for col, title in enumerate(titles):
    axes[0, col].set_title(title, fontsize=12, fontweight='bold', pad=10)

for idx, case_name in enumerate(cases):
    # --- محاكاة تحميل البيانات (استبدليها بالصور الحقيقية) ---
    # img = cv2.imread(original_images[idx], cv2.IMREAD_GRAYSCALE)
    img = np.zeros((260, 260), dtype=np.uint8) + 40 # صورة افتراضية للتجربة
    
    # 1. الصورة الأصلية
    axes[idx, 0].imshow(img, cmap='gray')
    axes[idx, 0].set_ylabel(case_name, fontsize=11, fontweight='bold')
    axes[idx, 0].set_xticks([]); axes[idx, 0].set_yticks([])

    # 2. حدود MedSAM التلقائية (باللون الأخضر)
    img_medsam = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    # لنفرض أننا نستخرج الحدود من ماسك MedSAM:
    # contours_medsam, _ = cv2.findContours(medsam_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    # cv2.drawContours(img_medsam, contours_medsam, -1, (0, 255, 0), 2) # لون أخضر
    axes[idx, 1].imshow(img_medsam)
    axes[idx, 1].set_xticks([]); axes[idx, 1].set_yticks([])

    # 3. تعديل الطبيب النهائي (باللون الأحمر)
    img_clinician = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    # contours_clinician, _ = cv2.findContours(clinician_mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    # cv2.drawContours(img_clinician, contours_clinician, -1, (255, 0, 0), 2) # لون أحمر
    axes[idx, 2].imshow(img_clinician)
    axes[idx, 2].set_xticks([]); axes[idx, 2].set_yticks([])

plt.tight_layout()
# حفظ الصورة بأعلى جودة لطباعتها في البيبر
plt.savefig('fig5_qualitative_comparison.png', dpi=300, bbox_inches='tight')
plt.show()