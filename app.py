"""Eid Milan Party Booking - Streamlit + Groq (AI welcome text) + GitHub (data storage)."""
import base64, html, io, json, os

import barcode
import requests
import streamlit as st
import streamlit.components.v1 as components
from barcode.writer import SVGWriter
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
def barcode_uri(code):
    buf = io.BytesIO()
    barcode.get("code128", code, writer=SVGWriter()).write(
        buf, {"write_text": False, "module_height": 16, "quiet_zone": 3})
    return "data:image/svg+xml;base64," + base64.b64encode(buf.getvalue()).decode()


def pass_html(r):
    e, code = html.escape, f"EM26-{r['id']:05d}"
    total = r["adults"] + r["children"]
    if r["mode"] == "single":
        who = "Single" if r["adults"] == 1 else f"{r['adults']} singles: you + {r['adults'] - 1}"
    else:
        who = f"{r['adults']} adult(s) + {r['children']} child(ren)"
    return f"""<div style="font-family:Arial,sans-serif;background:#0b6b3a;color:#fff;border-radius:22px;
padding:24px;text-align:center;border:4px solid #07502b;max-width:460px;margin:auto">
<div style="font-size:28px;font-weight:800">{e(EVENT['name'])}</div><div style="opacity:.85">ENTRY PASS</div>
<div style="font-size:26px;font-weight:800;margin:14px 0 4px">{e(r['first'])} {e(r['second'])}</div>
<div style="font-size:19px">Participants: <b>{total}</b> ({who})</div>
<div style="font-size:19px;margin-top:8px">{e(EVENT['date'])} &bull; {e(EVENT['time'])}</div>
<div style="font-size:19px">{e(EVENT['venue'])}</div>
<div style="background:#fff;border-radius:14px;padding:12px;margin:18px auto 6px;max-width:400px">
<img src="{barcode_uri(code)}" style="width:100%"><div style="color:#14211a;font:700 18px monospace;letter-spacing:2px">{code}</div></div>
<div style="font-size:15px;opacity:.9;font-style:italic;margin-top:12px">{e(r.get('welcome', ''))}</div></div>"""


def show_pass(r):
    components.html(pass_html(r), height=620)
    st.download_button("⬇️ Download entry pass", pass_html(r), f"entry-pass-{r['id']}.html",
                       "text/html", use_container_width=True)


# ---------------- Load data ----------------
try:
    data, _ = load()
except Exception as ex:
    st.error(f"Could not load data: {ex}")
    st.stop()

st.title("🌙 " + EVENT["name"])
st.caption(f"📅 {EVENT['date']}  ⏰ {EVENT['time']}  📍 {EVENT['venue']}")
tab_reg, tab_pass, tab_dash, tab_admin = st.tabs(["Register", "My Pass", "Dashboard", "Dishes (admin)"])

# ---------------- Register ----------------
with tab_reg:
    if "last_id" in st.session_state:
        reg = next((r for r in data["regs"] if r["id"] == st.session_state.last_id), None)
        if reg:
            st.success("Registration complete! Here is your entry pass.")
            show_pass(reg)
        if st.button("Register another person", use_container_width=True):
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

        if st.button("Register & get entry pass", type="primary", use_container_width=True):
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

# ---------------- Dishes admin (add / edit / delete) ----------------
with tab_admin:
    password = secret("ADMIN_PASSWORD")
    if password and st.text_input("Admin password", type="password") != password:
        st.info("Enter the admin password to manage dishes.")
    else:
        st.subheader("Add a dish")
        new = st.text_input("New dish name", key="new_dish")
        if st.button("Add dish", use_container_width=True) and new.strip():
            if new.strip() in data["dishes"]:
                st.error("That dish already exists.")
            else:
                update(lambda d: d["dishes"].append(new.strip()))
                st.rerun()
        st.subheader(f"Dish list ({len(data['dishes'])})")
        for i, name in enumerate(data["dishes"]):
            edited = st.text_input("Dish", name, key=f"edit_{i}", label_visibility="collapsed")
            b1, b2 = st.columns(2)
            if b1.button("Save", key=f"save_{i}", use_container_width=True) and edited.strip():
                update(lambda d, n=name, e=edited.strip():
                       d["dishes"].__setitem__(d["dishes"].index(n), e) if n in d["dishes"] else None)
                st.rerun()
            if b2.button("Delete", key=f"del_{i}", use_container_width=True):
                update(lambda d, n=name: d["dishes"].remove(n) if n in d["dishes"] else None)
                st.rerun()
        st.caption(f"“{PAY_ONLY}” is always shown last on the booking form.")
