# Case study: Telco churn, a model a manager can argue with

**Live dashboard.** https://moamen-altanahy.github.io/telco-churn-prediction/ ·
**Status.** https://moamen-altanahy.github.io/telco-churn-prediction/status.html ·
**Code.** https://github.com/moamen-altanahy/telco-churn-prediction

Numbers below come from `status.json` (CI run 50415378331, 19 December 2026) and from the pipeline output in
`data/summary.json`.

## The problem

A subscription business knows it loses customers and does not know which ones or why. A churn model that
only reports an AUC answers neither question: it does not say what to do on Monday, and it does not say what a
retention campaign would earn. The useful version names the drivers, scores a customer in front of the person
who will call them, and puts the campaign arithmetic on the same screen.

## What was built

A dashboard over IBM's Telco Customer Churn dataset: 7,043 customers, 1,869 churned (26.54%). It shows churn
by contract, internet type, payment method, tenure band and charge band; the metrics of three models on the
same held-out split; a what-if predictor where sliders build a customer and the score updates as they move;
and a campaign calculator that takes a threshold, an offer cost, a success rate and months kept, and computes
contacted customers, churners reached, revenue kept and net benefit on the real held-out customers.

## How it is put together

`pipeline.py` trains and exports; the dashboard is a static page under `docs/` on GitHub Pages; a FastAPI app
serves the same aggregates over HTTP and stores saved scenarios and audit rows in Postgres when
`DATABASE_URL` is set. Detail in `docs/ARCHITECTURE.md`; the reasoning in `docs/DECISIONS.md`.

## The hard parts, and what was done about them

**A model that has to run in the browser.** The page scores a customer locally from exported weights, so the
sliders are instant. The risk is that the export drifts from scikit-learn; a test asserts the exported weights
reproduce the library's probabilities within 0.001, which is the only thing keeping two implementations honest.

**Choosing the model that loses on AUC.** Random forest and gradient boosting reach 0.842 and 0.844 against
the logistic regression's 0.838. The dashboard ships the simpler one because 0.006 AUC is noise here and a
coefficient can be explained to the person who has to act on it.

**A campaign calculator that does not invent data.** The dataset has no campaign history and no offer
economics, so those four inputs are the user's and are labelled as assumptions in the UI. What is real is the
denominator: the held-out customers, who churned and who did not.

**Messy rows kept, not cleaned away.** The 11 blank `TotalCharges` rows are new customers with tenure 0; the
pipeline keeps them, and a test asserts every breakdown still adds up to 7,043 and to the overall rate.

## Numbers, measured

| Measure | Number | Where it came from |
| --- | --- | --- |
| Tests | 48 (39 unit, 9 end-to-end), 0 failed | `status.json`, run 50415378331 |
| Coverage | 76.1% statements, branches, functions and lines | the coverage summary of that run |
| Response time | p95 48.4 ms over 200 requests, 0 errors | the load test in that run |
| Model | AUC 0.838, accuracy 79.4%, recall 52.9%, precision 63.5% on 1,409 held-out customers | `data/summary.json` |
| Dataset | 7,043 customers, 1,869 churned (26.54%) | the IBM dataset and `data/summary.json` |

## What is deliberately not there

No deep learning and no feature store: the dataset is small and a coefficient beats an ensemble here. No
dataset table in Postgres, so no restore drill for the data itself; the artifact is in the repo and the
pipeline reproduces it. No claim that the campaign numbers are a forecast: three of the four inputs are the
user's.

---

# دراسة حالة: تسرّب عملاء الاتصالات — موديل يقدر المدير يناقشه

**الداشبورد الشغال.** https://moamen-altanahy.github.io/telco-churn-prediction/ ·
**صفحة الحالة.** https://moamen-altanahy.github.io/telco-churn-prediction/status.html ·
**الكود.** https://github.com/moamen-altanahy/telco-churn-prediction

الأرقام تحت من `status.json` (تشغيل 50415378331، 19 ديسمبر 2026) ومن مخرجات الـpipeline في `data/summary.json`.

## المشكلة

شركة اشتراكات عارفة إنها بتخسر عملاء ومش عارفة مين ولا ليه. موديل تسرّب بيقول AUC بس مش بيجاوب ولا سؤال:
مش بيقول تعمل إيه يوم الاثنين، ولا الكامبين هيكسب كام. النسخة المفيدة بتسمّي الأسباب، وبتسكور العميل قدام
اللي هيكلمه، وبتخلي حساب الكامبين على نفس الشاشة.

## إيه اللي اتبنى

داشبورد على داتاسيت IBM لتسرّب عملاء الاتصالات: 7,043 عميل، 1,869 منهم سابوا (26.54%). بيعرض التسرّب حسب
نوع العقد والإنترنت وطريقة الدفع وشريحة المدة وشريحة الفاتورة؛ ومقاييس تلات موديلات على نفس التقسيم؛ ومتنبئ
what-if بسلايدرز بتبني عميل والسكور بيتغير مع الحركة؛ وحاسبة كامبين بتاخد حد وقرر تكلفة عرض ونسبة نجاح وعدد
شهور محتفظ بيها، وبتحسب العملاء اللي هتتواصل معاهم واللي هيتنقذوا والإيراد المحتفظ بيه والصافي على عملاء
الاختبار الحقيقيين.

## إزاي مبني

`pipeline.py` بيدرّب ويصدّر؛ والداشبورد صفحة ثابتة في `docs/` على GitHub Pages؛ وتطبيق FastAPI بيقدم نفس
التجميعات على HTTP وبيخزن السيناريوهات وسطور التدقيق في Postgres لو `DATABASE_URL` متظبط. التفاصيل في
`docs/ARCHITECTURE.md` والقرارات في `docs/DECISIONS.md`.

## أصعب الحاجات، وإيه اللي اتعمل فيها

**موديل لازم يشتغل في المتصفح.** الصفحة بتسكور العميل محليًا من أوزان مصدّرة، فالسلايدرز فورية. والخطر إن
التصدير يبعد عن scikit-learn؛ وفيه اختبار بيتأكد إن الأوزان المصدّرة بتطلع نفس احتمالات المكتبة في حدود
0.001، وده اللي بيخلي التنفيذين أمناء.

**اختيار الموديل اللي خسران في الـAUC.** Random forest وgradient boosting بيوصلوا 0.842 و0.844 مقابل 0.838
للوجستيك. الداشبورد بيشحن الأبسط لأن 0.006 AUC ضوضاء هنا، والمعامل يقدر حد يشرحه للشخص اللي هيتصرف.

**حاسبة كامبين مش بتخترع داتا.** الداتاسيت مفيهوش تاريخ كامبينات ولا اقتصاديات عرض، فالأربع مدخلات بتوع
المستخدم ومكتوب عليها افتراضات في الواجهة. الحقيقي هو المقام: عملاء الاختبار، مين ساب ومين فضل.

**سطور ملخبطة اتحفظت مش اتنضفت.** الـ11 سطر اللي فيهم `TotalCharges` فاضي هما عملاء جدد بمدة 0؛ الـpipeline
بيحتفظ بيهم، واختبار بيتأكد إن كل تحليل لسه بيجمع لـ7,043 وللنسبة الكلية.

## الأرقام، مقاسة

| المقياس | الرقم | مصدره |
| --- | --- | --- |
| الاختبارات | 48 (39 unit و9 end-to-end)، صفر فاشل | `status.json`، تشغيل 50415378331 |
| التغطية | 76.1% في statements وbranches وfunctions وlines | ملخص التغطية لنفس التشغيل |
| زمن الاستجابة | p95 = 48.4 مللي ثانية على 200 طلب، صفر أخطاء | اختبار الضغط في نفس التشغيل |
| الموديل | AUC 0.838، دقة 79.4%، recall 52.9%، precision 63.5% على 1,409 عميل اختبار | `data/summary.json` |
| البيانات | 7,043 عميل، 1,869 سابوا (26.54%) | داتاسيت IBM و`data/summary.json` |

## اللي مش موجود بالقصد

مفيش deep learning ولا feature store: الداتا صغيرة والمعامل بيكسب الـensemble هنا. مفيش جدول للداتا في
Postgres، يعني مفيش اختبار استعادة للبيانات نفسها؛ الأرتيفاكت في الريبو والـpipeline بيعيد إنتاجه. ومفيش
ادعاء إن أرقام الكامبين تنبؤ: تلاتة من أربع مدخلات بتاعة المستخدم.
