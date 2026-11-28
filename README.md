<p align="center"><img src="assets/icon.png" width="110"></p>

<h1 align="center">تطبيق أبوحميد — ABOHMEDAPP</h1>
<p align="center">استديو أبوحميد · ABOHMED STUDIO</p>

<div dir="rtl">

## ⬇️ التحميل

**[اضغط هون لتحميل ملف التثبيت (AboHmed_Setup.exe)](https://github.com/abohmed098/ABOHMEDAPP/releases/latest/download/AboHmed_Setup.exe)**

1. شغّل ملف التثبيت ← Next (التالي) ← اختار مكان التثبيت ← Install (تثبيت).
2. بيفتح **متجر تطبيقات أبوحميد** وبيطلع اختصار على سطح المكتب.
3. كل تطبيق إله زر **تثبيت**، وبعد التثبيت زرين: **فتح** و **إزالة**. وكل تطبيق بيطلعله اختصار على سطح المكتب.

> كل التطبيقات بتتحدث لحالها من GitHub.
>
> إذا الويندوز طلّع "Windows protected your PC": اكبس **More info** (مزيد من المعلومات) ← **Run anyway** (تشغيل على أي حال).

## 🧰 التطبيقات

| التطبيق | شو بيعمل |
|---|---|
| ⬇️ تنزيل فيديو | من يوتيوب، تيك توك، انستا، X، فيسبوك... فيديو أو MP3، وبلاي ليست كاملة |
| 🗜️ ضاغط ديسكورد | بيصغّر الكليب لـ 10MB / 8MB / 50MB / 500MB بأحسن جودة ممكنة |
| 🎵 أداة الصوت | استخراج الصوت (MP3 / WAV / M4A) أو حذف الصوت من الفيديو |
| 💻 فحص الجهاز | صحة الـ SSD/HDD والمساحة + مراقبة المعالج والرام وكرت الشاشة |

كل الملفات الناتجة بتنحفظ بـ `Downloads\تطبيق أبوحميد`.

## ➕ إضافة تطبيق جديد للمتجر

1. زيد التطبيق بـ `apps.json` (الاسم، الوصف، الإيموجي، اسم الـ exe).
2. زيد واجهته بـ `abohmed/programs.py` (بـ `BUILDERS`).
3. ارفع رقم الإصدار — بينبني لحاله وبيطلع بمتجر الكل.

## 🔄 نشر تحديث جديد

1. عدّل الكود.
2. غيّر الرقم بـ `abohmed/version.py` واكتب شو تغيّر بـ `RELEASE_NOTES.md`.
3. ارفع (push) على `main` — GitHub بيبني كل إشي (المتجر، التطبيقات، ملف التثبيت) وبينشره.

## 👨‍💻 تشغيل من الكود

```
pip install -r requirements.txt
python -m abohmed.hub                    # المتجر
python -m abohmed.programs downloader    # أي تطبيق: downloader / compressor / audio / pccheck
```

</div>
