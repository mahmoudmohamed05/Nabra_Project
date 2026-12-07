# Nabra - لوحة تحكم تحليل جودة مكالمات خدمة العملاء
# التشغيل:  streamlit run app.py
import json, os, re
from html import escape
import streamlit as st
import analyzer

st.set_page_config(page_title="Nabra", page_icon="🎙️", layout="wide")

A_FILE, C_FILE = "analysis.json", "calls_v2.json"
CRITERIA = {
    "greeting": "الترحيب", "address": "تأكيد العنوان", "upsell": "عرض إضافة",
    "recap": "مراجعة الطلب", "total_eta": "الإجمالي والوقت",
    "payment": "طريقة الدفع", "closing": "الختام",
}
SENT = {"positive": "إيجابي", "neutral": "محايد", "negative": "سلبي"}
SENT_COLOR = {"positive": "#1E8F5A", "neutral": "#D9951A", "negative": "#C8453B"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');
:root{--navy:#14283D;--orange:#F2933A;--green:#1E8F5A;--amber:#D9951A;--red:#C8453B;
--bg:#F3F5F8;--card:#FFFFFF;--line:#E3E8EF;--muted:#6B7A8C;--ink:#1B2A3B;}
html, body, [class*="css"], .stApp, button, input, textarea{font-family:'Cairo','Segoe UI',Tahoma,sans-serif !important;}
.stApp{background:var(--bg);direction:rtl;}
.block-container{padding-top:1.2rem;padding-bottom:4rem;max-width:1280px;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu, footer{visibility:hidden;}
h1,h2,h3{color:var(--navy);}

/* الشريط العلوي */
.hero{background:var(--navy);border-radius:22px;padding:26px 32px;display:flex;align-items:center;gap:22px;position:relative;overflow:hidden;margin-bottom:22px;}
.hero:after{content:"";position:absolute;left:0;right:0;bottom:0;height:5px;background:linear-gradient(90deg,#F2933A,#F2933A 35%,#3F6296 35%,#3F6296 60%,#1E8585 60%,#1E8585);}
.logo{width:62px;height:62px;border-radius:17px;background:#0E1D2E;border:1.5px solid rgba(255,255,255,.14);display:flex;align-items:center;justify-content:center;gap:4px;flex:none;direction:ltr;}
.logo i{display:block;width:6px;border-radius:3px;background:var(--orange);}
.hero>div:nth-child(2){flex:1;text-align:right;}
.hero h1{color:#fff;font-size:38px;font-weight:800;margin:0;line-height:1.1;letter-spacing:0;}
.hero p{color:#B9C6D6;margin:4px 0 0;font-size:16px;}
.hero .pill{margin-right:auto;background:rgba(242,147,58,.16);color:#FFC48A;border:1px solid rgba(242,147,58,.4);padding:5px 14px;border-radius:99px;font-size:13px;font-weight:600;}

/* عناوين الأقسام */
.sec{display:flex;align-items:center;gap:12px;margin:30px 0 14px;}
.sec .bar{width:6px;height:28px;border-radius:3px;background:var(--orange);}
.sec h2{font-size:22px;font-weight:800;margin:0;color:var(--navy);}
.sec .sub{color:var(--muted);font-size:14px;margin-right:auto;}

/* بطاقات عامة */
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px 22px;box-shadow:0 1px 2px rgba(20,40,61,.04);}
.card h3{font-size:16px;font-weight:700;margin:0 0 12px;color:var(--navy);}

/* الخطوات */
.steps{display:flex;gap:12px;margin-bottom:14px;}
.step{flex:1;display:flex;align-items:center;gap:12px;background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 16px;color:var(--muted);}
.step .n{width:32px;height:32px;border-radius:10px;background:#EDF1F6;display:flex;align-items:center;justify-content:center;font-weight:800;flex:none;}
.step b{display:block;color:inherit;font-size:15px;}
.step small{font-size:12px;}
.step.on{border-color:var(--orange);color:var(--navy);background:#FFF8F0;}
.step.on .n{background:var(--orange);color:#fff;}
.step.done{color:var(--navy);}
.step.done .n{background:var(--green);color:#fff;}

/* مؤشرات */
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;}
.kpi{background:#fff;border:1px solid var(--line);border-radius:18px;padding:18px 20px;border-top:5px solid var(--c);}
.kpi .l{color:var(--muted);font-size:14px;font-weight:600;}
.kpi .v{font-size:40px;font-weight:800;color:var(--c);line-height:1.15;margin-top:4px;}
.kpi .s{color:var(--muted);font-size:12.5px;margin-top:2px;}

/* شريط التقدم */
.pb{background:#E9EEF4;border-radius:99px;height:10px;overflow:hidden;}
.pb i{display:block;height:100%;border-radius:99px;}
.crow{margin:12px 0;}
.crow .t{display:flex;justify-content:space-between;font-size:14.5px;margin-bottom:5px;color:var(--ink);}
.stack{display:flex;height:16px;border-radius:99px;overflow:hidden;background:#E9EEF4;}
.legend{display:flex;gap:16px;flex-wrap:wrap;margin-top:10px;font-size:13.5px;color:var(--ink);}
.legend span:before{content:"";display:inline-block;width:11px;height:11px;border-radius:4px;background:var(--c);margin-left:6px;vertical-align:-1px;}

/* جدول المكالمات */
.tbl{display:flex;flex-direction:column;}
.tr{display:grid;grid-template-columns:1.1fr 2.2fr 1fr 1.6fr .7fr;gap:14px;align-items:center;padding:13px 6px;border-bottom:1px solid var(--line);font-size:14.5px;}
.tr:last-child{border-bottom:none;}
.tr.h{color:var(--muted);font-size:13px;font-weight:700;padding-top:2px;}
.tr .nm{font-weight:700;color:var(--navy);}
.chip{display:inline-block;padding:3px 12px;border-radius:99px;font-size:13px;font-weight:700;background:color-mix(in srgb,var(--c) 14%,white);color:var(--c);}
.sc{display:flex;align-items:center;gap:10px;}
.sc .pb{flex:1;}
.sc b{min-width:42px;text-align:left;direction:ltr;color:var(--ink);}
.badge{display:inline-flex;min-width:28px;height:28px;border-radius:9px;align-items:center;justify-content:center;font-weight:800;font-size:14px;}
.badge.z{background:#EDF1F6;color:var(--muted);}
.badge.a{background:#FDF0DA;color:#A86B00;}

/* التنبيهات */
.alert{display:flex;gap:12px;align-items:flex-start;background:#FFF7E8;border:1px solid #F5DDAE;border-right:5px solid var(--amber);border-radius:12px;padding:11px 14px;margin:8px 0;color:#7A4E00;font-size:14.5px;}
.alert b{color:#5C3A00;white-space:nowrap;}
.none{color:var(--green);font-weight:700;background:#EAF7F0;border:1px solid #BFE6D2;border-radius:12px;padding:12px 16px;}

/* تفاصيل المكالمة */
.top{display:grid;grid-template-columns:230px 1fr;gap:18px;}
.gauge{display:flex;flex-direction:column;align-items:center;justify-content:center;}
.gauge .cap{color:var(--muted);font-size:13px;margin-top:2px;}
.facts{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:12px;}
.fact{background:#F6F8FB;border:1px solid var(--line);border-radius:12px;padding:8px 14px;font-size:14px;}
.fact small{display:block;color:var(--muted);font-size:12px;}
.summary{font-size:16px;line-height:1.9;color:var(--ink);}
.crits{display:grid;grid-template-columns:1fr 1fr;gap:12px;}
.crit{display:flex;gap:12px;border-radius:14px;padding:12px 14px;border:1px solid var(--line);background:#fff;border-right:5px solid var(--c);}
.crit .ic{width:30px;height:30px;border-radius:50%;background:var(--c);color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;flex:none;}
.crit .ct{font-weight:800;color:var(--navy);font-size:15px;}
.crit .cq{color:#3A4B5E;font-size:13.5px;line-height:1.7;margin-top:2px;}
.crit.no .cq{color:var(--muted);}
.chat{display:flex;flex-direction:column;gap:8px;max-height:430px;overflow:auto;padding:4px;}
.msg{max-width:86%;padding:9px 14px;border-radius:14px;font-size:14.5px;line-height:1.85;}
.msg small{display:block;font-weight:800;font-size:12px;margin-bottom:1px;}
.msg.e{align-self:flex-start;background:#E8EEF6;color:#1B2F47;border-top-right-radius:4px;}
.msg.e small{color:#3F6296;}
.msg.c{align-self:flex-end;background:#FFF0DD;color:#4A3414;border-top-left-radius:4px;}
.msg.c small{color:#B86A12;}
.msg.n{align-self:stretch;max-width:100%;background:#F3F5F8;color:var(--ink);}
.note{color:var(--muted);font-size:12.5px;margin-top:8px;}

/* عناصر Streamlit */
div[data-testid="stFileUploaderDropzone"]{border:2px dashed var(--orange);background:#FFFAF4;border-radius:16px;}
div[data-testid="stFileUploader"] section{direction:ltr;}
.stButton>button{border-radius:12px;font-weight:700;padding:.55rem 1.4rem;font-family:'Cairo',sans-serif;}
.stButton>button[kind="primary"]{background:var(--navy);border-color:var(--navy);color:#fff;}
.stButton>button[kind="primary"]:hover{background:#1E3B58;border-color:#1E3B58;}
div[data-baseweb="select"]>div{border-radius:12px;}
@media (max-width:900px){.kpis{grid-template-columns:1fr 1fr;}.top,.crits{grid-template-columns:1fr;}.steps{flex-direction:column;}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------- أدوات مساعدة ----------
def esc(t):
    """تهريب HTML، مع تعطيل الرموز الرياضية في Markdown."""
    return escape(str(t)).replace("$", "&#36;")


def html(s):
    st.markdown(re.sub(r"\n\s*", "", s), unsafe_allow_html=True)


def load():
    a = json.load(open(A_FILE, encoding="utf-8"))
    c = json.load(open(C_FILE, encoding="utf-8"))
    return {k: v for k, v in a.items() if "qa" in v}, c


def score_of(v):
    return round(sum(x["score"] for x in v["qa"].values()) / len(CRITERIA) * 100)


def level_color(p):
    return "#1E8F5A" if p >= 70 else "#D9951A" if p >= 40 else "#C8453B"


def label(k):
    m = re.fullmatch(r"call_(\d+)", k)
    if m:
        return f"مكالمة {int(m.group(1)) + 1}"
    m = re.fullmatch(r"upload_(\d+)", k)
    return f"مكالمة مرفوعة {m.group(1)}" if m else k


def section(title, sub=""):
    html(f"<div class='sec'><div class='bar'></div><h2>{esc(title)}</h2><span class='sub'>{esc(sub)}</span></div>")


def bar(pct, color):
    return f"<div class='pb'><i style='width:{pct}%;background:{color}'></i></div>"


def gauge(p):
    r, c = 62, 2 * 3.14159 * 62
    col = level_color(p)
    return (f"<div class='gauge'><svg width='160' height='160' viewBox='0 0 160 160'>"
            f"<circle cx='80' cy='80' r='{r}' fill='none' stroke='#E9EEF4' stroke-width='14'/>"
            f"<circle cx='80' cy='80' r='{r}' fill='none' stroke='{col}' stroke-width='14' stroke-linecap='round' "
            f"stroke-dasharray='{c * p / 100:.1f} {c:.1f}' transform='rotate(-90 80 80)'/>"
            f"<text x='80' y='88' text-anchor='middle' font-size='36' font-weight='800' fill='{col}' "
            f"font-family='Cairo,sans-serif'>{p}%</text></svg><div class='cap'>سكور الجودة</div></div>")


# ---------- تفاصيل مكالمة واحدة ----------
def render_detail(v, text):
    p = score_of(v)
    sc = SENT_COLOR[v["sentiment"]]
    ok = sum(x["score"] for x in v["qa"].values())
    html(f"""<div class='card top'>{gauge(p)}<div>
      <div class='facts'>
        <div class='fact'><small>المشاعر</small><span class='chip' style='--c:{sc}'>{SENT[v['sentiment']]}</span></div>
        <div class='fact'><small>النية</small><b>{esc(v['intent'])}</b></div>
        <div class='fact'><small>البنود المحققة</small><b>{ok} من {len(CRITERIA)}</b></div>
        <div class='fact'><small>التنبيهات</small><b>{len(v['alerts'])}</b></div>
      </div>
      <div class='summary'>{esc(v['summary'])}</div></div></div>""")

    for al in v["alerts"]:
        html(f"<div class='alert'><b>🚨 تنبيه</b><span>{esc(al)}</span></div>")

    left, right = st.columns([1.15, 1])
    with left:
        section("تقييم الجودة", "كل درجة معها دليل من نص المكالمة")
        cells = ""
        for key, lab in CRITERIA.items():
            x = v["qa"][key]
            if x["score"]:
                cells += (f"<div class='crit' style='--c:#1E8F5A'><div class='ic'>✓</div><div>"
                          f"<div class='ct'>{lab}</div><div class='cq'>«{esc(x['evidence'])}»</div></div></div>")
            else:
                cells += (f"<div class='crit no' style='--c:#C8453B'><div class='ic'>✕</div><div>"
                          f"<div class='ct'>{lab}</div><div class='cq'>لم يتم رصده في المكالمة</div></div></div>")
        html(f"<div class='crits'>{cells}</div>")
    with right:
        section("نص المكالمة", "بعد إخفاء البيانات الشخصية")
        msgs = ""
        for line in analyzer.mask(text).splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("الموظف:"):
                msgs += f"<div class='msg e'><small>الموظف</small>{esc(line[7:].strip())}</div>"
            elif line.startswith("العميل:"):
                msgs += f"<div class='msg c'><small>العميل</small>{esc(line[7:].strip())}</div>"
            else:
                msgs += f"<div class='msg n'>{esc(line)}</div>"
        html(f"<div class='card'><div class='chat'>{msgs}</div>"
             f"<div class='note'>التفريغ آلي وقد يحتوي أخطاء في الأسماء والأرقام.</div></div>")


# ---------- مفتاح جيميناي وحفظ النتائج ----------
def api_key():
    key = os.environ.get("GEMINI_API_KEY", "")
    try:
        key = key or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    return key


def save_result(result, text):
    analysis, calls = load()
    full = json.load(open(A_FILE, encoding="utf-8"))
    n = 1
    while f"upload_{n}" in full:
        n += 1
    name = f"upload_{n}"
    full[name], calls[name] = result, text
    json.dump(full, open(A_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(calls, open(C_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return name


# ---------- قسم رفع مكالمة جديدة ----------
def steps(active):
    items = [("رفع الصوت", "اختر ملف المكالمة"), ("التحليل", "تفريغ وتقييم تلقائي"), ("النتيجة", "داشبورد المكالمة")]
    out = ""
    for i, (t, s) in enumerate(items, 1):
        cls = "done" if i < active else "on" if i == active else ""
        n = "✓" if i < active else i
        out += f"<div class='step {cls}'><div class='n'>{n}</div><div><b>{t}</b><small>{s}</small></div></div>"
    html(f"<div class='steps'>{out}</div>")


def render_upload():
    section("تحليل مكالمة جديدة", "ارفع تسجيلًا واحصل على داشبورد كامل له")
    last = st.session_state.get("last")
    key = api_key()

    if last:
        steps(3)
    else:
        up_now = st.session_state.get("up_name")
        steps(2 if up_now else 1)

    if not last:
        if not key:
            key = st.text_input("مفتاح جيميناي", type="password",
                                help="يُحفظ في هذه الجلسة فقط. أو ضعه في secrets.toml أو متغير البيئة GEMINI_API_KEY")
        up = st.file_uploader("اسحب ملف الصوت هنا أو اضغط للاختيار", type=list(analyzer.MIME.keys()), key="uploader")
        st.session_state["up_name"] = up.name if up else None
        if up:
            st.audio(up.getvalue())
            if len(up.getvalue()) > 15 * 1024 * 1024:
                st.warning("الملف أكبر من 15 ميجا، قد يفشل الرفع. جرّب ملفًا أقصر.")
            if st.button("▶  ابدأ التحليل (Analysis)", type="primary", disabled=not key):
                try:
                    client = analyzer.get_client(key)
                    with st.status("جارٍ المعالجة...", expanded=True) as status:
                        st.write("1) تفريغ الصوت إلى نص")
                        text = analyzer.transcribe(client, up.getvalue(), up.name.rsplit(".", 1)[-1])
                        st.write("2) تحليل المكالمة وتقييمها")
                        result = analyzer.analyze(client, text)
                        status.update(label="تمت المعالجة", state="complete")
                    st.session_state["last"] = (result, text, up.name)
                    st.rerun()
                except Exception as e:
                    st.error(f"حدث خطأ: {str(e)[:200]}")
            if not key:
                st.info("أدخل مفتاح جيميناي لتفعيل الزر.")
        return

    result, text, fname = last
    html(f"<div class='sec' style='margin-top:6px'><div class='bar' style='background:#1E8F5A'></div>"
         f"<h2>داشبورد المكالمة الجديدة</h2><span class='sub'>{esc(fname)}</span></div>")
    render_detail(result, text)
    st.write("")
    b1, b2, _ = st.columns([1.5, 1.5, 3])
    if b1.button("💾  حفظ في لوحة التحكم", type="primary"):
        name = save_result(result, text)
        del st.session_state["last"]
        st.session_state["flash"] = f"تم الحفظ باسم «{label(name)}» وظهرت في لوحة التحكم بالأسفل."
        st.rerun()
    if b2.button("🎙️  تحليل مكالمة أخرى"):
        del st.session_state["last"]
        st.rerun()


# ---------- لوحة التحكم العامة ----------
def render_dashboard():
    analysis, calls = load()
    section("لوحة التحكم", "كل المكالمات المحفوظة")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    if not analysis:
        st.info("لا توجد مكالمات محفوظة بعد.")
        return

    n = len(analysis)
    scores = {k: score_of(v) for k, v in analysis.items()}
    avg = round(sum(scores.values()) / n)
    with_alerts = sum(1 for v in analysis.values() if v["alerts"])
    neg = sum(1 for v in analysis.values() if v["sentiment"] == "negative")
    html(f"""<div class='kpis'>
      <div class='kpi' style='--c:#14283D'><div class='l'>عدد المكالمات</div><div class='v'>{n}</div><div class='s'>تم تحليلها</div></div>
      <div class='kpi' style='--c:{level_color(avg)}'><div class='l'>متوسط السكور</div><div class='v'>{avg}%</div><div class='s'>من 7 بنود جودة</div></div>
      <div class='kpi' style='--c:#D9951A'><div class='l'>مكالمات بتنبيهات</div><div class='v'>{with_alerts}</div><div class='s'>تحتاج مراجعة</div></div>
      <div class='kpi' style='--c:#C8453B'><div class='l'>مشاعر سلبية</div><div class='v'>{neg}</div><div class='s'>من {n} مكالمة</div></div>
    </div>""")

    st.write("")
    left, right = st.columns([1.7, 1])
    with left:
        rows = ""
        for k, v in analysis.items():
            s = scores[k]
            na = len(v["alerts"])
            badge = f"<span class='badge {'a' if na else 'z'}'>{na}</span>"
            rows += (f"<div class='tr'><span class='nm'>{label(k)}</span><span>{esc(v['intent'])}</span>"
                     f"<span><span class='chip' style='--c:{SENT_COLOR[v['sentiment']]}'>{SENT[v['sentiment']]}</span></span>"
                     f"<span class='sc'>{bar(s, level_color(s))}<b>{s}%</b></span>{badge}</div>")
        html(f"<div class='card'><h3>المكالمات</h3><div class='tbl'>"
             f"<div class='tr h'><span>المكالمة</span><span>النية</span><span>المشاعر</span><span>السكور</span><span>تنبيهات</span></div>"
             f"{rows}</div></div>")
    with right:
        crow = ""
        for key, lab in CRITERIA.items():
            pct = round(sum(v["qa"][key]["score"] for v in analysis.values()) / n * 100)
            crow += f"<div class='crow'><div class='t'><span>{lab}</span><b>{pct}%</b></div>{bar(pct, level_color(pct))}</div>"
        html(f"<div class='card'><h3>نسبة الالتزام بكل بند</h3>{crow}</div>")
        st.write("")
        cnt = {s: sum(1 for v in analysis.values() if v["sentiment"] == s) for s in SENT}
        seg = "".join(f"<i style='width:{cnt[s] / n * 100}%;background:{SENT_COLOR[s]}'></i>" for s in SENT if cnt[s])
        leg = "".join(f"<span style='--c:{SENT_COLOR[s]}'>{SENT[s]} ({cnt[s]})</span>" for s in SENT)
        html(f"<div class='card'><h3>توزيع المشاعر</h3><div class='stack'>{seg}</div><div class='legend'>{leg}</div></div>")

    section("التنبيهات", "مشاكل رصدها النموذج")
    shown = False
    for k, v in analysis.items():
        for al in v["alerts"]:
            shown = True
            html(f"<div class='alert'><b>{label(k)}</b><span>{esc(al)}</span></div>")
    if not shown:
        html("<div class='none'>✓ لا توجد تنبيهات</div>")

    section("تفاصيل مكالمة", "اختر مكالمة لعرض تقييمها ونصها")
    sel = st.selectbox("اختر المكالمة", list(analysis), format_func=label, label_visibility="collapsed")
    render_detail(analysis[sel], calls.get(sel, ""))


# ---------- الصفحة ----------
bars = "".join(f"<i style='height:{h}px'></i>" for h in (14, 26, 38, 22, 30, 12))
html(f"""<div class='hero'><div class='logo'>{bars}</div><div>
  <h1>Nabra</h1><p>تحليل جودة مكالمات خدمة العملاء بالعامية المصرية، وكل درجة معها دليل</p></div>
  <span class='pill'>Pilot</span></div>""")
render_upload()
render_dashboard()