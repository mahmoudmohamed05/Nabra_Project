# Nabra - لوحة تحكم تحليل مكالمات خدمة العملاء (MVP)
# التشغيل:  streamlit run app.py
import json, os
import pandas as pd
import streamlit as st
import analyzer

st.set_page_config(page_title="Nabra", page_icon="📞", layout="wide")

st.markdown("""
<style>
html, body, [class*="css"] { direction: rtl; text-align: right; }
.block-container { padding-top: 2rem; }
.tr-box { background:#f6f7f9; border-radius:10px; padding:14px 16px; line-height:2; color:#1f2937; white-space:pre-wrap; }
.ev { background:#ecfdf5; border-right:4px solid #10b981; padding:6px 10px; border-radius:6px; margin:4px 0; color:#065f46;}
.miss { background:#fef2f2; border-right:4px solid #ef4444; padding:6px 10px; border-radius:6px; margin:4px 0; color:#991b1b;}
.alert { background:#fffbeb; border-right:4px solid #f59e0b; padding:6px 10px; border-radius:6px; margin:4px 0; color:#92400e;}
</style>
""", unsafe_allow_html=True)

CRITERIA = {
    "greeting": "الترحيب", "address": "تأكيد العنوان", "upsell": "عرض إضافة",
    "recap": "مراجعة الطلب", "total_eta": "الإجمالي والوقت",
    "payment": "طريقة الدفع", "closing": "الختام",
}
SENT = {"positive": "إيجابي", "neutral": "محايد", "negative": "سلبي"}
SENT_ICON = {"positive": "🟢", "neutral": "🟡", "negative": "🔴"}
A_FILE, C_FILE = "analysis.json", "calls_v2.json"


def load():
    a = json.load(open(A_FILE, encoding="utf-8"))
    c = json.load(open(C_FILE, encoding="utf-8"))
    return a, c


def score_of(v):
    return round(sum(x["score"] for x in v["qa"].values()) / len(CRITERIA) * 100)


def render_detail(v, text):
    """عرض نتيجة مكالمة واحدة: ملخص + بنود بأدلتها + النص."""
    d1, d2, d3 = st.columns(3)
    d1.metric("السكور", f"{score_of(v)}%")
    d2.metric("المشاعر", f"{SENT_ICON[v['sentiment']]} {SENT[v['sentiment']]}")
    d3.markdown(f"**النية**<br>{v['intent']}", unsafe_allow_html=True)
    st.info(v["summary"])
    for al in v["alerts"]:
        st.markdown(f"<div class='alert'>🚨 {al}</div>", unsafe_allow_html=True)

    t1, t2 = st.columns(2)
    with t1:
        st.markdown("**تقييم الجودة (مع الدليل من النص)**")
        for key, label in CRITERIA.items():
            x = v["qa"][key]
            if x["score"]:
                st.markdown(f"<div class='ev'>✅ <b>{label}</b><br>«{x['evidence']}»</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='miss'>❌ <b>{label}</b> — لم يتم رصده</div>", unsafe_allow_html=True)
    with t2:
        st.markdown("**النص المفرّغ (بعد إخفاء البيانات الشخصية)**")
        st.markdown(f"<div class='tr-box'>{analyzer.mask(text)}</div>", unsafe_allow_html=True)
        st.caption("التفريغ آلي وقد يحتوي أخطاء في الأسماء والأرقام.")


def render_dashboard():
    analysis, calls = load()
    rows = []
    for k, v in analysis.items():
        if "qa" not in v:
            continue
        rows.append({"المكالمة": k, "السكور %": score_of(v), "المشاعر": SENT[v["sentiment"]],
                     "تنبيهات": len(v["alerts"]), "النية": v["intent"], "_s": v["sentiment"]})
    df = pd.DataFrame(rows)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("عدد المكالمات", len(df))
    c2.metric("متوسط السكور", f"{df['السكور %'].mean():.0f}%")
    c3.metric("مكالمات بتنبيهات", int((df['تنبيهات'] > 0).sum()))
    c4.metric("مشاعر سلبية", int((df['_s'] == "negative").sum()))
    st.divider()

    left, right = st.columns([3, 2])
    with left:
        st.subheader("المكالمات")
        st.dataframe(df.drop(columns="_s"), hide_index=True, width="stretch",
                     column_config={"السكور %": st.column_config.ProgressColumn("السكور %", min_value=0, max_value=100, format="%d%%")})
    with right:
        st.subheader("نسبة الالتزام بكل بند")
        for key, label in CRITERIA.items():
            pct = sum(v["qa"][key]["score"] for v in analysis.values() if "qa" in v) / len(df) * 100
            color = "#10b981" if pct >= 70 else "#f59e0b" if pct >= 40 else "#ef4444"
            st.markdown(
                f"<div style='margin:6px 0'><div style='display:flex;justify-content:space-between;font-size:14px'>"
                f"<span>{label}</span><b>{pct:.0f}%</b></div>"
                f"<div style='background:#e5e7eb;border-radius:6px;height:10px'>"
                f"<div style='width:{pct}%;background:{color};height:10px;border-radius:6px'></div></div></div>",
                unsafe_allow_html=True)

    st.subheader("🚨 التنبيهات")
    any_alert = False
    for k, v in analysis.items():
        for al in v.get("alerts", []):
            any_alert = True
            st.markdown(f"<div class='alert'><b>{k}</b> — {al}</div>", unsafe_allow_html=True)
    if not any_alert:
        st.success("لا توجد تنبيهات")

    st.divider()
    st.subheader("تفاصيل مكالمة")
    sel = st.selectbox("اختر المكالمة", df["المكالمة"].tolist())
    render_detail(analysis[sel], calls.get(sel, ""))


def api_key():
    key = os.environ.get("GEMINI_API_KEY", "")
    try:
        key = key or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    return key


def save_result(result, text):
    """يضيف المكالمة الجديدة لملفات الداشبورد فتظهر في التبويب الأول."""
    analysis, calls = load()
    n = 1
    while f"upload_{n}" in analysis:
        n += 1
    name = f"upload_{n}"
    analysis[name], calls[name] = result, text
    json.dump(analysis, open(A_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(calls, open(C_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return name


def render_upload():
    st.subheader("تحليل مكالمة جديدة")
    st.caption("ارفع تسجيل المكالمة، وسيتم تفريغه وتحليله وتقييمه تلقائيًا.")

    key = api_key() or st.text_input("مفتاح جيميناي", type="password",
                                     help="يُحفظ في هذه الجلسة فقط. أو ضعه في متغير البيئة GEMINI_API_KEY")
    up = st.file_uploader("ملف الصوت", type=list(analyzer.MIME.keys()))
    if not up:
        return
    st.audio(up.getvalue())
    if len(up.getvalue()) > 15 * 1024 * 1024:
        st.warning("الملف أكبر من 15 ميجا، قد يفشل الرفع. جرّب ملفًا أقصر.")

    if st.button("ابدأ التحليل", type="primary", disabled=not key):
        try:
            client = analyzer.get_client(key)
            with st.status("جارٍ المعالجة...", expanded=True) as status:
                st.write("1) تفريغ الصوت إلى نص")
                text = analyzer.transcribe(client, up.getvalue(), up.name.rsplit(".", 1)[-1])
                st.write("2) تحليل المكالمة وتقييمها")
                result = analyzer.analyze(client, text)
                status.update(label="تمت المعالجة", state="complete")
            st.session_state["last"] = (result, text)
        except Exception as e:
            st.error(f"حدث خطأ: {str(e)[:200]}")
    if not key:
        st.info("أدخل مفتاح جيميناي لتفعيل الزر.")

    if "last" in st.session_state:
        result, text = st.session_state["last"]
        st.divider()
        render_detail(result, text)
        if st.button("حفظ في لوحة التحكم"):
            name = save_result(result, text)
            del st.session_state["last"]
            st.success(f"تم الحفظ باسم {name}. افتح تبويب لوحة التحكم لرؤيتها.")


st.title("📞 Nabra — تحليل جودة المكالمات")
tab1, tab2 = st.tabs(["لوحة التحكم", "تحليل مكالمة جديدة"])
with tab1:
    render_dashboard()
with tab2:
    render_upload()
