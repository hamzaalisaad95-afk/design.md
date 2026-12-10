# موسوعة تصميم الشعارات والهويات البصرية — إصدار المجلة

إعادة تصميم جذرية لـ«موسوعة تصميم الشعارات والهويات البصرية» بأسلوب مجلة حديثة جريئة مليئة بالصور ثلاثية الأبعاد، بمقاس **A4**، في خمس صيغ.

![الغلاف](preview/cover.jpg)

| | |
|---|---|
| ![](preview/spread_section1.jpg) | ![](preview/spread_categories.jpg) |
| ![](preview/spread_theory.jpg) | ![](preview/spread_studies.jpg) |

## الملفات

| المجلد | الملف | الاستخدام |
|---|---|---|
| `PDF/` | `logo-encyclopedia_screen.pdf` | PDF للعرض على الشاشة: ‏RGB، ‏84 صفحة A4، فهرس جانبي (Bookmarks)، روابط داخلية من صفحات الفهرس، عرض صفحتين من اليمين إلى اليسار. |
| `PDF/` | `logo-encyclopedia_print-CMYK.pdf` | PDF للطباعة: ‏CMYK، نزف 3 مم من كل جانب، علامات قص، صناديق TrimBox/BleedBox، صور بدقة 300 نقطة/إنش، والنصوص متجهية. |
| `PowerPoint/` | `logo-encyclopedia.pptx` | ‏84 شريحة بمقاس A4 عمودي. النصوص مربعات نص قابلة للتحرير، وكل مجسم ثلاثي الأبعاد صورة مستقلة. |
| `Word/` | `logo-encyclopedia.docx` | ‏84 صفحة A4. النصوص في مربعات نص قابلة للتحرير فوق خلفية كل صفحة، والخطوط مضمّنة في الملف. |
| `Photoshop/` | `01_cover.psd` … `84_back.psd` | ملف PSD بطبقات لكل صفحة: ‏300 ppi، ‏216×303 مم (A4 مع النزف)، وأدلة (Guides) على خط القص. |
| `Fonts/` | ‏Alexandria، IBM Plex Sans Arabic، Unbounded | الخطوط المستخدمة مع تراخيصها (SIL Open Font License). |
| `source/` | سكربتات البناء | لإعادة توليد كل الصيغ من المحتوى (انظر `source/README.md`). |

## قبل الفتح

1. **ثبّت الخطوط** الموجودة في مجلد `Fonts/` (كل ملفات ‎.ttf) قبل فتح ملفات PowerPoint وPhotoshop. ملف Word يتضمن الخطوط، لكن تثبيتها يبقى أفضل.
2. لا تحتاج ملفات PDF إلى أي خطوط، فهي مضمّنة.
3. الأرقام المفرّغة في ملف PowerPoint مصنوعة بحدّ للنص دون تعبئة؛ يعرضها PowerPoint مفرّغة، أما LibreOffice وبعض البرامج الأخرى فقد تعرضها مصمتة.

## طبقات ملفات Photoshop

من الأسفل إلى الأعلى:

- **الورق · Paper**: طبقة بيضاء.
- **الأشكال والمساحات اللونية · Shapes & colour fields**: المساحات اللونية والخطوط والبطاقات.
- **المجسمات ثلاثية الأبعاد · 3D renders**: كل مجسم في طبقة مستقلة باسمه.
- **الشارات · Label pills**: خلفيات الشارات الملونة.
- **الأرقام المفرّغة · Outline numerals**: طبقات نص حية، والتفريغ مصنوع بتأثير Stroke مع Fill ‏0%.
- **النصوص القابلة للتحرير · Editable text**: كل نص طبقة نص حية (Type layer) بالخط والحجم واللون والتباعد الأصلية.
- **نسخة نقطية من النصوص (احتياط)**: مجموعة مخفية تحوي كل النصوص كصورة، للرجوع إليها عند الحاجة.

ملاحظات مهمة:

- عند فتح الملف يعرض Photoshop رسالة بأن طبقات النص تحتاج إلى تحديث: اختر **Update**.
- يُنصح باستخدام **Photoshop 2022 (الإصدار 23) أو أحدث**، لأن محرك النصوص الموحد فيه يدعم العربية. في الإصدارات الأقدم فعّل من التفضيلات: ‏Preferences ← Type ← Middle Eastern and South Asian.
- كل سطر من الفقرات يأتي كسطر مستقل حتى يطابق التصميم تماماً. لإعادة تدفق فقرة اختر: ‏Type ← Convert to Paragraph Text.
- إذا ظهر ترتيب الأرقام أو علامات الترقيم معكوساً في سطر يخلط العربية بالأرقام أو اللاتينية بعد التحديث، اجعل اتجاه الفقرة من اليمين إلى اليسار من لوحة Paragraph.

## ملاحظات الطباعة

- حُوِّلت الألوان إلى CMYK عبر Ghostscript بملف التعريف CMYK الافتراضي العام (من نوع SWOP)، وأُضيف كـ Output Intent. الملف **ليس** ملف PDF/X معتمداً؛ إن طلبت المطبعة ملف تعريف محدداً (مثل FOGRA39 أو ISO Coated v2) فيمكن إعادة توليد ملف الطباعة به من مجلد `source/`.
- الأزرق الكهربائي (‎#2E3BFF) والأخضر الليموني (‎#D4FF3A) خارج نطاق ألوان CMYK، لذلك سيظهران في الطباعة أهدأ من الشاشة. اطلب بروفة لونية قبل الطباعة النهائية.
- حجم الصفحة النهائي بعد القص: ‏210×297 مم.

## عن المحتوى والصور

- النصوص كلها من الموسوعة الأصلية دون حذف، مع إعادة تنظيمها بصرياً. زاد عدد الصفحات من 74 إلى 84 بسبب صفحات الأجزاء والفهرس الجديدة.
- كل الصور مجسمات ثلاثية الأبعاد أصلية وُلِّدت برمجياً (three.js)، ولا توجد صور مخزون (Stock).
- عُدِّل ملف خط Unbounded Black بإزالة تداخل المسارات داخل الحروف فقط (الشكل مطابق للأصل)، حتى تظهر الأرقام المفرّغة نظيفة.

---

# Logo & Visual Identity Encyclopedia — Magazine Edition (English summary)

A radical redesign of the Arabic *Logo & Visual Identity Encyclopedia* as a bold, image-rich, 3D-driven magazine in **A4**, in five formats:

| Folder | File | What it is |
|---|---|---|
| `PDF/` | `logo-encyclopedia_screen.pdf` | Screen PDF: RGB, 84 A4 pages, bookmarks, clickable index, right-to-left two-page view. |
| `PDF/` | `logo-encyclopedia_print-CMYK.pdf` | Print PDF: CMYK, 3 mm bleed, crop marks, TrimBox/BleedBox, 300 dpi images, vector text. |
| `PowerPoint/` | `logo-encyclopedia.pptx` | 84 A4-portrait slides with editable text boxes and each 3D render as its own picture. |
| `Word/` | `logo-encyclopedia.docx` | 84 A4 pages with editable text boxes over each page background; fonts embedded. |
| `Photoshop/` | `NN_page.psd` | One layered PSD per page: 300 ppi, 216×303 mm (A4 + bleed), trim guides, live type layers, one layer per 3D render, hidden flattened-text backup. |
| `Fonts/` | Alexandria, IBM Plex Sans Arabic, Unbounded | Fonts used, with their SIL Open Font License files. |
| `source/` | Build scripts | Regenerates every format from the content (see `source/README.md`). |

**Before opening:** install the fonts in `Fonts/`. The outline numerals in the PowerPoint file use a text outline with no fill: PowerPoint shows them hollow, but LibreOffice and some other apps may show them solid. **Photoshop:** click **Update** when asked to update text layers; Photoshop 2022 (v23) or later is recommended for Arabic type. Multi-line paragraphs are set one line per row so they match the layout exactly; use *Type → Convert to Paragraph Text* to reflow. If a line mixing Arabic with digits or Latin shows flipped punctuation after the update, set its paragraph direction to right-to-left.

**Print:** CMYK conversion uses Ghostscript's generic SWOP-type default profile, attached as the output intent. The file is not a validated PDF/X. If the printer needs a specific profile (e.g. FOGRA39), regenerate from `source/`. The electric blue and lime accents are outside the CMYK gamut and will print duller than on screen, so ask for a colour proof.

**Content and imagery:** all of the original text is kept and reorganised (74 → 84 pages). Every image is an original, programmatically generated 3D render (three.js); there is no stock imagery. Unbounded Black had its overlapping contours merged (same glyph shapes) so the outline numerals stroke cleanly.

All pages:

![pages 1–42](preview/pages_1.jpg)
![pages 43–84](preview/pages_2.jpg)
