import os
import glob
import warnings

# عشان نمنع رسايل التحذير المزعجة بتاعة تنسرفلو
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
warnings.filterwarnings("ignore")

from braintumor.pipeline import BrainTumorPipeline

print("جاري تحميل الموديل... (ممكن ياخد ثواني)")
pipe = BrainTumorPipeline(verbose=False)
print("جاري بدء اختبار نظام MindScan الموحد عِبر جميع الكلاسات:\n")

for cls in ["glioma", "meningioma", "pituitary", "notumor"]:
    # تأكدي إن مسار الداتا سيت ده مطابق للي عندك
    files = sorted(glob.glob(f"Datasets/archive (2)/Testing/{cls}/*.jpg"))
    if files:
        f = files[0]
        out = pipe.analyze(f, make_figures=False)
        r = out["result"]
        
        # تجميع النتائج
        xm = r.xai_summary.method if r.xai_summary else "None"
        seg = r.segmentation_summary
        segs = f"{seg.mask_brain_coverage_pct:.1f}% ({seg.method})" if seg else "None"
        
        # طباعة النتيجة
        print(f"الفئة: {cls:11s} -> التشخيص: {r.prediction:11s} | الثقة: {r.confidence:.3f} | الـ XAI: {xm} | السيجمنتاشن: {segs}")
    else:
        print(f"مش ملاقي صور للفئة '{cls}' في المسار المحدد.")