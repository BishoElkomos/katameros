<!--
  القطمارس — مولّد موقع قراءات الكنيسة القبطية
  © ٢٠٢٦ د. بيشوي القمص ويصا صبحي إبراهيم — https://katameros.pages.dev
  المولّد والتصميم وتنظيم البيانات برخصة MIT (ما عدا بيانات فهرس الألحان تحت data/hymns). النصوص المنقولة ملك أصحابها: راجع NOTICE وCREDITS.md
-->
# القطمارس — مولّد موقع قراءات الكنيسة القبطية

مشروع مفتوح المصدر بيبني **موقع القطمارس** كاملًا: قراءات الكنيسة القبطية
اليومية (العشية وباكر والقداس) بالعربي والإنجليزي، صفحات ثابتة، من غير سيرفر
ومن غير قاعدة بيانات وقت الزيارة.

- **صاحب المشروع:** د. بيشوي القمص ويصا صبحي إبراهيم — [katameros.pages.dev](https://katameros.pages.dev)
- **الترخيص:** MIT (ملف [LICENSE](LICENSE)) — النسبة في رأس كل ملف مصدر.
- **الخطة:** [ROADMAP.md](ROADMAP.md)

## الحالة

المولّد شغّال وبيطلّع ٣,٦٨٥ صفحة (٧٣١ يوم × عربي/إنجليزي + التقويم + المناسبات + السنكسار
+ الأجبية + الكتاب المقدس كاملًا + البحث) في **ثانية واحدة** تقريبًا.

**الكتاب المقدس:** النص العربي بالتشكيل الكامل (٧٦ سفرًا، ١٬٣٣٧ إصحاحًا، ٣٥٬٧٩٧ آية)
منشور في قسم خاص، والقراءات في صفحات الأيام تُعرض من هذا النص نفسه. الأسفار
القانونية الثانية في قسم منفصل. كل تصحيح في الترقيم مسجَّل في
[corrections.md](corrections.md).

نتيجة التحقق مقابل الموقع الشغّال: في عيّنة ٢٠ يوم عشوائي، **٤٠ من ٤٠ مقارنة
مطابقة** (القراءات ونصوص الآيات وأسماء الكتب بالعربي والإنجليزي). وفي عيّنة
١٠٠ يوم، ١٨٨ من ٢٠٠ مطابقة، والباقي كله اختلافات في صفوف جدول القراءات نفسها
بين النسخة المثبَّتة من بيانات katameros-api والنسخة اللي اتبنى بيها الموقع
يوم ٣ ديسمبر — مش اختلافات في المولّد.

## التشغيل

محتاج Python 3.10+ بس. مفيش أي مكتبة خارجية.

```bash
./run.sh build      # يبني الموقع كله في dist/
./run.sh test       # ٤٣ اختبار: التقويم، الأيام المتحركة، الأعياد، القراءات، المخرجات
./run.sh check      # فحص النسبة وحجم الصفحات والروابط الخارجة والاتجاه
./run.sh verify --days 20   # مقارنة مباشرة مع الموقع الشغّال
./run.sh all        # الاختبارات + البناء + الفحص
```

تجديد سنة قبطية:

```bash
PYTHONPATH=src python3 -m katameros.cli renew --year 1745
PYTHONPATH=src python3 -m katameros.cli build --first 2028-09-11 --last 2030-09-10
```

## البنية

```
src/katameros/
  calendar.py     التقويم القبطي، عيد القيامة، الصوامع، الأعياد
  lectionary.py   قراءات اليوم: الحالات الخاصة، الأعياد، الصوم، العنصرة، السنوي
  readings.py     تحويل مرجع القراءة إلى نص من البيانات المثبتة
  bible.py        نص الكتاب المقدس المشكول، ومصدر نص القراءات العربي
  render.py       صفحات اليوم والتقويم والمناسبات والبحث
  cli.py          build / check / verify / renew
templates/        القوالب منفصلة عن الكود
data/
  snapshots/katameros-snapshot.json.gz   بيانات مثبتة (٤.١ ميجا)
  bible.json.gz                          الكتاب المقدس بالتشكيل (١.٧ ميجا)
  extract/extract.py                     سكربت استخراج البيانات
  extract/bible.py                       استخراج نص الكتاب المقدس وتصحيحاته
docs/             DATA.md (المصادر والبصمات) و ARCHITECTURE.md
assets/           CSS و JS وفافيكون — من غير أي طلب خارجي
tests/            ٤٣ اختبار
```

## البيانات والحقوق

القراءات من بيانات [pierresaid/katameros-api](https://github.com/pierresaid/katameros-api)
(رخصة MIT). نص الكتاب المقدس العربي المنشور هو النسخة المشكولة التي وصلت من
المالك (St-Takla.org)، وهو مصدر نص القراءات على الصفحات العربية. إشعارات المصادر
كلها في [NOTICE](NOTICE)، ورخصة المصدر في `data/LICENSE-katameros-api`.

**استثناء مهم — فهرس الألحان:** كل ما تحت `data/hymns/` (فهرس الألحان وأرقام
صفحاته وبياناته: `index.json`، `rowcounts.json`، وأي ملف مشتق منه) هو
© بيشوي القمص ويصا / مينا صبحي، كل الحقوق محفوظة، **ومش مشمول** برخصة MIT
الخاصة بالكود. ممنوع إعادة نشره أو توزيعه أو استخدامه في عمل مشتق من غير إذن
كتابي من صاحب الحقوق. الكود نفسه يفضل تحت MIT زي ما هو، ومفيش ترخيص تاني
بيغطي البيانات دي.

**استثناء تاني — مكتبة الطقوس:** `data/rites.json` (أسماء أقسام خمسة كتب طقس
مطبوعة، وترتيبها، وأرقام صفحاتها) حقوق محفوظة لأصحاب الكتب، ومش مشمول برخصة MIT.
المنشور فهرس وترتيب بس — مفيش أي نص من الكتب في المستودع ولا على الموقع.

---

Katameros is an open-source static-site generator for the Coptic Orthodox daily
readings, by Dr. Bishoy El Komos. One command builds 3,685 pages in about a
second, with no server, no database at visit time and no external requests.
MIT licensed, except `data/hymns/` (the hymn index and its page data), which is
© Bishoy El Komos / Mina Sobhy, all rights reserved, and is not covered by the
MIT licence, and `data/rites.json` (the rite books' section names, order and
page numbers), which belongs to the books' publishers, all rights reserved, and
is not covered by the MIT licence. Only that index is published; no text from
those books is reproduced. The generator reimplements the upstream reading rules in Python
and reads a pinned, self-contained data snapshot (see `data/SOURCE.md`) and the
diacritised Arabic Bible the owner supplied (`data/bible.json.gz`).
