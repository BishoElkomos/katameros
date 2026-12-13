# القطمارس — مولّد موقع قراءات الكنيسة القبطية

مشروع مفتوح المصدر بيبني **موقع القطمارس** كاملًا: قراءات الكنيسة القبطية
اليومية (العشية وباكر والقداس) بالعربي والإنجليزي، صفحات ثابتة، من غير سيرفر
ومن غير قاعدة بيانات وقت الزيارة.

- **صاحب المشروع:** د. بيشوي القمص ويصا صبحي إبراهيم — [katameros.pages.dev](https://katameros.pages.dev)
- **الترخيص:** MIT (ملف [LICENSE](LICENSE)) — النسبة في رأس كل ملف مصدر.
- **الخطة:** [ROADMAP.md](ROADMAP.md)

## الحالة

المولّد شغّال وبيطلّع ١,٥٢٦ صفحة (٧٣١ يوم × عربي/إنجليزي + التقويم + المناسبات
+ البحث) في **ثانية واحدة** تقريبًا.

نتيجة التحقق مقابل الموقع الشغّال: في عيّنة ٢٠ يوم عشوائي، **٤٠ من ٤٠ مقارنة
مطابقة** (القراءات ونصوص الآيات وأسماء الكتب بالعربي والإنجليزي). وفي عيّنة
١٠٠ يوم، ١٨٨ من ٢٠٠ مطابقة، والباقي كله اختلافات في صفوف جدول القراءات نفسها
بين النسخة المثبَّتة من بيانات katameros-api والنسخة اللي اتبنى بيها الموقع
يوم ٣ ديسمبر — مش اختلافات في المولّد.

## التشغيل

محتاج Python 3.10+ بس. مفيش أي مكتبة خارجية.

```bash
./run.sh build      # يبني الموقع كله في dist/
./run.sh test       # ٢٥ اختبار: التقويم، الأيام المتحركة، الأعياد، القراءات، المخرجات
./run.sh check      # فحص النسبة وحجم الصفحات والروابط الخارجة والاتجاه
./run.sh verify --days 20   # مقارنة مباشرة مع الموقع الشغّال
./run.sh all        # الاختبارات + البناء + الفحص
```

تجديد سنة قبطية:

```bash
python3 -m generator.cli renew --year 1745
python3 -m generator.cli build --first 2028-09-11 --last 2030-09-10
```

## البنية

```
generator/
  calendar.py     التقويم القبطي، عيد القيامة، الصوامع، الأعياد
  lectionary.py   قراءات اليوم: الحالات الخاصة، الأعياد، الصوم، العنصرة، السنوي
  readings.py     تحويل مرجع القراءة إلى نص من البيانات المثبتة
  render.py       صفحات اليوم والتقويم والمناسبات والبحث
  cli.py          build / check / verify / renew
data/
  katameros-snapshot.json.gz   بيانات مثبتة (٤.١ ميجا) + SOURCE.md بالبصمة والكوميت
  extract.py                   سكربت استخراج البيانات من القاعدة الأصلية
assets/           CSS و JS وفافيكون — من غير أي طلب خارجي
tests/            ٢٥ اختبار
```

## البيانات والحقوق

القراءات من بيانات [pierresaid/katameros-api](https://github.com/pierresaid/katameros-api)
(رخصة MIT)، ونص الكتاب المقدس العربي هو فان دايك (ملك عام). إشعارات المصادر
كلها في [NOTICE](NOTICE)، ورخصة المصدر في `data/LICENSE-katameros-api`.

---

Katameros is an open-source static-site generator for the Coptic Orthodox daily
readings, by Dr. Bishoy El Komos. One command builds 1,526 pages in about a
second, with no server, no database at visit time and no external requests.
MIT licensed; the generator reimplements the upstream reading rules in Python
and reads a pinned, self-contained data snapshot (see `data/SOURCE.md`).
