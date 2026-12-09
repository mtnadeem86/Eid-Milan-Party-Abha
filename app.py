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
def welcome_text(name, total):
    fallback = f"Eid Mubarak, {name}! We look forward to celebrating Eid Milan with you."
    key = secret("GROQ_API_KEY")
    if not key:
        return fallback
    try:
        reply = Groq(api_key=key).chat.completions.create(
            model=secret("GROQ_MODEL", "llama-3.1-8b-instant"),
            messages=[{"role": "user", "content":
                       f"Write a warm 2-sentence Eid Milan welcome message for a guest named {name} "
                       f"attending with {total} participant(s). Mention togetherness and Pakistani food. "
                       "Do not mention date, time or place. Plain text only."}],
            max_tokens=100, temperature=0.8)
        return reply.choices[0].message.content.strip()
    except Exception:
        return fallback


# ---------------- Entry pass ----------------
def who_text(r):
    """Short description of who is attending."""
    if r["mode"] == "single":
        return "1 single person" if r["adults"] == 1 else f"{r['adults']} single persons"
    kids = f" + {r['children']} children" if r["children"] else ""
    return f"{r['adults']} adults{kids}"


def qr_uri(r, code):
    """Standard QR code. Scanning it with any phone camera shows the attendee details as text."""
    text = (f"{EVENT['name'].upper()} - ENTRY PASS\n"
            f"Pass: {code}\n"
            f"Name: {r['first']} {r['second']}\n"
            f"Total participants: {r['adults'] + r['children']}\n"
            f"Attending: {who_text(r)}\n"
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
</style>"""


def pass_html(r):
    e, code = html.escape, f"EM26-{r['id']:05d}"
    total = r["adults"] + r["children"]
    who = who_text(r)
    parts = EVENT["date"].split("-")
    day, mon = (parts[0], parts[1].upper()) if len(parts) >= 2 else (EVENT["date"], "")
    return PASS_CSS + f"""<div class="wrap">{LANTERN.format(side="l")}{LANTERN.format(side="r")}
<div class="panel"><div class="top"><div class="orn">✦ ☪ ✦</div>
<div class="title">EID MILAN</div><div class="party">Party</div></div>
<div class="pill">ENTRY PASS</div>
<div class="guest">{e(r['first'])} {e(r['second'])}</div>
<div class="row"><div><div class="lab">Time</div><div class="val">{e(EVENT['time'])}</div></div>
<div class="c"><div class="day">{e(day)}</div><div class="mon">{e(mon)}</div></div>
<div><div class="lab">Participants</div><div class="val">{total}</div><div class="small">{e(who)}</div></div></div>
<div class="venue">{e(EVENT['venue'])}</div>
<div class="box"><div class="qr"><img alt="QR code" src="{qr_uri(r, code)}"></div>
<div class="code">{code}</div><div class="hint">Scan with your phone camera to see the pass details</div></div>
<div class="msg">{e(r.get('welcome', ''))}</div></div></div>"""


def show_pass(r):
    page_html = pass_html(r)
    if hasattr(st, "iframe"):  # newer Streamlit
        st.iframe(page_html, height=780)
    else:  # older Streamlit
        components.html(page_html, height=780)
    st.download_button("⬇️ Download entry pass", page_html, f"entry-pass-{r['id']}.html",
                       "text/html", width="stretch")


# ---------------- Load data ----------------
try:
    data, _ = load()
except Exception as ex:
    st.error(f"Could not load data: {ex}")
    st.stop()

st.title("🌙 " + EVENT["name"])
st.caption(f"📅 {EVENT['date']}  ⏰ {EVENT['time']}  📍 {EVENT['venue']}")
tab_reg, tab_pass, tab_dash, tab_admin = st.tabs(["Register", "My Pass", "Dashboard", "Admin"])

# ---------------- Register ----------------
with tab_reg:
    if "last_id" in st.session_state:
        reg = next((r for r in data["regs"] if r["id"] == st.session_state.last_id), None)
        if reg:
            st.success("Registration complete! Here is your entry pass.")
            show_pass(reg)
        if st.button("Register another person", width="stretch"):
            del st.session_state["last_id"]
            st.rerun()
    else:
        st.subheader("1. Your profile")
        first = st.text_input("First name")
        second = st.text_input("Second name")
        mobile = st.text_input("Mobile number", placeholder="05XXXXXXXX")
        whatsapp = st.text_input("WhatsApp number", placeholder="05XXXXXXXX")
        email = st.text_input("Email")

        st.subheader("2. Attending as")
        mode = st.radio("Attending as", ["Single", "With family"], horizontal=True, label_visibility="collapsed")
        adults, children = 1, 0
        if mode == "Single":
            joining = st.selectbox("How many other single persons will join you?", range(0, 11))
            adults = 1 + joining  # you + the friends joining you (no children option for singles)
        else:
            adults = st.selectbox("Adults (including you)", range(2, 11))
            children = st.selectbox("Children below 10 years", range(0, 11))

        st.subheader("3. What will you bring?")
        pay_only = st.session_state.get("pay_only", False)
        chosen = [d for d in data["dishes"] if st.checkbox(d, key=f"dish_{d}", disabled=pay_only)]
        pay_only = st.checkbox(PAY_ONLY, key="pay_only")

        st.subheader("4. Your own dishes")
        custom_raw = st.text_area("Not in the list? Write your own dishes, one per line.", disabled=pay_only)

        st.subheader("5. Undertaking")
        agree = st.checkbox(UNDERTAKING)

        if st.button("Register & get entry pass", type="primary", width="stretch"):
            digits = lambda s: sum(c.isdigit() for c in s)
            errors = []
            if not first.strip() or not second.strip():
                errors.append("First and second name are required.")
            if not 9 <= digits(mobile) <= 15:
                errors.append("Enter a valid mobile number.")
            if not 9 <= digits(whatsapp) <= 15:
                errors.append("Enter a valid WhatsApp number.")
            if "@" not in email or "." not in email.split("@")[-1]:
                errors.append("Enter a valid email.")
            if not agree:
                errors.append("Please accept the undertaking.")
            if any(r["mobile"].strip() == mobile.strip() for r in data["regs"]):
                errors.append("This mobile number is already registered. Use the 'My Pass' tab.")
            if errors:
                for msg in errors:
                    st.error(msg)
            else:
                reg = {"first": first.strip(), "second": second.strip(), "mobile": mobile.strip(),
                       "whatsapp": whatsapp.strip(), "email": email.strip(),
                       "mode": "single" if mode == "Single" else "family",
                       "adults": adults, "children": children, "pay_only": pay_only,
                       "dishes": [] if pay_only else chosen,
                       "custom": [] if pay_only else [c.strip() for c in custom_raw.splitlines() if c.strip()]}
                reg["welcome"] = welcome_text(reg["first"], adults + children)

                def add(d):
                    reg["id"] = max([r["id"] for r in d["regs"]], default=0) + 1
                    d["regs"].append(reg)
                try:
                    update(add)
                    st.session_state.last_id = reg["id"]
                    st.rerun()
                except Exception as ex:
                    st.error(f"Could not save registration: {ex}")

# ---------------- My Pass ----------------
with tab_pass:
    st.subheader("Find my entry pass")
    m = st.text_input("Registered mobile number", key="find_mobile")
    if m.strip():
        found = [r for r in data["regs"] if r["mobile"].strip() == m.strip()]
        show_pass(found[-1]) if found else st.warning("No registration found for this number.")

# ---------------- Dashboard ----------------
with tab_dash:
    regs = data["regs"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Registrations", len(regs))
    c2.metric("Participants", sum(r["adults"] + r["children"] for r in regs))
    c3.metric("Children", sum(r["children"] for r in regs))

    counts, custom = {}, {}
    for r in regs:
        for d in r["dishes"]:
            counts[d] = counts.get(d, 0) + 1
        for c in r["custom"]:
            custom[c.title()] = custom.get(c.title(), 0) + 1
    st.subheader("Main selected dishes")
    if counts:
        top = max(counts.values())
        for name, n in sorted(counts.items(), key=lambda x: -x[1]):
            st.markdown(f"**{name}** — {n}")
            st.progress(n / top)
    else:
        st.info("No dishes selected yet.")
    if any(r["pay_only"] for r in regs):
        st.markdown(f"**{sum(r['pay_only'] for r in regs)}** guest(s): {PAY_ONLY}")
    if custom:
        st.subheader("Custom dishes")
        for name, n in sorted(custom.items(), key=lambda x: -x[1]):
            st.markdown(f"**{name}** — {n}")

# ---------------- Admin: registered people + dishes ----------------
with tab_admin:
    password = secret("ADMIN_PASSWORD")
    if not password:
        st.error("Admin is locked. Add ADMIN_PASSWORD in the app secrets to use this page.")
    elif st.text_input("Admin password", type="password") != password:
        st.info("Enter the admin password.")
    else:
        t_people, t_dishes = st.tabs(["Registered people", "Manage dishes"])

        with t_people:
            rows = [{
                "Pass no": f"EM26-{r['id']:05d}", "First name": r["first"], "Second name": r["second"],
                "Mobile": r["mobile"], "WhatsApp": r["whatsapp"], "Email": r["email"],
                "Attending": who_text(r), "Adults": r["adults"], "Children": r["children"],
                "Total": r["adults"] + r["children"], "Dishes": ", ".join(r["dishes"]),
                "Custom dishes": ", ".join(r["custom"]), "Will pay money": "Yes" if r["pay_only"] else "",
            } for r in data["regs"]]
            search = st.text_input("Search by name, mobile or email").strip().lower()
            if search:
                rows = [x for x in rows if search in " ".join(str(v) for v in x.values()).lower()]
            st.write(f"**{len(rows)}** registration(s)")
            st.dataframe(rows, width="stretch", hide_index=True)
            if rows:
                buf = io.StringIO()
                writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
                st.download_button("⬇️ Download list (Excel / CSV)", buf.getvalue().encode("utf-8-sig"),
                                   "registrations.csv", "text/csv", width="stretch")

        with t_dishes:
            st.subheader("Add a dish")
            new = st.text_input("New dish name", key="new_dish")
            if st.button("Add dish", width="stretch") and new.strip():
                if new.strip() in data["dishes"]:
                    st.error("That dish already exists.")
                else:
                    update(lambda d: d["dishes"].append(new.strip()))
                    st.rerun()
            st.subheader(f"Dish list ({len(data['dishes'])})")
            for i, name in enumerate(data["dishes"]):
                edited = st.text_input("Dish", name, key=f"edit_{i}", label_visibility="collapsed")
                b1, b2 = st.columns(2)
                if b1.button("Save", key=f"save_{i}", width="stretch") and edited.strip():
                    update(lambda d, n=name, e=edited.strip():
                           d["dishes"].__setitem__(d["dishes"].index(n), e) if n in d["dishes"] else None)
                    st.rerun()
                if b2.button("Delete", key=f"del_{i}", width="stretch"):
                    update(lambda d, n=name: d["dishes"].remove(n) if n in d["dishes"] else None)
                    st.rerun()
            st.caption(f"“{PAY_ONLY}” is always shown last on the booking form.")
