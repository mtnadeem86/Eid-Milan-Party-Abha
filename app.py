"""Eid Milan Party Booking - Streamlit + Groq (AI welcome text) + GitHub (data storage)."""
import base64, csv, html, io, json, os

import requests
import segno
import streamlit as st
import streamlit.components.v1 as components
from groq import Groq

# ---------------- Event settings (edit here) ----------------
EVENT = {"name": "Eid Milan Party", "date": "12-Mar-2026", "time": "01:30 PM",
         "venue": "Musqi Park, Abha, Saudi Arabia"}
PAY_ONLY = "Nothing can bring, just will pay money"
UNDERTAKING = ("I confess that I shall fulfill my responsibility in best way & "
               "will abide by the time within tolerable limit")
DEFAULT_DISHES = [
    "Chicken Biryani", "Mutton Biryani", "Chicken Pulao", "Chicken Karahi", "Mutton Karahi",
    "Nihari", "Haleem", "Chicken Korma", "Aloo Gosht", "Daal Chana", "Seekh Kebab",
    "Chapli Kebab", "Chicken Tikka", "Chana Chaat", "Samosa", "Pakora", "Raita",
    "Naan / Roti", "Mixed Salad", "Kheer", "Gulab Jamun", "Zarda", "Sheer Khurma",
    "Lassi / Soft Drinks", "Disposable utensils (plates, cups, spoons)",
]
DATA_FILE, DATA_BRANCH = "data.json", "data"

# ---------------- Languages: English / Urdu ----------------
EVENT_VENUE_UR = "مسکی پارک، ابہا، سعودی عرب"  # Urdu venue text (change together with EVENT["venue"])
MONTHS_UR = {"JAN": "جنوری", "FEB": "فروری", "MAR": "مارچ", "APR": "اپریل", "MAY": "مئی", "JUN": "جون",
             "JUL": "جولائی", "AUG": "اگست", "SEP": "ستمبر", "OCT": "اکتوبر", "NOV": "نومبر", "DEC": "دسمبر"}
DISHES_UR = {  # Urdu names for the default dishes (dishes you add yourself are shown as typed)
    "Chicken Biryani": "چکن بریانی", "Mutton Biryani": "مٹن بریانی", "Chicken Pulao": "چکن پلاؤ",
    "Chicken Karahi": "چکن کڑاہی", "Mutton Karahi": "مٹن کڑاہی", "Nihari": "نہاری", "Haleem": "حلیم",
    "Chicken Korma": "چکن قورمہ", "Aloo Gosht": "آلو گوشت", "Daal Chana": "دال چنا",
    "Seekh Kebab": "سیخ کباب", "Chapli Kebab": "چپلی کباب", "Chicken Tikka": "چکن تکہ",
    "Chana Chaat": "چنا چاٹ", "Samosa": "سموسہ", "Pakora": "پکوڑے", "Raita": "رائتہ",
    "Naan / Roti": "نان / روٹی", "Mixed Salad": "مکس سلاد", "Kheer": "کھیر", "Gulab Jamun": "گلاب جامن",
    "Zarda": "زردہ", "Sheer Khurma": "شیر خرمہ", "Lassi / Soft Drinks": "لسی / سافٹ ڈرنکس",
    "Disposable utensils (plates, cups, spoons)": "ڈسپوزایبل برتن (پلیٹیں، کپ، چمچ)",
}
T = {  # key: (English, Urdu)
    "event_name": ("Eid Milan Party", "عید ملن پارٹی"),
    "tab_reg": ("Register", "رجسٹریشن"), "tab_pass": ("My Pass", "میرا پاس"),
    "tab_dash": ("Dashboard", "ڈیش بورڈ"), "tab_admin": ("Admin", "ایڈمن"),
    "h_profile": ("1. Your profile", "۱۔ آپ کا پروفائل"),
    "first": ("First name", "پہلا نام"), "second": ("Second name", "دوسرا نام"),
    "mobile": ("Mobile number", "موبائل نمبر"), "whatsapp": ("WhatsApp number", "واٹس ایپ نمبر"),
    "email": ("Email", "ای میل"),
    "h_attend": ("2. Attending as", "۲۔ شرکت کی نوعیت"),
    "single": ("Single", "اکیلے"), "family": ("With family", "فیملی کے ساتھ"),
    "joining": ("How many other single persons will join you?", "آپ کے ساتھ کتنے اور اکیلے افراد شامل ہوں گے؟"),
    "adults": ("Adults (including you)", "بالغ افراد (آپ سمیت)"),
    "children": ("Children below 10 years", "10 سال سے کم عمر بچے"),
    "h_dishes": ("3. What will you bring?", "۳۔ آپ کیا لے کر آئیں گے؟"),
    "pay_only": (PAY_ONLY, "کچھ نہیں لا سکتے، صرف رقم ادا کریں گے"),
    "h_custom": ("4. Your own dishes", "۴۔ آپ کی اپنی ڈشز"),
    "custom_help": ("Not in the list? Write your own dishes, one per line.",
                    "فہرست میں نہیں؟ اپنی ڈشز لکھیں، ہر لائن میں ایک ڈش۔"),
    "h_under": ("5. Undertaking", "۵۔ اقرار نامہ"),
    "undertaking": (UNDERTAKING, "میں اقرار کرتا/کرتی ہوں کہ میں اپنی ذمہ داری بہترین انداز میں نبھاؤں گا/گی "
                                 "اور قابلِ برداشت حد کے اندر وقت کی پابندی کروں گا/گی۔"),
    "submit": ("Register & get entry pass", "رجسٹر کریں اور انٹری پاس حاصل کریں"),
    "e_names": ("First and second name are required.", "پہلا اور دوسرا نام ضروری ہیں۔"),
    "e_mobile": ("Enter a valid mobile number.", "درست موبائل نمبر درج کریں۔"),
    "e_wa": ("Enter a valid WhatsApp number.", "درست واٹس ایپ نمبر درج کریں۔"),
    "e_email": ("Enter a valid email.", "درست ای میل درج کریں۔"),
    "e_agree": ("Please accept the undertaking.", "براہ کرم اقرار نامہ قبول کریں۔"),
    "e_dup": ("This mobile number is already registered. Use the 'My Pass' tab.",
              "یہ موبائل نمبر پہلے سے رجسٹرڈ ہے۔ 'میرا پاس' ٹیب استعمال کریں۔"),
    "e_save": ("Could not save registration: {ex}", "رجسٹریشن محفوظ نہیں ہو سکی: {ex}"),
    "e_load": ("Could not load data: {ex}", "ڈیٹا لوڈ نہیں ہو سکا: {ex}"),
    "ok_reg": ("Registration complete! Here is your entry pass.", "رجسٹریشن مکمل ہو گئی! یہ آپ کا انٹری پاس ہے۔"),
    "another": ("Register another person", "ایک اور فرد کو رجسٹر کریں"),
    "find_h": ("Find my entry pass", "اپنا انٹری پاس تلاش کریں"),
    "find_mobile": ("Registered mobile number", "رجسٹرڈ موبائل نمبر"),
    "find_none": ("No registration found for this number.", "اس نمبر پر کوئی رجسٹریشن نہیں ملی۔"),
    "m_regs": ("Registrations", "رجسٹریشنز"), "m_people": ("Participants", "شرکاء"), "m_kids": ("Children", "بچے"),
    "h_main": ("Main selected dishes", "منتخب کردہ اہم ڈشز"),
    "none_yet": ("No dishes selected yet.", "ابھی تک کوئی ڈش منتخب نہیں ہوئی۔"),
    "pay_guests": ("**{n}** guest(s): {p}", "**{n}** مہمان: {p}"),
    "h_customd": ("Custom dishes", "اپنی مرضی کی ڈشز"),
    "dl_pass": ("⬇️ Download entry pass", "⬇️ انٹری پاس ڈاؤن لوڈ کریں"),
    "qr_hint": ("Scan with your phone camera to see the pass details",
                "پاس کی تفصیلات دیکھنے کے لیے اپنے فون کے کیمرے سے اسکین کریں"),
    "pass_title": ("ENTRY PASS", "انٹری پاس"), "pass_event": ("EID MILAN", "عید ملن"),
    "pass_party": ("Party", "پارٹی"), "pass_time": ("Time", "وقت"),
    "w_single1": ("1 single person", "1 اکیلا فرد"), "w_singles": ("{n} single persons", "{n} اکیلے افراد"),
    "w_adults": ("{n} adults", "{n} بالغ"), "w_kids": (" + {n} children", " + {n} بچے"),
    "adm_locked": ("Admin is locked. Add ADMIN_PASSWORD in the app secrets to use this page.",
                   "ایڈمن لاک ہے۔ اس صفحے کے لیے ایپ کی سیکرٹس میں ADMIN_PASSWORD شامل کریں۔"),
    "adm_pw": ("Admin password", "ایڈمن پاس ورڈ"), "adm_enter": ("Enter the admin password.", "ایڈمن پاس ورڈ درج کریں۔"),
    "adm_people": ("Registered people", "رجسٹرڈ افراد"), "adm_dishes": ("Manage dishes", "ڈشز کا انتظام"),
    "adm_search": ("Search by name, mobile or email", "نام، موبائل یا ای میل سے تلاش کریں"),
    "adm_count": ("**{n}** registration(s)", "**{n}** رجسٹریشن"),
    "adm_dl": ("⬇️ Download list (Excel / CSV)", "⬇️ فہرست ڈاؤن لوڈ کریں (Excel / CSV)"),
    "adm_add_h": ("Add a dish", "ڈش شامل کریں"), "adm_new": ("New dish name", "نئی ڈش کا نام"),
    "adm_add": ("Add dish", "ڈش شامل کریں"), "adm_exists": ("That dish already exists.", "یہ ڈش پہلے سے موجود ہے۔"),
    "adm_list": ("Dish list ({n})", "ڈشز کی فہرست ({n})"), "save": ("Save", "محفوظ کریں"),
    "delete": ("Delete", "حذف کریں"),
    "adm_note": ("“{p}” is always shown last on the booking form.", "“{p}” بکنگ فارم میں ہمیشہ آخر میں دکھائی دیتا ہے۔"),
}
LANG = "en"  # set from the language selector below


def tr(key, lg=None, **kw):
    text = T[key][1 if (lg or LANG) == "ur" else 0]
    return text.format(**kw) if kw else text


def dish_label(name):
    return DISHES_UR.get(name, name) if LANG == "ur" else name


def event_text(lg):
    """Date / time / venue in the chosen language."""
    day, mon, year = (EVENT["date"].split("-") + ["", ""])[:3]
    if lg == "ur":
        mon_ur = MONTHS_UR.get(mon.upper(), mon)
        return dict(date=f"{day} {mon_ur} {year}".strip(), day=day, mon=mon_ur, venue=EVENT_VENUE_UR,
                    time=EVENT["time"].replace("PM", "بعد دوپہر").replace("AM", "صبح"))
    return dict(date=EVENT["date"], day=day, mon=mon.upper(), venue=EVENT["venue"], time=EVENT["time"])

st.set_page_config(page_title=EVENT["name"], page_icon="🌙", layout="centered")
st.markdown("""<style>
.stButton>button,.stDownloadButton>button{min-height:3.2rem;font-size:1.2rem;font-weight:700;border-radius:14px}
button[data-baseweb=tab] p{font-size:1.1rem;font-weight:600}
.stCheckbox label p{font-size:1.1rem}
input,textarea{font-size:1.1rem!important}
</style>""", unsafe_allow_html=True)


def secret(key, default=""):
    try:
        return st.secrets[key]
    except Exception:
        return default


# ---------------- Storage: GitHub "data" branch (local file if no token) ----------------
TOKEN, REPO = secret("GITHUB_TOKEN"), secret("GITHUB_REPO")
HEADERS = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}


def gh(method, path, **kw):
    return requests.request(method, f"https://api.github.com/repos/{REPO}/{path}",
                            headers=HEADERS, timeout=20, **kw)


def load():
    """Return (data, sha). sha is needed by GitHub to overwrite an existing file."""
    empty = {"dishes": list(DEFAULT_DISHES), "regs": []}
    if TOKEN and REPO:
        r = gh("GET", f"contents/{DATA_FILE}", params={"ref": DATA_BRANCH})
        if r.status_code == 200:
            j = r.json()
            return json.loads(base64.b64decode(j["content"])), j["sha"]
        if r.status_code != 404:
            r.raise_for_status()
        return empty, None
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f), None
    return empty, None


def save(data, sha):
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if not (TOKEN and REPO):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            f.write(text)
        return
    body = {"message": "Update data", "branch": DATA_BRANCH,
            "content": base64.b64encode(text.encode()).decode()}
    if sha:
        body["sha"] = sha
    r = gh("PUT", f"contents/{DATA_FILE}", json=body)
    if r.status_code in (404, 422) and not sha:  # "data" branch missing -> create it from main
        main_sha = gh("GET", "git/ref/heads/main").json()["object"]["sha"]
        gh("POST", "git/refs", json={"ref": f"refs/heads/{DATA_BRANCH}", "sha": main_sha})
        r = gh("PUT", f"contents/{DATA_FILE}", json=body)
    r.raise_for_status()


def update(change):
    """Read fresh data, apply change(data), save."""
    data, sha = load()
    change(data)
    save(data, sha)


# ---------------- Groq: AI welcome message ----------------
def welcome_text(name, total, lg="en"):
    if lg == "ur":
        fallback, language = f"عید مبارک، {name}! ہم عید ملن میں آپ کے منتظر ہیں۔", "Urdu (use Urdu script)"
    else:
        fallback, language = f"Eid Mubarak, {name}! We look forward to celebrating Eid Milan with you.", "English"
    key = secret("GROQ_API_KEY")
    if not key:
        return fallback
    try:
        reply = Groq(api_key=key).chat.completions.create(
            model=secret("GROQ_MODEL", "llama-3.1-8b-instant"),
            messages=[{"role": "user", "content":
                       f"Write a warm 2-sentence Eid Milan welcome message in {language} for a guest named {name} "
                       f"attending with {total} participant(s). Mention togetherness and Pakistani food. "
                       "Do not mention date, time or place. Plain text only."}],
            max_tokens=150, temperature=0.8)
        return reply.choices[0].message.content.strip()
    except Exception:
        return fallback


# ---------------- Entry pass ----------------
def who_text(r, lg=None):
    """Short description of who is attending."""
    if r["mode"] == "single":
        return tr("w_single1", lg) if r["adults"] == 1 else tr("w_singles", lg, n=r["adults"])
    kids = tr("w_kids", lg, n=r["children"]) if r["children"] else ""
    return tr("w_adults", lg, n=r["adults"]) + kids


def qr_uri(r, code):
    """Standard QR code. Scanning it with any phone camera shows the attendee details as text."""
    text = (f"{EVENT['name'].upper()} - ENTRY PASS\n"
            f"Pass: {code}\n"
            f"Name: {r['first']} {r['second']}\n"
            f"Total participants: {r['adults'] + r['children']}\n"
            f"Attending: {who_text(r, 'en')}\n"
            f"Date: {EVENT['date']} {EVENT['time']}\n"
            f"Venue: {EVENT['venue']}")
    buf = io.BytesIO()
    segno.make_qr(text, error="m").save(buf, kind="png", scale=8, border=4, dark="#000000", light="#ffffff")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


LANTERN = """<svg class="lan {side}" viewBox="0 0 40 110" xmlns="http://www.w3.org/2000/svg">
<line x1="20" y1="0" x2="20" y2="14" stroke="#b8893a" stroke-width="1.5"/>
<path d="M11 17h18l-4-7H15z" fill="#b8893a"/>
<rect x="9" y="17" width="22" height="46" rx="5" fill="#f5a623" stroke="#b8893a" stroke-width="3"/>
<rect x="14" y="22" width="12" height="36" rx="4" fill="#ffe08a"/>
<path d="M9 63h22l-4 8H13z" fill="#b8893a"/>
<line x1="14" y1="71" x2="14" y2="94" stroke="#b8893a" stroke-width="2"/>
<line x1="20" y1="71" x2="20" y2="100" stroke="#b8893a" stroke-width="2"/>
<line x1="26" y1="71" x2="26" y2="94" stroke="#b8893a" stroke-width="2"/></svg>"""

PASS_CSS = """<style>
body{margin:0;font-family:Arial,Helvetica,sans-serif}
.wrap{position:relative;max-width:460px;margin:0 auto;background:linear-gradient(160deg,#0d6b57,#07443a);
border-radius:20px;padding:14px;border:3px solid #c9a24a;box-sizing:border-box}
.lan{position:absolute;top:0;width:38px}.lan.l{left:12px}.lan.r{right:12px}
.panel{background:radial-gradient(circle at 50% 25%,#fffdf5,#efe5c8);border:2px solid #c9a24a;
border-radius:50% 50% 16px 16px / 70px 70px 16px 16px;padding:30px 16px 20px;text-align:center;color:#174a4a}
.top{padding:0 34px}
.orn{color:#c9a24a;font-size:20px;letter-spacing:6px}
.title{font:900 clamp(24px,8.5vw,38px)/1 Impact,'Arial Black',Arial,sans-serif;letter-spacing:1px;margin-top:6px;white-space:nowrap}
.party{font:italic 700 clamp(26px,8vw,36px)/1 'Brush Script MT','Segoe Script','Lucida Handwriting',cursive;
color:#6b3f2a;margin:-4px 0 12px;transform:rotate(-5deg);text-shadow:1px 1px 0 #fff,-1px -1px 0 #fff}
.pill{display:inline-block;background:#174a4a;color:#fff;font-weight:800;letter-spacing:2px;padding:10px 30px;font-size:15px;
clip-path:polygon(8% 0,92% 0,100% 50%,92% 100%,8% 100%,0 50%)}
.guest{font-size:24px;font-weight:800;color:#0b5d4b;margin:12px 0 4px;word-break:break-word}
.row{display:grid;grid-template-columns:1fr auto 1fr;gap:8px;align-items:center;margin:12px 0}
.row .c{border-left:2px dotted #8a7a55;border-right:2px dotted #8a7a55;padding:0 12px}
.lab{font:italic 16px 'Brush Script MT','Segoe Script',cursive;color:#6b3f2a}
.val{font-weight:800;font-size:17px;line-height:1.25}.small{font-size:12px;font-weight:600}
.day{font:900 46px/1 Impact,'Arial Black',Arial,sans-serif}.mon{font-weight:800;color:#6b3f2a;font-size:20px;letter-spacing:2px}
.venue{font-weight:800;font-size:15px;text-transform:uppercase;line-height:1.35;margin:6px 0 4px}
.box{background:#fff;border-radius:12px;padding:14px 12px 10px;margin:16px 0 0;border:1px solid #ddd;color:#000}
.box img{width:100%;display:block}
.code{font:700 18px 'Courier New',monospace;letter-spacing:3px;margin-top:6px}
.hint{font-size:12px;color:#444;margin-top:4px}
.qr{width:230px;max-width:100%;margin:0 auto}.qr img{image-rendering:pixelated}
.msg{font-style:italic;font-size:14px;margin-top:14px;color:#3b4a44}
.ur,.ur *{font-family:'Noto Naskh Arabic','Segoe UI',Tahoma,Arial,sans-serif!important;letter-spacing:0!important}
.ur .title{line-height:1.4;font-weight:800}.ur .party{font-style:normal;line-height:1.5;transform:rotate(-3deg)}
.ur .lab,.ur .msg{font-style:normal}.ur .venue{text-transform:none}.ur .mon{font-size:22px}
.ur .code{font-family:'Courier New',monospace!important;direction:ltr}
</style>"""

FONT_LINK = '<link href="https://fonts.googleapis.com/css2?family=Noto+Naskh+Arabic:wght@400;700&display=swap" rel="stylesheet">'

UR_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Naskh+Arabic:wght@400;700&display=swap');
[data-testid="stMainBlockContainer"],.block-container{direction:rtl;text-align:right}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp input,.stApp textarea,.stApp li,.stApp button
{font-family:'Noto Naskh Arabic','Segoe UI',Tahoma,sans-serif!important}
.stApp h1,.stApp h2,.stApp h3,.stApp p{line-height:1.9}
</style>"""


def pass_html(r, lg=None):
    lg = lg or LANG
    e, code, ev = html.escape, f"EM26-{r['id']:05d}", event_text(lg)
    return FONT_LINK + PASS_CSS + f"""<div class="wrap {lg}" dir="{'rtl' if lg == 'ur' else 'ltr'}">{LANTERN.format(side="l")}{LANTERN.format(side="r")}
<div class="panel"><div class="top"><div class="orn">✦ ☪ ✦</div>
<div class="title">{tr('pass_event', lg)}</div><div class="party">{tr('pass_party', lg)}</div></div>
<div class="pill">{tr('pass_title', lg)}</div>
<div class="guest">{e(r['first'])} {e(r['second'])}</div>
<div class="row"><div><div class="lab">{tr('pass_time', lg)}</div><div class="val">{e(ev['time'])}</div></div>
<div class="c"><div class="day">{e(ev['day'])}</div><div class="mon">{e(ev['mon'])}</div></div>
<div><div class="lab">{tr('m_people', lg)}</div><div class="val">{r['adults'] + r['children']}</div><div class="small">{e(who_text(r, lg))}</div></div></div>
<div class="venue">{e(ev['venue'])}</div>
<div class="box"><div class="qr"><img alt="QR code" src="{qr_uri(r, code)}"></div>
<div class="code">{code}</div><div class="hint">{tr('qr_hint', lg)}</div></div>
<div class="msg">{e(r.get('welcome', ''))}</div></div></div>"""


def show_pass(r):
    page_html = pass_html(r)
    if hasattr(st, "iframe"):  # newer Streamlit
        st.iframe(page_html, height=780)
    else:  # older Streamlit
        components.html(page_html, height=780)
    st.download_button(tr("dl_pass"), page_html, f"entry-pass-{r['id']}.html",
                       "text/html", width="stretch")


# ---------------- Language selector ----------------
LANG = st.radio("Language / زبان", ["en", "ur"], index=1 if st.query_params.get("lang") == "ur" else 0,
                format_func=lambda k: "English" if k == "en" else "اردو", horizontal=True, key="lang")
if LANG == "ur":
    st.markdown(UR_CSS, unsafe_allow_html=True)

# ---------------- Load data ----------------
try:
    data, _ = load()
except Exception as ex:
    st.error(tr("e_load", ex=ex))
    st.stop()

ev = event_text(LANG)
st.title("🌙 " + tr("event_name"))
st.caption(f"📅 {ev['date']}  ⏰ {ev['time']}  📍 {ev['venue']}")
tab_reg, tab_pass, tab_dash, tab_admin = st.tabs(
    [tr("tab_reg"), tr("tab_pass"), tr("tab_dash"), tr("tab_admin")])

# ---------------- Register ----------------
with tab_reg:
    if "last_id" in st.session_state:
        reg = next((r for r in data["regs"] if r["id"] == st.session_state.last_id), None)
        if reg:
            st.success(tr("ok_reg"))
            show_pass(reg)
        if st.button(tr("another"), width="stretch"):
            del st.session_state["last_id"]
            st.rerun()
    else:
        st.subheader(tr("h_profile"))
        first = st.text_input(tr("first"))
        second = st.text_input(tr("second"))
        mobile = st.text_input(tr("mobile"), placeholder="05XXXXXXXX")
        whatsapp = st.text_input(tr("whatsapp"), placeholder="05XXXXXXXX")
        email = st.text_input(tr("email"))

        st.subheader(tr("h_attend"))
        mode = st.radio(tr("h_attend"), ["single", "family"], format_func=tr, horizontal=True,
                        label_visibility="collapsed")
        adults, children = 1, 0
        if mode == "single":
            joining = st.selectbox(tr("joining"), range(0, 11))
            adults = 1 + joining  # you + the friends joining you (no children option for singles)
        else:
            adults = st.selectbox(tr("adults"), range(2, 11))
            children = st.selectbox(tr("children"), range(0, 11))

        st.subheader(tr("h_dishes"))
        pay_only = st.session_state.get("pay_only", False)
        chosen = [d for d in data["dishes"] if st.checkbox(dish_label(d), key=f"dish_{d}", disabled=pay_only)]
        pay_only = st.checkbox(tr("pay_only"), key="pay_only")

        st.subheader(tr("h_custom"))
        custom_raw = st.text_area(tr("custom_help"), disabled=pay_only)

        st.subheader(tr("h_under"))
        agree = st.checkbox(tr("undertaking"))

        if st.button(tr("submit"), type="primary", width="stretch"):
            digits = lambda s: sum(c.isdigit() for c in s)
            errors = []
            if not first.strip() or not second.strip():
                errors.append(tr("e_names"))
            if not 9 <= digits(mobile) <= 15:
                errors.append(tr("e_mobile"))
            if not 9 <= digits(whatsapp) <= 15:
                errors.append(tr("e_wa"))
            if "@" not in email or "." not in email.split("@")[-1]:
                errors.append(tr("e_email"))
            if not agree:
                errors.append(tr("e_agree"))
            if any(r["mobile"].strip() == mobile.strip() for r in data["regs"]):
                errors.append(tr("e_dup"))
            if errors:
                for msg in errors:
                    st.error(msg)
            else:
                reg = {"first": first.strip(), "second": second.strip(), "mobile": mobile.strip(),
                       "whatsapp": whatsapp.strip(), "email": email.strip(), "mode": mode,
                       "adults": adults, "children": children, "pay_only": pay_only,
                       "dishes": [] if pay_only else chosen,
                       "custom": [] if pay_only else [c.strip() for c in custom_raw.splitlines() if c.strip()]}
                reg["welcome"] = welcome_text(reg["first"], adults + children, LANG)

                def add(d):
                    reg["id"] = max([r["id"] for r in d["regs"]], default=0) + 1
                    d["regs"].append(reg)
                try:
                    update(add)
                    st.session_state.last_id = reg["id"]
                    st.rerun()
                except Exception as ex:
                    st.error(tr("e_save", ex=ex))

# ---------------- My Pass ----------------
with tab_pass:
    st.subheader(tr("find_h"))
    m = st.text_input(tr("find_mobile"), key="find_mobile")
    if m.strip():
        found = [r for r in data["regs"] if r["mobile"].strip() == m.strip()]
        show_pass(found[-1]) if found else st.warning(tr("find_none"))

# ---------------- Dashboard ----------------
with tab_dash:
    regs = data["regs"]
    c1, c2, c3 = st.columns(3)
    c1.metric(tr("m_regs"), len(regs))
    c2.metric(tr("m_people"), sum(r["adults"] + r["children"] for r in regs))
    c3.metric(tr("m_kids"), sum(r["children"] for r in regs))

    counts, custom = {}, {}
    for r in regs:
        for d in r["dishes"]:
            counts[d] = counts.get(d, 0) + 1
        for c in r["custom"]:
            custom[c.title()] = custom.get(c.title(), 0) + 1
    st.subheader(tr("h_main"))
    if counts:
        top = max(counts.values())
        for name, n in sorted(counts.items(), key=lambda x: -x[1]):
            st.markdown(f"**{dish_label(name)}** — {n}")
            st.progress(n / top)
    else:
        st.info(tr("none_yet"))
    if any(r["pay_only"] for r in regs):
        st.markdown(tr("pay_guests", n=sum(r["pay_only"] for r in regs), p=tr("pay_only")))
    if custom:
        st.subheader(tr("h_customd"))
        for name, n in sorted(custom.items(), key=lambda x: -x[1]):
            st.markdown(f"**{name}** — {n}")

# ---------------- Admin: registered people + dishes ----------------
with tab_admin:
    password = secret("ADMIN_PASSWORD")
    if not password:
        st.error(tr("adm_locked"))
    elif st.text_input(tr("adm_pw"), type="password") != password:
        st.info(tr("adm_enter"))
    else:
        t_people, t_dishes = st.tabs([tr("adm_people"), tr("adm_dishes")])

        with t_people:
            rows = [{
                "Pass no": f"EM26-{r['id']:05d}", "First name": r["first"], "Second name": r["second"],
                "Mobile": r["mobile"], "WhatsApp": r["whatsapp"], "Email": r["email"],
                "Attending": who_text(r, "en"), "Adults": r["adults"], "Children": r["children"],
                "Total": r["adults"] + r["children"], "Dishes": ", ".join(r["dishes"]),
                "Custom dishes": ", ".join(r["custom"]), "Will pay money": "Yes" if r["pay_only"] else "",
            } for r in data["regs"]]
            search = st.text_input(tr("adm_search")).strip().lower()
            if search:
                rows = [x for x in rows if search in " ".join(str(v) for v in x.values()).lower()]
            st.write(tr("adm_count", n=len(rows)))
            st.dataframe(rows, width="stretch", hide_index=True)
            if rows:
                buf = io.StringIO()
                writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
                st.download_button(tr("adm_dl"), buf.getvalue().encode("utf-8-sig"),
                                   "registrations.csv", "text/csv", width="stretch")

        with t_dishes:
            st.subheader(tr("adm_add_h"))
            new = st.text_input(tr("adm_new"), key="new_dish")
            if st.button(tr("adm_add"), width="stretch") and new.strip():
                if new.strip() in data["dishes"]:
                    st.error(tr("adm_exists"))
                else:
                    update(lambda d: d["dishes"].append(new.strip()))
                    st.rerun()
            st.subheader(tr("adm_list", n=len(data["dishes"])))
            for i, name in enumerate(data["dishes"]):
                edited = st.text_input("Dish", name, key=f"edit_{i}", label_visibility="collapsed")
                b1, b2 = st.columns(2)
                if b1.button(tr("save"), key=f"save_{i}", width="stretch") and edited.strip():
                    update(lambda d, n=name, e=edited.strip():
                           d["dishes"].__setitem__(d["dishes"].index(n), e) if n in d["dishes"] else None)
                    st.rerun()
                if b2.button(tr("delete"), key=f"del_{i}", width="stretch"):
                    update(lambda d, n=name: d["dishes"].remove(n) if n in d["dishes"] else None)
                    st.rerun()
            st.caption(tr("adm_note", p=tr("pay_only")))
