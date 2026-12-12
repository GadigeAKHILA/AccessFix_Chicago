"""Styling and rendering helpers for AccessFix Chicago."""
import html
import json
from datetime import datetime

import streamlit as st

CATEGORY_ICONS = {
    "sidewalk": "🚶",
    "curb_ramp": "♿",
    "road": "🛣️",
    "transit": "🚇",
    "snow": "❄️",
    "lighting": "💡",
    "pedestrian_path": "🚸",
    "sanitation": "🗑️",
    "infrastructure": "🏗️",
    "other": "📍",
}

STATUS = {
    "verified": ("Verified from official sources", "ok"),
    "partial": ("Partly verified", "mid"),
    "unverified": ("Not verified", "low"),
}


def esc(v):
    return html.escape(str(v or ""), quote=True)


def safe_url(u):
    u = str(u or "").strip()
    return u if u.startswith(("https://", "http://")) else ""


def inject_css(large_text=False, contrast=False):
    navy, sky, red = "#0B2545", "#3AA0E8", "#C8102E"
    border = "#10233F" if contrast else "#D6E2F0"
    base = "1.125rem" if large_text else "1rem"
    st.markdown(
        f"""
<style>
#MainMenu, footer {{visibility: hidden;}}
.stApp {{background: #F4F8FC; font-size: {base};}}
.block-container {{padding-top: 1.5rem; max-width: 1080px;}}
section[data-testid="stSidebar"] {{background: {navy};}}
section[data-testid="stSidebar"] * {{color: #FFFFFF !important;}}
section[data-testid="stSidebar"] .stRadio label {{padding: .35rem 0;}}

.hero {{
  position: relative; overflow: hidden; border-radius: 22px;
  background: linear-gradient(160deg, {navy} 0%, #16427A 70%, #2A6DB5 100%);
  color: #fff; padding: 2.6rem 2.2rem 5.2rem; margin-bottom: 1.4rem;
  box-shadow: 0 12px 32px rgba(11,37,69,.25);
}}
.hero h1 {{color:#fff; margin:0 0 .5rem; font-size: clamp(1.7rem, 4vw, 2.6rem); line-height:1.15;}}
.hero p {{color:#DCEBFA; margin:0; max-width: 640px; font-size: 1.05em;}}
.hero .stripe {{height:5px; width:90px; background:{red}; border-radius:4px; margin-bottom:1rem;}}
.skyline {{position:absolute; left:0; right:0; bottom:0; height:70px; opacity:.28;}}

.card {{
  background:#fff; border:1.5px solid {border}; border-radius:16px;
  padding:1.2rem 1.4rem; margin-bottom:1rem; color:#10233F;
  box-shadow: 0 2px 10px rgba(11,37,69,.06);
}}
.card h3 {{margin:0 0 .4rem; color:{navy}; font-size:1.2em;}}
.metric {{background:#fff; border:1.5px solid {border}; border-radius:16px;
  padding:1rem 1.1rem; box-shadow:0 2px 8px rgba(11,37,69,.05);}}
.metric .n {{font-size:2rem; font-weight:800; color:{navy}; line-height:1;}}
.metric .l {{color:#44566E; font-size:.9em; margin-top:.3rem;}}

.badge {{display:inline-block; padding:.2rem .65rem; border-radius:999px;
  font-weight:600; font-size:.82em; margin:0 .35rem .35rem 0;
  background:#E6F2FD; color:{navy}; border:1px solid #B9D8F4;}}
.badge.ok {{background:#E5F6EC; color:#145A32; border-color:#9FD8B5;}}
.badge.mid {{background:#FFF4DD; color:#7A4B00; border-color:#F0CF8A;}}
.badge.low {{background:#FDE8EB; color:#8A0F22; border-color:#F2A9B4;}}
.label {{font-size:.78em; text-transform:uppercase; letter-spacing:.07em;
  color:#44566E; font-weight:700; margin:.9rem 0 .25rem;}}
.plain {{background:#EEF6FE; border-left:4px solid {sky}; padding:.7rem 1rem;
  border-radius:8px; color:#10233F;}}
.warn {{background:#FFF4DD; border-left:4px solid #E0A100; padding:.6rem 1rem;
  border-radius:8px; margin-top:.5rem; color:#4A3200;}}
.conflict {{background:#FDE8EB; border-left:4px solid {red}; padding:.6rem 1rem;
  border-radius:8px; margin-top:.5rem; color:#5A0A16;}}
a {{color:#0B5CAD;}}
div.stButton > button {{border-radius:12px; font-weight:600;}}
div.stButton > button:focus-visible, textarea:focus-visible, input:focus-visible,
a:focus-visible {{outline:3px solid {sky} !important; outline-offset:2px;}}
@media (max-width: 640px) {{
  .hero {{padding:1.8rem 1.2rem 4.5rem;}}
  .block-container {{padding-left:.8rem; padding-right:.8rem;}}
}}
</style>
""",
        unsafe_allow_html=True,
    )


def hero():
    st.markdown(
        """
<div class="hero" role="banner">
  <div class="stripe"></div>
  <h1>Your city. Your voice. Your solution.</h1>
  <p>From everyday inconveniences to accessibility barriers, AccessFix connects
  everyone in Chicago with the right city services.</p>
  <svg class="skyline" viewBox="0 0 1200 70" preserveAspectRatio="none" aria-hidden="true">
    <path fill="#FFFFFF" d="M0 70V48h40V34h30v14h30V22h26V10h14v12h20v26h36V30h28v18h30V16h22V4h10v12h22v32h40V36h34v12h26V26h30v22h40V12h18V0h12v12h18v36h38V32h30v16h34V28h26v20h40V38h30v10h36V20h24V8h12v12h20v28h44V34h30v14h30V24h28v24h40V30h32v18h36V14h20V2h10v12h20v34h40V36h30v12h28V70z"/>
  </svg>
</div>
""",
        unsafe_allow_html=True,
    )


def metrics(result):
    issues = [i for i in result.get("issues", []) if isinstance(i, dict)]
    agencies, sources, drafts = set(), set(), 0
    for i in issues:
        if i.get("agency"):
            agencies.add(str(i["agency"]).strip().lower())
        for a in i.get("other_agencies") or []:
            if a:
                agencies.add(str(a).strip().lower())
        if safe_url(i.get("source")):
            sources.add(i["source"].strip())
        for u in i.get("supporting_sources") or []:
            if safe_url(u):
                sources.add(u.strip())
        for ev in i.get("evidence") or []:
            if isinstance(ev, dict) and safe_url(ev.get("url")):
                sources.add(ev["url"].strip())
        if i.get("complaint_en") or i.get("complaint_es"):
            drafts += 1
    items = [
        (len(issues), "Issues identified"),
        (len(agencies), "Agencies involved"),
        (len(sources), "Sources retrieved"),
        (drafts, "Reports prepared"),
    ]
    cols = st.columns(4)
    for col, (n, label) in zip(cols, items):
        col.markdown(
            f'<div class="metric"><div class="n">{n}</div><div class="l">{esc(label)}</div></div>',
            unsafe_allow_html=True,
        )


def _fmt_time(ts):
    if not ts:
        return "Not provided by the research service"
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00")).strftime(
            "%B %d, %Y, %I:%M %p"
        )
    except ValueError:
        return esc(ts)


def _link(url, text=None):
    url = safe_url(url)
    if not url:
        return ""
    return (
        f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">'
        f"{esc(text or url)}</a>"
    )


def render_issue(n, issue, researched_at, lang):
    icon = CATEGORY_ICONS.get(issue.get("category"), "📍")
    label, cls = STATUS.get(issue.get("evidence_status"), STATUS["unverified"])

    steps = "".join(f"<li>{esc(s)}</li>" for s in issue.get("steps") or []) or (
        "<li>No verified steps were found.</li>"
    )
    others = ", ".join(esc(a) for a in issue.get("other_agencies") or [] if a)
    src = _link(issue.get("source"))
    support = "".join(
        f"<div>• {_link(u)}</div>" for u in issue.get("supporting_sources") or [] if safe_url(u)
    )
    alts = ""
    for c in issue.get("alternative_channels") or []:
        if isinstance(c, dict):
            link = _link(c.get("url"), c.get("label") or c.get("url"))
            alts += f"<div>• {link or esc(c.get('label'))} {esc(c.get('detail'))}</div>"

    parts = [
        f'<div class="card" role="region" aria-label="Issue {n}: {esc(issue.get("title"))}">',
        f"<h3>{icon} {n}. {esc(issue.get('title') or 'Issue')}</h3>",
        f'<span class="badge">🏛 {esc(issue.get("agency") or "Agency not confirmed")}</span>',
        f'<span class="badge {cls}">{esc(label)}</span>',
    ]
    if others:
        parts.append(f'<div class="label">Other agencies that may be involved</div><div>{others}</div>')
    if issue.get("overlap_note"):
        parts.append(f'<div class="plain">{esc(issue["overlap_note"])}</div>')
    if issue.get("plain_language"):
        parts.append(f'<div class="label">In plain language</div><div class="plain">{esc(issue["plain_language"])}</div>')
    parts.append(f'<div class="label">Recommended next action</div><div><strong>{esc(issue.get("action") or "Not confirmed")}</strong></div>')
    parts.append(f'<div class="label">How to report</div><ol>{steps}</ol>')
    if src:
        parts.append(f'<div class="label">Official reporting portal</div><div>{src}</div>')
    if support:
        parts.append(f'<div class="label">More official sources</div>{support}')
    if alts:
        parts.append(f'<div class="label">Other ways to report</div>{alts}')
    if issue.get("conflicts"):
        parts.append(f'<div class="conflict"><strong>Conflicting information:</strong> {esc(issue["conflicts"])}</div>')
    if issue.get("missing"):
        parts.append(f'<div class="warn"><strong>Not verified / missing:</strong> {esc(issue["missing"])}</div>')
    parts.append(f'<div class="label">Researched</div><div>{_fmt_time(researched_at)}</div>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)

    questions = [q for q in issue.get("questions") or [] if q]
    if questions:
        st.info("**Add these details to make your report stronger:**\n\n" + "\n".join(f"- {q}" for q in questions))

    key = "complaint_es" if lang == "Español" else "complaint_en"
    text = issue.get(key) or issue.get("complaint_en") or issue.get("complaint_es") or ""
    suffix = "es" if key.endswith("es") else "en"
    st.markdown(f"**📋 Complaint draft ({'Español' if suffix == 'es' else 'English'})**")
    st.code(text, language=None, wrap_lines=True)
    st.download_button(
        "⬇️ Download this complaint (.txt)",
        data=text,
        file_name=f"accessfix_complaint_{n}_{suffix}.txt",
        mime="text/plain",
        key=f"dl_{n}_{key}",
    )

    evidence = [e for e in issue.get("evidence") or [] if isinstance(e, dict)]
    with st.expander(f"Supporting evidence ({len(evidence)})"):
        if not evidence:
            st.write("No evidence items were returned for this issue.")
        for e in evidence:
            link = _link(e.get("url"), e.get("title") or e.get("url"))
            st.markdown(
                f"{link or esc(e.get('title'))}<br><small>{esc(e.get('note'))}</small>",
                unsafe_allow_html=True,
            )
    st.divider()


def full_report(result):
    return json.dumps(result, indent=2, ensure_ascii=False)