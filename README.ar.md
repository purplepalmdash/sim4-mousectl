# sims4-mousectl

التحكم في إضاءة RGB وحساسية CPI ومعدل الاستقصاء (Polling) لماوس
**SteelSeries «The Sims 4 Gaming Mouse»** (USB `1038:1386`) على لينكس: أداة سطر الأوامر
`sims4-mousectl`، ولوحة رسومية `sims4-mouse-panel` مستوحاة من شاشة «The Sims 4 Config» في
SteelSeries Engine 3.2.6، وأيقونة دائمة في شريط النظام `sims4-mouse-tray`.
بدون Wine أو برامج الشركة المصنعة أو مكتبات Python خارجية.

**اللغات:** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · **العربية**

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## الميزات

* **اللوحة الرسومية `sims4-mouse-panel`** (أو `sims4-mousectl gui`): واجهة ويب محلية على `127.0.0.1`
  على نمط [صفحة إعداد الماوس في SteelSeries Engine 3.2.6](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html):
  * عمود **CONFIGURATIONS** (ملفات تعريف: إنشاء، تبديل، حذف؛ تُحفظ في
    `~/.config/sims4-mousectl/panel.json`)؛
  * قائمة **ACTIONS** ورسم SVG أصلي للماوس مع مناطق **B1–B5** و **LED** وعرضين `TOP / LEFT`؛
  * بالنقر على LED تُفتح نافذة **Lighting**: لوحة ألوان (التشبع/القيمة + درجة اللون)، حقول R/G/B
    و HEX، آخر 9 ألوان، السطوع (منخفض/متوسط/عالٍ، تحجيم برمجي)، التأثيرات **Steady** (ثابت)،
    **Color Shift** (خمسة إعدادات مسبقة: Aurora وEmber وOcean وSpectrum وCustom) و **Off**؛
  * قرص **CPI** (400 / 800 / 1200 / 1600 — بالنقر على الحلقة أو الأسهم أو مفاتيح الاتجاه) ومخطط
    **POLLING RATE** (موجة مربعة + منزلق من 3 مواضع: 125 / 250 / 500 هرتز)؛
  * الشريط السفلي: **CONFIGS** و **LIVE PREVIEW ON/OFF** (تعليق التغييرات حتى SAVE) و **RECONNECT**
    و **REVERT** و **SAVE** (يحفظ اللون الحالي في ذاكرة الفلاش بالماوس؛ REVERT يعيد آخر حالة محفوظة).
* **أيقونة شريط النظام `sims4-mouse-tray`** (GTK3 + Ayatana AppIndicator): فتح لوحة التحكم، سطر الحالة
  (`متصل · firmware 1.50` أو `الجهاز غير متصل`)، **Quick Lighting** (أحمر / أخضر Sims / أزرق ثابت،
  إعدادات Color Shift المسبقة، إطفاء LED)، **Start on Login** (ينشئ
  `~/.config/autostart/sims4-mouse-tray.desktop`)، **Quit** (إيقاف الخادم والبث والخروج).
  التشغيل مرة أخرى يعيد استخدام النسخة العاملة نفسها.
* **أداة `sims4-mousectl`**: `color` و `off` و `preset` (`aurora`/`ember`/`ocean`/`spectrum`) و
  `shift` و `breathe` و `rainbow` و `save` و `info` و `list` و `gui`؛ مع قاعدة udev وسكربت `install.sh`.
* **تعدد اللغات**: الواجهة وشريط النظام يدعمان English و简体中文 و繁體中文 و日本語 (كشف تلقائي من
  المتصفح/النظام، وقائمة لغة في شريط العنوان، و `?lang=ar` أو `--lang ar` للاختيار اليدوي).
  ملفات README متوفرة بـ 9 لغات (الروابط أعلاه).

> البرنامج الثابت (firmware) للماوس يدعم «لونًا ثابتًا» فقط، لذلك تُبَثّ جميع التأثيرات المتحركة من
> الحاسوب بمعدل 10 إطارات في الثانية (مثل SteelSeries Engine في Windows) وتتوقف عند إغلاق اللوحة أو
> الأداة (يبقى LED على آخر لون). إعادة تعيين الأزرار والماكرو من خصائص تعريف Windows و**غير منفذة**
> هنا (على لينكس استخدم `input-remapper` أو ما يشابهه).

## التثبيت

المتطلبات: لينكس مع `hidraw` (أي توزيعة حديثة) و Python ≥ 3.10 (المكتبة القياسية فقط).

**الطريقة 1: حزمة `.deb`** (من [GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases)):

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
```

تثبّت الحزمة `/usr/bin/sims4-mousectl` و `sims4-mouse-panel` و `sims4-mouse-tray` وحزمة Python
(`/usr/lib/sims4-mousectl`) وقاعدة udev ومدخلَي قائمة التطبيقات (Sims 4 Mouse Panel / Sims 4 Mouse Tray)
والأيقونة والوثائق (`Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1` لشريط النظام).
الإزالة: `sudo apt remove sims4-mousectl`.

**الطريقة 2: من المصدر**

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # قاعدة udev + 3 مشغلات + مدخلا القائمة والأيقونة
sims4-mousectl info
```

يمكن التشغيل مباشرة من المستودع أيضًا: `./bin/sims4-mousectl --help` و `./bin/sims4-mouse-panel` و
`./bin/sims4-mouse-tray`. إذا كان الماوس موصولًا فأعد وصله مرة واحدة. الإزالة:
`sudo ./install.sh --uninstall`.

## كيف تبدأ

بعد التثبيت يظهر مدخلان في قائمة التطبيقات (ابحث عن «Sims 4»؛ انقر بزر الفأرة الأيمن لتثبيته في الشريط):

* **Sims 4 Mouse Panel**: يفتح اللوحة في المتصفح ويُبقي أيقونة دائمة في شريط النظام؛
* **Sims 4 Mouse Tray**: يشغّل أيقونة شريط النظام فقط.

```sh
sims4-mouse-panel                   # اللوحة في المتصفح (--tray لأيقونة شريط النظام)
sims4-mouse-tray                    # أيقونة شريط النظام فقط (لغة النظام)
sims4-mouse-panel --lang ar         # فرض لغة الواجهة
sims4-mousectl --help               # مساعدة الأداة
```

## أمثلة على سطر الأوامر

```sh
sims4-mousectl color '#19ff00'           # أخضر Sims ثابت
sims4-mousectl color red --save          # الحفظ أيضًا في ذاكرة الفلاش
sims4-mousectl preset spectrum           # نبض قوس قزح (Ctrl-C للإيقاف)
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

تحتاج إلى صلاحية كتابة على عقدة hidraw للماوس. عند ظهور `permission denied` أعد وصل الماوس أو شغّل
`install.sh` (أو ثبّت حزمة .deb) أو استخدم `sudo` مؤقتًا.

## الوثائق

* README: [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · **العربية**
* ملاحظات التنفيذ: [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
* المرجع التقني (البروتوكول، الخيوط، أمان HTTP، الحزم): [docs/TECHNICAL.md](docs/TECHNICAL.md)
* الاختبارات (106 اختبارات وحدة، 42 فحص واجهة، 11 فحص أجهزة عبر usbmon): [docs/TESTING.md](docs/TESTING.md)
* هندسة البروتوكول العكسية: [docs/protocol.md](docs/protocol.md)
* الإصدار والحزم: [docs/RELEASE.md](docs/RELEASE.md) · سجل التغييرات: [CHANGELOG.md](CHANGELOG.md) · التقدم: [PROGRESS.md](PROGRESS.md) · المساهمة: [CONTRIBUTING.md](CONTRIBUTING.md)

تم التحقق على جهاز حقيقي (firmware 1.50): ألوان ثابتة، وعرض تأثيرات لمدة 27 ثانية أكده المالك،
وبقاء `--save` بعد إعادة الوصل، وبث Color Shift بخطوة 100 مللي ثانية، وإطار الحفظ `09 00`.
قُياس معدل 125 هرتز: 124.4 هرتز (إعدادات CPI و 250/500 هرتز مستنبطة من الوصف؛ القياس المستقل عمل لاحق).
الواجهة: English / 简体中文 / 繁體中文 / 日本語؛ README بـ 9 لغات.

## القيود

* إعادة تعيين الأزرار والماكرو غير منفذة (قائمة ACTIONS ومناطق B1–B5 لمطابقة الشكل فقط).
* التأثيرات المتحركة تُبَثّ من الحاسوب بـ 10 إطارات/ثانية وتتوقف عند الإغلاق؛ السطوع تحجيم برمجي لقيم RGB.
* تحتاج أيقونة شريط النظام إلى StatusNotifierWatcher (إضافة AppIndicator في GNOME أو KDE)؛ وعند غياب
  مكتبات GTK يتم التحويل تلقائيًا إلى لوحة المتصفح.
* الجهاز المدعوم الوحيد: `1038:1386`.

## الترخيص وإخلاء المسؤولية

مشروع مجتمعي غير رسمي، غير تابع لـ SteelSeries أو EA وغير معتمد منهما. «SteelSeries» و «The Sims 4»
علامتان تجاريتان لمالكيهما. لا يتضمن المستودع أي ملفات ثنائية أو برامج ثابتة أو عناصر واجهة من الشركة
المصنعة؛ رسم الماوس والأيقونة من إنشاء SVG أصلي. الرخصة [MIT](LICENSE).

> AI生成