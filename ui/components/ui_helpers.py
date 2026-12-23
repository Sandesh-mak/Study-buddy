"""Design system & reusable SaaS UI components for Study Buddy."""

from __future__ import annotations

import html
from collections.abc import MutableMapping, Sequence
from typing import Any

import streamlit as st

from ui.components.session_manager import FLASH_KEYS
from utils.exceptions import StudyBuddyError

ACCENT_HEX: dict[str, tuple[str, str]] = {
    "indigo": ("#4F46E5", "#EEF2FF"),
    "emerald": ("#059669", "#ECFDF5"),
    "amber": ("#D97706", "#FFFBEB"),
    "rose": ("#E11D48", "#FFF1F2"),
    "slate": ("#475569", "#F1F5F9"),
}


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _html_block(parts: Sequence[str]) -> str:
    """Join HTML fragments flush-left so Markdown never parses them as code blocks."""
    return "".join(part.strip() for part in parts)


def inject_custom_styles() -> None:
    """Inject Study Buddy's SaaS design system CSS."""
    css = (
        "<style>"
        "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');"
        ":root{"
        "--sb-bg:#F4F6FB;"
        "--sb-surface:#FFFFFF;"
        "--sb-border:#E2E8F0;"
        "--sb-border-strong:#CBD5E1;"
        "--sb-text:#0F172A;"
        "--sb-muted:#64748B;"
        "--sb-indigo:#4F46E5;"
        "--sb-indigo-dark:#4338CA;"
        "--sb-indigo-soft:#EEF2FF;"
        "--sb-emerald:#059669;"
        "--sb-amber:#D97706;"
        "--sb-rose:#E11D48;"
        "--sb-shadow:0 1px 2px rgba(15,23,42,0.04),0 6px 18px rgba(15,23,42,0.04);"
        "--sb-shadow-hover:0 4px 12px rgba(15,23,42,0.06),0 14px 28px rgba(79,70,229,0.08);"
        "}"
        "html,body,[class*='css']{font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif !important;}"
        ".stApp{background:var(--sb-bg);color:var(--sb-text);}"
        "header[data-testid='stHeader']{background:transparent !important;height:2.6rem;}"
        "#MainMenu,footer,[data-testid='stDecoration']{display:none !important;}"
        ".block-container{padding-top:1.75rem !important;padding-bottom:3rem !important;max-width:1240px !important;}"
        # Dark navy SaaS sidebar
        "section[data-testid='stSidebar']{"
        "background:linear-gradient(180deg,#0B1120 0%,#111827 60%,#1E293B 100%) !important;"
        "border-right:1px solid rgba(148,163,184,0.14);"
        "}"
        "section[data-testid='stSidebar'] [data-testid='stSidebarContent']{padding-top:1.1rem;}"
        "section[data-testid='stSidebar'] p,section[data-testid='stSidebar'] span,section[data-testid='stSidebar'] label{"
        "color:#E2E8F0 !important;}"
        "section[data-testid='stSidebar'] hr{border-color:rgba(148,163,184,0.18) !important;margin:0.9rem 0 !important;}"
        # Sidebar radio transformed into sleek nav links
        "section[data-testid='stSidebar'] div[data-testid='stRadio'] div[role='radiogroup']{gap:0.35rem;}"
        "section[data-testid='stSidebar'] div[data-testid='stRadio'] label{"
        "padding:0.65rem 0.9rem !important;border-radius:10px !important;margin:0 !important;"
        "cursor:pointer;border:1px solid transparent;transition:all 0.16s ease;"
        "font-size:0.92rem !important;font-weight:500 !important;"
        "}"
        "section[data-testid='stSidebar'] div[data-testid='stRadio'] label > div:first-child{display:none !important;}"
        "section[data-testid='stSidebar'] div[data-testid='stRadio'] label:hover{"
        "background:rgba(148,163,184,0.12) !important;}"
        "section[data-testid='stSidebar'] div[data-testid='stRadio'] label:has(input:checked){"
        "background:linear-gradient(90deg,rgba(79,70,229,0.34),rgba(99,102,241,0.16)) !important;"
        "border:1px solid rgba(129,140,248,0.45) !important;"
        "box-shadow:inset 3px 0 0 #818CF8;"
        "font-weight:600 !important;color:#FFFFFF !important;"
        "}"
        "section[data-testid='stSidebar'] .stButton > button{"
        "background:rgba(255,255,255,0.06) !important;color:#F1F5F9 !important;"
        "border:1px solid rgba(148,163,184,0.28) !important;border-radius:10px !important;"
        "font-weight:600 !important;transition:all 0.16s ease;"
        "}"
        "section[data-testid='stSidebar'] .stButton > button:hover{"
        "background:rgba(225,29,72,0.18) !important;border-color:rgba(251,113,133,0.55) !important;"
        "color:#FFE4E6 !important;}"
        # Sidebar brand & profile card
        ".sb-brand{display:flex;align-items:center;gap:0.7rem;padding:0.2rem 0.25rem 0.65rem 0.25rem;}"
        ".sb-logo{width:38px;height:38px;border-radius:11px;display:flex;align-items:center;justify-content:center;"
        "background:linear-gradient(135deg,#6366F1,#4F46E5);color:#FFFFFF;font-weight:800;font-size:1rem;"
        "box-shadow:0 6px 16px rgba(79,70,229,0.45);letter-spacing:-0.03em;}"
        ".sb-brand-name{color:#FFFFFF;font-size:1.08rem;font-weight:700;letter-spacing:-0.02em;line-height:1.15;}"
        ".sb-brand-tag{color:#94A3B8;font-size:0.72rem;font-weight:500;letter-spacing:0.02em;}"
        ".sb-profile{display:flex;align-items:center;gap:0.65rem;padding:0.65rem 0.75rem;border-radius:12px;"
        "background:rgba(255,255,255,0.06);border:1px solid rgba(148,163,184,0.16);margin-bottom:0.25rem;}"
        ".sb-avatar{width:34px;height:34px;border-radius:999px;display:flex;align-items:center;justify-content:center;"
        "background:linear-gradient(135deg,#38BDF8,#6366F1);color:#FFFFFF;font-weight:700;font-size:0.86rem;flex-shrink:0;}"
        ".sb-user-name{color:#F8FAFC;font-size:0.86rem;font-weight:600;line-height:1.2;}"
        ".sb-user-meta{color:#94A3B8;font-size:0.72rem;line-height:1.25;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:160px;}"
        ".sb-role-chip{display:inline-block;margin-top:0.18rem;padding:1px 7px;border-radius:999px;font-size:0.66rem;"
        "font-weight:600;text-transform:uppercase;letter-spacing:0.05em;background:rgba(99,102,241,0.28);color:#C7D2FE;}"
        ".sb-nav-label{color:#64748B;font-size:0.68rem;font-weight:700;text-transform:uppercase;letter-spacing:0.09em;padding:0.2rem 0.35rem 0.35rem;}"
        # Hero header banner
        ".sb-hero{display:flex;justify-content:space-between;align-items:center;gap:1.2rem;flex-wrap:wrap;"
        "background:linear-gradient(135deg,#FFFFFF 0%,#F8FAFF 62%,#EEF2FF 100%);"
        "border:1px solid var(--sb-border);border-radius:18px;padding:1.35rem 1.6rem;"
        "box-shadow:var(--sb-shadow);margin-bottom:1.15rem;}"
        ".sb-eyebrow{font-size:0.72rem;font-weight:700;text-transform:uppercase;letter-spacing:0.09em;color:var(--sb-indigo);margin-bottom:0.28rem;}"
        ".sb-hero-title{font-size:1.78rem;font-weight:800;letter-spacing:-0.03em;color:var(--sb-text);margin:0;line-height:1.15;}"
        ".sb-hero-sub{font-size:0.93rem;color:var(--sb-muted);margin:0.35rem 0 0 0;line-height:1.45;}"
        ".sb-hero-badge{display:inline-flex;align-items:center;gap:0.4rem;padding:0.42rem 0.85rem;border-radius:999px;"
        "background:#FFFFFF;border:1px solid #C7D2FE;color:var(--sb-indigo-dark);font-size:0.78rem;font-weight:600;"
        "box-shadow:0 2px 6px rgba(79,70,229,0.08);white-space:nowrap;}"
        # KPI cards grid
        ".sb-kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:0.85rem;margin-bottom:0.85rem;}"
        ".sb-kpi-card{background:var(--sb-surface);border:1px solid var(--sb-border);border-radius:15px;"
        "padding:1rem 1.12rem 0.95rem;box-shadow:var(--sb-shadow);position:relative;overflow:hidden;"
        "transition:transform 0.16s ease,box-shadow 0.16s ease;}"
        ".sb-kpi-card:hover{transform:translateY(-2px);box-shadow:var(--sb-shadow-hover);}"
        ".sb-kpi-top{position:absolute;top:0;left:0;right:0;height:3.5px;}"
        ".sb-kpi-label{font-size:0.74rem;font-weight:600;color:var(--sb-muted);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.42rem;}"
        ".sb-kpi-val{font-size:1.68rem;font-weight:800;letter-spacing:-0.03em;color:var(--sb-text);font-variant-numeric:tabular-nums;line-height:1.1;}"
        ".sb-kpi-delta{display:inline-block;margin-top:0.48rem;padding:0.16rem 0.52rem;border-radius:999px;font-size:0.72rem;font-weight:600;}"
        # Section header
        ".sb-sec-head{display:flex;align-items:center;gap:0.55rem;margin:0.5rem 0 0.22rem 0;}"
        ".sb-sec-bar{width:4px;height:18px;border-radius:999px;background:var(--sb-indigo);}"
        ".sb-sec-title{font-size:1.08rem;font-weight:700;letter-spacing:-0.015em;color:var(--sb-text);margin:0;}"
        ".sb-sec-cap{font-size:0.84rem;color:var(--sb-muted);margin:0 0 0.72rem 0;}"
        # Progress bar card
        ".sb-prog-wrap{background:var(--sb-surface);border:1px solid var(--sb-border);border-radius:14px;padding:0.82rem 1.05rem;box-shadow:var(--sb-shadow);margin-bottom:0.75rem;}"
        ".sb-prog-meta{display:flex;justify-content:space-between;align-items:center;font-size:0.82rem;margin-bottom:0.45rem;}"
        ".sb-prog-label{font-weight:600;color:var(--sb-text);}"
        ".sb-prog-sub{color:var(--sb-muted);font-size:0.79rem;font-variant-numeric:tabular-nums;}"
        ".sb-prog-track{width:100%;height:9px;border-radius:999px;background:#E2E8F0;overflow:hidden;}"
        ".sb-prog-fill{height:100%;border-radius:999px;transition:width 0.35s ease;}"
        # Surface cards, pills & chips
        ".sb-card{background:var(--sb-surface);border:1px solid var(--sb-border);border-radius:15px;padding:0.95rem 1.12rem;box-shadow:var(--sb-shadow);margin-bottom:0.62rem;transition:border-color 0.15s ease,box-shadow 0.15s ease;}"
        ".sb-card:hover{border-color:#CBD5E1;box-shadow:var(--sb-shadow-hover);}"
        ".sb-card-row{display:flex;justify-content:space-between;align-items:flex-start;gap:0.8rem;flex-wrap:wrap;}"
        ".sb-card-title{font-size:0.95rem;font-weight:700;color:var(--sb-text);margin:0;line-height:1.3;}"
        ".sb-card-meta{font-size:0.8rem;color:var(--sb-muted);margin-top:0.2rem;}"
        ".sb-pill{display:inline-flex;align-items:center;gap:0.28rem;padding:0.16rem 0.56rem;border-radius:999px;font-size:0.72rem;font-weight:600;white-space:nowrap;}"
        ".sb-chip{display:inline-block;padding:0.12rem 0.48rem;border-radius:6px;background:#F1F5F9;color:#334155;font-size:0.72rem;font-weight:600;font-variant-numeric:tabular-nums;}"
        # Alert & empty state cards
        ".sb-alert{border-radius:12px;padding:0.68rem 0.9rem;margin-bottom:0.5rem;border:1px solid var(--sb-border);background:#FFFFFF;border-left-width:4px;font-size:0.84rem;line-height:1.4;box-shadow:0 1px 2px rgba(15,23,42,0.03);}"
        ".sb-alert-title{font-weight:700;color:var(--sb-text);margin-bottom:0.14rem;font-size:0.82rem;}"
        ".sb-alert-msg{color:#475569;}"
        ".sb-empty{text-align:center;background:var(--sb-surface);border:1.5px dashed var(--sb-border-strong);border-radius:16px;padding:1.75rem 1.2rem;margin:0.6rem 0;}"
        ".sb-empty-icon{font-size:1.4rem;color:var(--sb-indigo);margin-bottom:0.35rem;}"
        ".sb-empty-title{font-size:0.98rem;font-weight:700;color:var(--sb-text);margin-bottom:0.2rem;}"
        ".sb-empty-desc{font-size:0.86rem;color:var(--sb-muted);}"
        # Horizontal meter bar rows
        ".sb-meter-row{background:var(--sb-surface);border:1px solid var(--sb-border);border-radius:12px;padding:0.62rem 0.85rem;margin-bottom:0.45rem;}"
        ".sb-meter-top{display:flex;justify-content:space-between;align-items:center;font-size:0.82rem;margin-bottom:0.36rem;gap:0.6rem;}"
        ".sb-meter-track{width:100%;height:7px;border-radius:999px;background:#E2E8F0;overflow:hidden;}"
        ".sb-meter-fill{height:100%;border-radius:999px;}"
        # Auth showcase panel
        ".sb-auth-panel{background:linear-gradient(145deg,#0B1120 0%,#1E1B4B 60%,#312E81 100%);"
        "border-radius:20px;padding:2.2rem 2rem;color:#F8FAFC;box-shadow:0 16px 38px rgba(15,23,42,0.16);}"
        ".sb-auth-kicker{display:inline-block;padding:0.25rem 0.7rem;border-radius:999px;background:rgba(129,140,248,0.22);"
        "border:1px solid rgba(165,180,252,0.35);color:#C7D2FE;font-size:0.72rem;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;margin-bottom:1rem;}"
        ".sb-auth-h{font-size:2rem;font-weight:800;letter-spacing:-0.03em;line-height:1.12;margin:0 0 0.7rem 0;color:#FFFFFF;}"
        ".sb-auth-p{font-size:0.94rem;color:#CBD5E1;line-height:1.55;margin:0 0 1.4rem 0;}"
        ".sb-auth-feat{display:flex;gap:0.7rem;align-items:flex-start;margin-bottom:0.9rem;}"
        ".sb-auth-dot{width:24px;height:24px;border-radius:8px;background:rgba(99,102,241,0.32);color:#E0E7FF;"
        "display:flex;align-items:center;justify-content:center;font-size:0.76rem;font-weight:700;flex-shrink:0;margin-top:0.1rem;}"
        ".sb-auth-ft{color:#FFFFFF;font-size:0.88rem;font-weight:600;line-height:1.25;}"
        ".sb-auth-fd{color:#94A3B8;font-size:0.79rem;line-height:1.35;margin-top:0.12rem;}"
        # Streamlit native widget polish
        "div[data-testid='stTabs'] [role='tablist']{gap:0.4rem;border-bottom:1px solid var(--sb-border);padding-bottom:0.25rem;margin-bottom:0.85rem;}"
        "div[data-testid='stTabs'] button[role='tab']{"
        "border-radius:9px !important;padding:0.48rem 0.95rem !important;font-weight:600 !important;"
        "font-size:0.88rem !important;color:var(--sb-muted) !important;border:1px solid transparent !important;"
        "}"
        "div[data-testid='stTabs'] button[role='tab'][aria-selected='true']{"
        "background:var(--sb-indigo-soft) !important;color:var(--sb-indigo-dark) !important;"
        "border:1px solid #C7D2FE !important;"
        "}"
        "div[data-testid='stForm'],div[data-testid='stExpander']{"
        "background:var(--sb-surface);border:1px solid var(--sb-border) !important;"
        "border-radius:15px !important;box-shadow:var(--sb-shadow);"
        "}"
        "div[data-testid='stForm']{padding:1.1rem 1.15rem !important;}"
        "button[kind='primary']{"
        "background:linear-gradient(135deg,#4F46E5,#4338CA) !important;color:#FFFFFF !important;"
        "border:none !important;border-radius:10px !important;font-weight:600 !important;"
        "box-shadow:0 4px 12px rgba(79,70,229,0.28) !important;transition:all 0.16s ease !important;"
        "}"
        "button[kind='primary']:hover{"
        "transform:translateY(-1px) !important;box-shadow:0 7px 18px rgba(79,70,229,0.36) !important;"
        "}"
        ".stButton > button:not([kind='primary']){border-radius:10px !important;font-weight:600 !important;}"
        "div[data-testid='stDataFrame']{border:1px solid var(--sb-border);border-radius:13px;overflow:hidden;box-shadow:var(--sb-shadow);}"
        "div[data-testid='stMetric']{background:var(--sb-surface);border:1px solid var(--sb-border);border-radius:14px;padding:12px 15px;box-shadow:var(--sb-shadow);}"
        "div[data-testid='stAlert']{border-radius:12px !important;}"
        "hr{border-color:var(--sb-border) !important;margin:1.15rem 0 !important;}"
        "</style>"
    )
    st.markdown(css, unsafe_allow_html=True)


def render_sidebar_brand(username: str, role: str, email: str = "") -> None:
    """Render sleek brand mark and authenticated user profile card in sidebar."""
    initial = _esc((username[:1] or "U").upper())
    parts = [
        '<div class="sb-brand">',
        '<div class="sb-logo">SB</div>',
        '<div>',
        '<div class="sb-brand-name">Study Buddy</div>',
        '<div class="sb-brand-tag">Academic Planner</div>',
        '</div></div>',
        '<div class="sb-profile">',
        f'<div class="sb-avatar">{initial}</div>',
        '<div style="min-width:0;">',
        f'<div class="sb-user-name">{_esc(username)}</div>',
    ]
    if email:
        parts.append(f'<div class="sb-user-meta">{_esc(email)}</div>')
    parts.append(f'<span class="sb-role-chip">{_esc(role)}</span>')
    parts.append('</div></div>')
    st.markdown(_html_block(parts), unsafe_allow_html=True)


def render_page_header(
    title: str,
    subtitle: str = "",
    *,
    eyebrow: str = "Study Buddy Workspace",
    badge: str = "",
) -> None:
    """Display a modern elevated SaaS page header banner."""
    parts = [
        '<div class="sb-hero">',
        '<div style="min-width:220px;flex:1;">',
        f'<div class="sb-eyebrow">{_esc(eyebrow)}</div>',
        f'<h1 class="sb-hero-title">{_esc(title)}</h1>',
    ]
    if subtitle:
        parts.append(f'<p class="sb-hero-sub">{_esc(subtitle)}</p>')
    parts.append('</div>')
    if badge:
        parts.append(f'<div class="sb-hero-badge">{_esc(badge)}</div>')
    parts.append('</div>')
    st.markdown(_html_block(parts), unsafe_allow_html=True)


def render_section_header(title: str, caption: str = "") -> None:
    """Display a refined section title with an indigo accent bar."""
    parts = [
        '<div class="sb-sec-head">',
        '<span class="sb-sec-bar"></span>',
        f'<h3 class="sb-sec-title">{_esc(title)}</h3>',
        '</div>',
    ]
    if caption:
        parts.append(f'<p class="sb-sec-cap">{_esc(caption)}</p>')
    st.markdown(_html_block(parts), unsafe_allow_html=True)


def render_kpi_row(items: Sequence[tuple[Any, ...]]) -> None:
    """Render elevated KPI cards. Accepts 3-tuples (label, value, delta) or 4-tuples with accent."""
    if not items:
        return
    default_accents = ("indigo", "amber", "rose", "emerald", "slate")
    cards = ['<div class="sb-kpi-grid">']
    for idx, item in enumerate(items):
        label, value, delta = item[0], item[1], item[2]
        accent_key = item[3] if len(item) >= 4 else default_accents[idx % len(default_accents)]
        fg, bg = ACCENT_HEX.get(str(accent_key), ACCENT_HEX["indigo"])
        cards.append('<div class="sb-kpi-card">')
        cards.append(f'<div class="sb-kpi-top" style="background:{fg};"></div>')
        cards.append(f'<div class="sb-kpi-label">{_esc(label)}</div>')
        cards.append(f'<div class="sb-kpi-val">{_esc(value)}</div>')
        if delta is not None and str(delta).strip():
            cards.append(
                f'<span class="sb-kpi-delta" style="color:{fg};background:{bg};">{_esc(delta)}</span>'
            )
        cards.append('</div>')
    cards.append('</div>')
    st.markdown(_html_block(cards), unsafe_allow_html=True)


def render_progress_bar(
    percentage: float,
    *,
    label: str = "Overall Progress",
    sublabel: str = "",
    accent: str = "indigo",
) -> None:
    """Render a sleek horizontal gradient progress bar card."""
    pct = max(0.0, min(100.0, float(percentage)))
    fg, _ = ACCENT_HEX.get(accent, ACCENT_HEX["indigo"])
    grad = f"linear-gradient(90deg,{fg},#818CF8)" if accent == "indigo" else fg
    right_txt = sublabel if sublabel else f"{pct:.1f}%"
    parts = [
        '<div class="sb-prog-wrap">',
        '<div class="sb-prog-meta">',
        f'<span class="sb-prog-label">{_esc(label)}</span>',
        f'<span class="sb-prog-sub">{_esc(right_txt)}</span>',
        '</div>',
        '<div class="sb-prog-track">',
        f'<div class="sb-prog-fill" style="width:{pct:.1f}%;background:{grad};"></div>',
        '</div></div>',
    ]
    st.markdown(_html_block(parts), unsafe_allow_html=True)


def render_meter_bars(rows: Sequence[dict[str, Any]]) -> None:
    """Render horizontal load/progress meter rows."""
    parts: list[str] = []
    for row in rows:
        pct = max(0.0, min(100.0, float(row.get("pct", 0.0))))
        fg, bg = ACCENT_HEX.get(str(row.get("accent", "indigo")), ACCENT_HEX["indigo"])
        badge = row.get("badge_text")
        badge_html = (
            f'<span class="sb-pill" style="color:{fg};background:{bg};">{_esc(badge)}</span>'
            if badge
            else ""
        )
        parts.extend(
            [
                '<div class="sb-meter-row">',
                '<div class="sb-meter-top">',
                f'<span style="font-weight:600;color:#0F172A;">{_esc(row.get("label", ""))}</span>',
                '<span style="display:flex;align-items:center;gap:0.45rem;">',
                f'<span style="color:#64748B;font-variant-numeric:tabular-nums;">{_esc(row.get("right_text", ""))}</span>',
                badge_html,
                '</span></div>',
                '<div class="sb-meter-track">',
                f'<div class="sb-meter-fill" style="width:{pct:.1f}%;background:{fg};"></div>',
                '</div></div>',
            ]
        )
    st.markdown(_html_block(parts), unsafe_allow_html=True)


def pill_html(text: str, accent: str = "slate") -> str:
    """Return an escaped HTML pill badge."""
    fg, bg = ACCENT_HEX.get(accent, ACCENT_HEX["slate"])
    return f'<span class="sb-pill" style="color:{fg};background:{bg};">{_esc(text)}</span>'


def priority_accent(score: float) -> str:
    """Map numeric priority score (0-100) to a semantic accent key."""
    val = float(score)
    if val >= 80:
        return "rose"
    if val >= 60:
        return "amber"
    if val >= 40:
        return "indigo"
    return "slate"


def priority_label(score: float) -> str:
    """Map numeric priority score (0-100) to a concise label."""
    val = float(score)
    if val >= 80:
        return "Critical"
    if val >= 60:
        return "High"
    if val >= 40:
        return "Medium"
    return "Low"


def status_accent(status: str) -> str:
    """Map task/account status to a semantic accent key."""
    low = str(status).strip().lower()
    if low in {"completed", "active", "resolved"}:
        return "emerald"
    if low in {"in progress", "blocking"}:
        return "indigo"
    if low in {"deadline conflict", "inactive", "overdue"}:
        return "rose"
    return "slate"


def render_alert_card(title: str, message: str, severity: str = "high") -> None:
    """Render a left-accent semantic alert card."""
    accent = "rose" if severity == "high" else ("amber" if severity == "medium" else "indigo")
    fg, _ = ACCENT_HEX[accent]
    parts = [
        f'<div class="sb-alert" style="border-left-color:{fg};">',
        f'<div class="sb-alert-title">{_esc(title)}</div>',
        f'<div class="sb-alert-msg">{_esc(message)}</div>',
        '</div>',
    ]
    st.markdown(_html_block(parts), unsafe_allow_html=True)


def render_empty_card(title: str, message: str, icon: str = "◇") -> None:
    """Render a friendly dashed empty-state card."""
    parts = [
        '<div class="sb-empty">',
        f'<div class="sb-empty-icon">{_esc(icon)}</div>',
        f'<div class="sb-empty-title">{_esc(title)}</div>',
        f'<div class="sb-empty-desc">{_esc(message)}</div>',
        '</div>',
    ]
    st.markdown(_html_block(parts), unsafe_allow_html=True)


def render_flash_messages(state: MutableMapping[str, Any]) -> None:
    """Render and consume any queued one-shot feedback banners."""
    for key in FLASH_KEYS:
        msg = state.get(key)
        if not msg:
            continue
        if key == "flash_error":
            st.error(str(msg))
        elif key == "flash_success":
            st.success(str(msg))
        else:
            st.info(str(msg))
        state[key] = None


def format_hours(hours: float) -> str:
    """Format duration in hours consistently."""
    return f"{float(hours):.2f}h"


def show_empty_state(message: str) -> None:
    """Display a friendly empty-state card (backward-compatible helper)."""
    render_empty_card("Nothing here yet", message)


def show_error(exc: Exception) -> None:
    """Display clean user-facing errors without leaking internal tracebacks."""
    if isinstance(exc, StudyBuddyError):
        st.error(str(exc))
    else:
        st.error("An unexpected error occurred. Please try again.")
