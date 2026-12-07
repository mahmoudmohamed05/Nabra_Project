# محلل المكالمات: تفريغ الصوت ثم تحليله بنموذج اللغة (جيميني)
import json, re, time
from google import genai
from google.genai import types

CANDIDATES = ["gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-flash-latest"]

CRITERIA = {
    "الترحيب": "greeting", "العنوان": "address", "عرض_إضافة": "upsell",
    "مراجعة_الطلب": "recap", "الإجمالي_والوقت": "total_eta",
    "الدفع": "payment", "الختام": "closing",
}
SENT_FROM_AR = {"إيجابي": "positive", "محايد": "neutral", "سلبي": "negative"}

RUBRIC = """بنود التقييم (الدرجة 1 لو البند تحقق، 0 لو لم يتحقق):
الترحيب: الموظف رحّب بالعميل بوضوح في بداية المكالمة
العنوان: الموظف أكّد العنوان أو سأل عن علامة مميزة
عرض_إضافة: الموظف عرض إضافة أو مشروب أو عرض
مراجعة_الطلب: الموظف راجع الطلب على العميل قبل الإنهاء
الإجمالي_والوقت: الموظف ذكر الإجمالي ووقت التوصيل
الدفع: الموظف أكّد طريقة الدفع (كاش أو أونلاين)
الختام: الموظف أنهى المكالمة بشكل مهذب"""

EXAMPLE = {
    "الملخص": "جملتان تلخصان المكالمة",
    "النية": "عبارة قصيرة",
    "المشاعر": "إيجابي أو محايد أو سلبي",
    "التقييم": {k: {"الدرجة": 0, "الدليل": ""} for k in CRITERIA},
    "التنبيهات": ["مشكلة حقيقية إن وُجدت"],
}

PROMPT_HEAD = """أنت مراجع جودة في مركز اتصال لمطعم. النص التالي تفريغ آلي بالعامية المصرية، وقد يحتوي على أخطاء في الأسماء والأرقام، ولا يحدد من هو المتكلم.
المطلوب:
1. استنتج من السياق من هو الموظف ومن هو العميل.
2. لخّص المكالمة في جملتين.
3. حدّد نية العميل في عبارة قصيرة، ومشاعره (إيجابي أو محايد أو سلبي).
4. قيّم أداء الموظف فقط، ولا تحاسبه على كلام العميل.
5. الدليل اقتباس حرفي قصير من النص يثبت الدرجة 1، ويُترك فارغًا إذا كانت الدرجة 0. لا تخترع اقتباسات.
6. التنبيهات مشاكل حقيقية فقط (شكوى، غضب، خطأ في السعر، مشكلة في الدفع أو الموقع، نقص صنف). اترك القائمة فارغة إن لم توجد مشاكل.
7. إذا كان النص ناقصًا ولا يظهر فيه كلام الموظف، أعطِ 0 للبنود غير الظاهرة.

""" + RUBRIC + """

أرجع JSON فقط بالمفاتيح العربية التالية بنفس الشكل:
""" + json.dumps(EXAMPLE, ensure_ascii=False, indent=1) + """

النص:
"""

TRANSCRIBE_PROMPT = """فرّغ هذه المكالمة الصوتية حرفيًا بالعامية المصرية كما تُسمع، من غير تلخيص ولا إضافة.
اكتب كل جملة في سطر، وابدأها بـ «الموظف:» أو «العميل:» إذا كان المتكلم واضحًا.
أرجع النص فقط."""

MIME = {"wav": "audio/wav", "mp3": "audio/mpeg", "m4a": "audio/mp4", "mp4": "audio/mp4",
        "ogg": "audio/ogg", "flac": "audio/flac", "aac": "audio/aac"}


def mask(t):
    t = re.sub(r"(?<!\d)(?:\+?20|0)?1[0-25]\d{8}(?!\d)", "[رقم_تليفون]", t)
    return re.sub(r"\d{6,}", "[رقم]", t)


def normalize(d):
    qa = {}
    for ar, en in CRITERIA.items():
        x = d["التقييم"].get(ar, {})
        qa[en] = {"score": 1 if int(x.get("الدرجة", 0)) else 0, "evidence": x.get("الدليل", "") or ""}
    return {
        "summary": d.get("الملخص", ""),
        "intent": d.get("النية", ""),
        "sentiment": SENT_FROM_AR.get(d.get("المشاعر", "محايد"), "neutral"),
        "qa": qa,
        "alerts": d.get("التنبيهات", []) or [],
    }


def get_client(api_key):
    return genai.Client(api_key=api_key)


def _generate(client, contents, json_mode):
    cfg = types.GenerateContentConfig(
        response_mime_type="application/json" if json_mode else None,
        http_options=types.HttpOptions(timeout=120000))
    last = None
    for model in CANDIDATES:
        for attempt in range(2):
            try:
                return client.models.generate_content(model=model, contents=contents, config=cfg).text
            except Exception as e:
                last = e
                time.sleep(3)
    raise RuntimeError(f"تعذر الاتصال بالنموذج: {str(last)[:150]}")


def transcribe(client, audio_bytes, ext):
    part = types.Part.from_bytes(data=audio_bytes, mime_type=MIME.get(ext.lower(), "audio/wav"))
    return _generate(client, [TRANSCRIBE_PROMPT, part], json_mode=False).strip()


def analyze(client, text):
    raw = _generate(client, PROMPT_HEAD + mask(text), json_mode=True)
    return normalize(json.loads(raw[raw.find("{"): raw.rfind("}") + 1]))
