import json
import time

import streamlit as st

import ui
from accessfix_client import (
    AccessFixClient, AgentError, ConfigError, missing_settings,
)
from sample_data import SAMPLE_JSON

st.set_page_config(page_title="AccessFix Chicago", page_icon="🏙️", layout="wide")

EXAMPLES = {
    "🕳️ Pothole": "There is a large pothole on my street that damages cars and is dangerous for cyclists.",
    "🛗 Broken CTA elevator": "The elevator at my CTA station has been out of service and I can't get to the platform with a stroller.",
    "🚶 Uncleared sidewalk": "The sidewalk near my home was never cleared after the snow, and people are walking in the street.",
    "💡 Broken streetlight": "A streetlight on my block has been out for weeks and the street is very dark at night.",
    "♿ Damaged curb ramp": "The curb ramp at the corner is cracked and too steep for my wheelchair.",
    "🗑️ Missed garbage": "My garbage was not collected on my scheduled day and bags are piling up.",
}

st.session_state.setdefault("request_text", "")
st.session_state.setdefault("result", None)
st.session_state.setdefault("source_mode", "")


@st.cache_resource
def get_client():
    return AccessFixClient()


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 🏙️ AccessFix Chicago")
    st.caption("Civic help for everyone")
    page = st.radio(
        "Navigate",
        ["🏠 Report a problem", "📘 How it works", "ℹ️ About"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown("**Complaint language**")
    lang = st.radio("Language", ["English", "Español"], label_visibility="collapsed")
    st.markdown("**Display**")
    large_text = st.toggle("Larger text")
    contrast = st.toggle("High contrast borders")
    st.markdown("---")
    with st.expander("🛠 Connection check"):
        if st.button("Run diagnostics"):
            try:
                for check, ok, detail in get_client().diagnose():
                    st.write(("✅ " if ok else "❌ ") + f"**{check}:** {detail}")
            except ConfigError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Diagnostics failed: {type(e).__name__}")
    st.caption("Unofficial helper. Always confirm details on the linked official city pages.")

ui.inject_css(large_text=large_text, contrast=contrast)


def build_prompt(text, address, ward, who):
    parts = [text.strip()]
    if address.strip():
        parts.append(f"Location: {address.strip()}, Chicago, IL.")
    if ward.strip():
        parts.append(f"Ward: {ward.strip()}.")
    if who and who != "Prefer not to say":
        parts.append(f"Reporter context (for tone only): {who}.")
    return "\n".join(parts)


# ---------- Pages ----------
if page.startswith("📘"):
    ui.hero()
    st.markdown("### How AccessFix works")
    c1, c2, c3 = st.columns(3)
    c1.markdown('<div class="card"><h3>1. Describe it</h3>Tell us what needs fixing in your own words. You can mention more than one problem.</div>', unsafe_allow_html=True)
    c2.markdown('<div class="card"><h3>2. We research it</h3>Claude searches official City of Chicago, CTA and state sources through Tavily, fresh every time.</div>', unsafe_allow_html=True)
    c3.markdown('<div class="card"><h3>3. You act on it</h3>Get the right agency, step-by-step instructions and a ready-to-send complaint in English and Spanish.</div>', unsafe_allow_html=True)
    st.markdown("**What we never do:** invent phone numbers, links or procedures. If something could not be verified, we tell you.")
    st.stop()

if page.startswith("ℹ️"):
    ui.hero()
    st.markdown("### About")
    st.markdown(
        "AccessFix Chicago helps residents, commuters, students, parents, visitors, "
        "cyclists, business owners and people with disabilities find the right place to "
        "report civic problems. It is not an official City of Chicago service and "
        "does not submit reports for you."
    )
    st.stop()

# ---------- Home ----------
ui.hero()

mode = st.radio(
    "Mode",
    ["Live research (Claude + Tavily)", "Manual JSON import (demo fallback)"],
    horizontal=True,
    label_visibility="collapsed",
)

if mode.startswith("Live"):
    st.markdown("### What needs fixing in your neighborhood?")
    st.markdown("**Try an example:**")
    ex_cols = st.columns(3)
    for i, (label, text) in enumerate(EXAMPLES.items()):
        if ex_cols[i % 3].button(label, use_container_width=True, key=f"ex_{i}"):
            st.session_state.request_text = text

    st.text_area(
        "Describe the problem in your own words",
        key="request_text",
        height=130,
        placeholder="Example: The elevator at my station is broken and there's a pothole on the way to my bus stop...",
    )
    c1, c2, c3 = st.columns([2, 1, 2])
    address = c1.text_input("📍 Address or intersection (optional)", placeholder="e.g., State St & Madison St")
    ward = c2.text_input("Ward (optional)", placeholder="e.g., 42")
    who = c3.selectbox(
        "I am a... (optional)",
        ["Prefer not to say", "Resident", "Student or commuter", "Parent or caregiver",
         "Person with a disability", "Senior", "Visitor", "Cyclist or pedestrian", "Business owner"],
    )

    go = st.button("🔎 Find the right fix", type="primary", use_container_width=True,
                   disabled=not st.session_state.request_text.strip())

    missing = missing_settings()
    if missing:
        st.warning("Live research is not configured. Missing: " + ", ".join(missing)
                   + ". You can still use the manual JSON import mode.")

    if go:
        try:
            client = get_client()
            with st.status("Working on it...", expanded=True) as status:
                st.write("🔌 Starting a secure research session")
                sid = client.create_session()
                st.write("🔎 Searching official Chicago sources (Tavily)")
                result = client.ask(sid, build_prompt(st.session_state.request_text, address, ward, who))
                st.write("✍️ Preparing your reports")
                time.sleep(0.2)
                status.update(label="Done!", state="complete", expanded=False)
            st.session_state.result = result
            st.session_state.source_mode = "live"
        except ConfigError as e:
            st.error(f"Setup problem: {e}")
        except AgentError as e:
            st.error(f"{e}")
            st.caption("Tip: open the sidebar → Connection check → Run diagnostics. "
                       "You can also use the manual JSON import mode.")
        except Exception as e:
            st.error(f"Unexpected problem ({type(e).__name__}). Run the Connection check in the sidebar.")
else:
    st.markdown("### Manual JSON import")
    st.info("**Demonstration fallback.** Paste the agent's JSON output below. Nothing is researched in this mode.")
    if st.button("Load labeled sample data"):
        st.session_state.import_text = SAMPLE_JSON
    raw = st.text_area("Paste JSON here", key="import_text", height=220)
    if st.button("Import and display", type="primary", disabled=not raw.strip()):
        try:
            data = json.loads(raw)
            if not isinstance(data, dict) or not isinstance(data.get("issues"), list):
                raise ValueError
            st.session_state.result = data
            st.session_state.source_mode = "manual"
        except (json.JSONDecodeError, ValueError):
            st.error('That JSON could not be read. It must be an object with an "issues" list.')

# ---------- Results ----------
result = st.session_state.result
if result:
    st.markdown("---")
    if st.session_state.source_mode == "manual":
        st.warning("Showing **imported data** (manual mode). It was not researched by this app.")
    st.markdown("## Your results")
    if result.get("summary"):
        st.markdown(f'<div class="plain">{ui.esc(result["summary"])}</div>', unsafe_allow_html=True)
        st.write("")
    ui.metrics(result)
    st.write("")
    issues = result.get("issues", [])
    if not issues:
        st.info("No issues were identified. Try describing the problem with a bit more detail.")
    for n, issue in enumerate(issues, 1):
        if isinstance(issue, dict):
            ui.render_issue(n, issue, result.get("researched_at"), lang)
    if issues:
        st.download_button(
            "⬇️ Download full report (JSON)",
            data=ui.full_report(result),
            file_name="accessfix_report.json",
            mime="application/json",
            use_container_width=True,
        )