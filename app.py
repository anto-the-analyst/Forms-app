"""JC Facets Staff & Family Enrollment Survey.

Deployment target: Streamlit Community Cloud.
Responses are submitted to a Google Apps Script web-app endpoint stored in
Streamlit secrets. The endpoint is never shown in the staff-facing interface.
"""

from __future__ import annotations

import html
import json
import time
import uuid
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import requests
import streamlit as st


SPREADSHEET_ID = "1qFRhmbYunK4ouCYeaKJNHDU53Gq5uWxzx5j7UEFrGq8"
INDIA_TIMEZONE = ZoneInfo("Asia/Kolkata")
RELATIONSHIPS = [
    "Spouse",
    "Son",
    "Daughter",
    "Father",
    "Mother",
    "Brother",
    "Sister",
    "Other",
]


st.set_page_config(
    page_title="JC Facets Staff Enrollment Survey",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --jc-navy: #10284e;
            --jc-blue: #1766c2;
            --jc-blue-dark: #0c4c97;
            --jc-sky: #edf6ff;
            --jc-gold: #edb33c;
            --jc-ink: #18263b;
            --jc-muted: #68778d;
            --jc-border: #d9e4f0;
            --jc-success: #147348;
        }

        [data-testid="stAppViewContainer"] {
            background:
                radial-gradient(circle at 92% 3%, rgba(23,102,194,.13), transparent 26rem),
                radial-gradient(circle at 6% 32%, rgba(237,179,60,.08), transparent 23rem),
                linear-gradient(180deg, #f8fbff 0%, #edf3fa 100%);
            color: var(--jc-ink);
        }

        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stToolbar"] { right: 1rem; }
        .block-container {
            max-width: 1180px;
            padding-top: 1.25rem;
            padding-bottom: 3.5rem;
        }

        .jc-header {
            position: relative;
            overflow: hidden;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1.25rem;
            margin-bottom: 1.15rem;
            padding: 1.1rem 1.25rem;
            color: white;
            background: linear-gradient(112deg, #0b2244 0%, #0f4f99 72%, #176bc2 100%);
            border-bottom: 3px solid var(--jc-gold);
            border-radius: 20px;
            box-shadow: 0 18px 42px rgba(16,40,78,.18);
        }
        .jc-header::after {
            content: "";
            position: absolute;
            width: 210px;
            height: 210px;
            right: -75px;
            top: -105px;
            border-radius: 50%;
            border: 32px solid rgba(255,255,255,.06);
        }
        .jc-brand { position: relative; z-index: 1; display: flex; align-items: center; gap: .85rem; }
        .jc-mark {
            width: 50px;
            height: 50px;
            display: grid;
            place-items: center;
            flex: 0 0 auto;
            color: var(--jc-navy);
            background: white;
            border: 2px solid rgba(255,255,255,.75);
            border-radius: 50%;
            box-shadow: 0 8px 20px rgba(0,0,0,.17);
            font-size: 1rem;
            font-weight: 900;
        }
        .jc-brand strong { display: block; font-size: 1.08rem; letter-spacing: -.02em; }
        .jc-brand span { display: block; margin-top: .12rem; color: #cfe4ff; font-size: .72rem; }
        .jc-secure {
            position: relative;
            z-index: 1;
            display: inline-flex;
            align-items: center;
            gap: .45rem;
            padding: .45rem .7rem;
            border: 1px solid rgba(255,255,255,.32);
            border-radius: 999px;
            background: rgba(255,255,255,.13);
            font-size: .68rem;
            font-weight: 800;
            letter-spacing: .08em;
            text-transform: uppercase;
            white-space: nowrap;
        }
        .jc-secure-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #78e4a6;
            box-shadow: 0 0 0 4px rgba(120,228,166,.13);
        }

        .jc-intro { margin: .55rem 0 1.15rem; }
        .jc-eyebrow {
            margin: 0 0 .35rem;
            color: var(--jc-blue);
            font-size: .7rem;
            font-weight: 900;
            letter-spacing: .12em;
            text-transform: uppercase;
        }
        .jc-intro h1 {
            margin: 0;
            max-width: 820px;
            color: var(--jc-navy);
            font-size: clamp(2rem, 4vw, 3rem);
            line-height: 1.08;
            letter-spacing: -.045em;
        }
        .jc-intro p {
            max-width: 780px;
            margin: .65rem 0 0;
            color: var(--jc-muted);
            font-size: .98rem;
            line-height: 1.65;
        }
        .jc-chips { display: flex; flex-wrap: wrap; gap: .55rem; margin-top: .85rem; }
        .jc-chip {
            display: inline-flex;
            align-items: center;
            gap: .4rem;
            padding: .42rem .7rem;
            border-radius: 999px;
            color: #315b86;
            background: #eaf4ff;
            border: 1px solid #c7dff7;
            font-size: .73rem;
            font-weight: 750;
        }
        .jc-chip.required { color: #824d00; background: #fff4d9; border-color: #f2d58e; }

        .survey-journey {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: .55rem;
            margin: .2rem 0 1rem;
        }
        .journey-item {
            position: relative;
            display: flex;
            align-items: center;
            gap: .55rem;
            min-width: 0;
            padding: .65rem .7rem;
            color: #4f6178;
            background: rgba(255,255,255,.86);
            border: 1px solid #d9e4f0;
            border-radius: 13px;
            box-shadow: 0 8px 20px rgba(27,57,102,.05);
            font-size: .7rem;
            font-weight: 800;
        }
        .journey-number {
            width: 24px;
            height: 24px;
            display: grid;
            place-items: center;
            flex: 0 0 auto;
            color: white;
            background: var(--jc-blue);
            border-radius: 50%;
            font-size: .65rem;
            box-shadow: 0 5px 12px rgba(23,102,194,.18);
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            border: 1px solid rgba(168,185,207,.58);
            border-radius: 18px;
            background: rgba(255,255,255,.96);
            box-shadow: 0 16px 40px rgba(27,57,102,.08);
            transition: border-color .2s ease, box-shadow .2s ease, transform .2s ease;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] > div { padding: .25rem .25rem .2rem; }
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.section-heading) {
            overflow: hidden;
            border-left: 4px solid var(--jc-blue);
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.section-heading):hover {
            border-color: #a9c8e8;
            border-left-color: var(--jc-blue-dark);
            box-shadow: 0 18px 46px rgba(27,57,102,.11);
        }

        .section-heading { display: flex; align-items: flex-start; gap: .75rem; margin-bottom: .3rem; }
        .section-step {
            width: 32px;
            height: 32px;
            display: grid;
            place-items: center;
            flex: 0 0 auto;
            color: white;
            background: var(--jc-blue);
            border-radius: 50%;
            box-shadow: 0 7px 15px rgba(23,102,194,.2);
            font-size: .78rem;
            font-weight: 900;
        }
        .section-heading h3 { margin: .05rem 0 0; color: var(--jc-navy); font-size: 1.05rem; }
        .section-heading p { margin: .15rem 0 0; color: var(--jc-muted); font-size: .73rem; }

        label[data-testid="stWidgetLabel"] p { color: #263753; font-size: .82rem; font-weight: 750; }

        /* Keep every selectable value in survey Sections 1–4 clearly visible. */
        div[role="radiogroup"] label,
        div[role="radiogroup"] label p,
        div[role="radiogroup"] label span,
        [data-testid="stCheckbox"] label,
        [data-testid="stCheckbox"] label p,
        [data-testid="stCheckbox"] label span,
        [data-testid="stTextInput"] input,
        [data-testid="stTextArea"] textarea,
        [data-testid="stNumberInput"] input,
        [data-baseweb="select"] > div,
        [data-baseweb="select"] span {
            color: #111827 !important;
            -webkit-text-fill-color: #111827 !important;
        }
        [data-testid="stTextInput"] input::placeholder,
        [data-testid="stTextArea"] textarea::placeholder,
        [data-testid="stNumberInput"] input::placeholder {
            color: #64748b !important;
            -webkit-text-fill-color: #64748b !important;
            opacity: 1 !important;
        }

        ul[role="listbox"] {
            color: #111827 !important;
            background: #ffffff !important;
        }
        li[role="option"],
        li[role="option"] * {
            color: #111827 !important;
            -webkit-text-fill-color: #111827 !important;
        }
        [data-baseweb="input"] > div,
        [data-baseweb="select"] > div,
        textarea {
            border-color: #cbd9e9 !important;
            border-radius: 11px !important;
            background: #ffffff !important;
        }
        [data-baseweb="input"] input,
        [data-baseweb="select"] input,
        [data-testid="stNumberInput"] input,
        textarea {
            color: #000000 !important;
            -webkit-text-fill-color: #000000 !important;
            caret-color: #000000 !important;
            background: #ffffff !important;
        }
        [data-baseweb="input"] > div:focus-within,
        [data-baseweb="select"] > div:focus-within,
        textarea:focus {
            border-color: var(--jc-blue) !important;
            box-shadow: 0 0 0 3px rgba(23,102,194,.10) !important;
        }
        div[role="radiogroup"] { gap: .6rem; }
        div[role="radiogroup"] label {
            padding: .55rem .8rem;
            border: 1px solid var(--jc-border);
            border-radius: 999px;
            background: #fff;
        }
        div[role="radiogroup"] label:has(input:checked) {
            border-color: var(--jc-blue);
            background: var(--jc-sky);
            box-shadow: inset 0 0 0 1px var(--jc-blue);
        }
        div[data-testid="stCheckbox"] label { align-items: flex-start; }

        [data-testid="stExpander"] details {
            overflow: hidden;
            border: 1px solid #ccdaea !important;
            border-radius: 14px !important;
            background: linear-gradient(180deg, #ffffff, #f7fbff) !important;
            box-shadow: 0 8px 22px rgba(27,57,102,.05);
        }
        [data-testid="stExpander"] summary {
            color: var(--jc-navy) !important;
            background: #f3f8fe;
            font-weight: 800;
        }
        [data-testid="stAlert"] {
            border-radius: 13px;
            box-shadow: 0 7px 18px rgba(27,57,102,.05);
        }

        .stButton > button,
        button[data-testid^="stBaseButton-"] {
            min-height: 2.7rem;
            color: var(--jc-navy) !important;
            background: #edf2f7 !important;
            border: 1px solid #cbd8e7 !important;
            border-radius: 11px;
            font-weight: 800;
            transition: transform .16s ease, box-shadow .16s ease;
        }
        .stButton > button *,
        button[data-testid^="stBaseButton-"] * {
            color: inherit !important;
            fill: currentColor !important;
            opacity: 1 !important;
            visibility: visible !important;
        }
        .stButton > button:hover,
        button[data-testid^="stBaseButton-"]:hover {
            color: #0a3f7b !important;
            background: #e2ebf5 !important;
            border-color: #9db7d3 !important;
            transform: translateY(-1px);
            box-shadow: 0 8px 18px rgba(27,57,102,.12);
        }
        .stButton > button[kind="primary"],
        button[data-testid="stBaseButton-primary"] {
            border: 1px solid var(--jc-blue-dark) !important;
            color: #ffffff !important;
            background: linear-gradient(135deg, var(--jc-blue), var(--jc-blue-dark)) !important;
            box-shadow: 0 9px 20px rgba(23,102,194,.2);
        }
        .stButton > button[kind="primary"] *,
        button[data-testid="stBaseButton-primary"] * {
            color: #ffffff !important;
            fill: #ffffff !important;
            text-shadow: 0 1px 1px rgba(0,0,0,.12);
        }
        .stButton > button[kind="primary"]:hover,
        button[data-testid="stBaseButton-primary"]:hover {
            color: #ffffff !important;
            background: linear-gradient(135deg, #125aab, #083f80) !important;
            border-color: #083f80 !important;
            box-shadow: 0 12px 25px rgba(23,102,194,.28);
        }
        .stButton > button[kind="primary"]:disabled,
        button[data-testid="stBaseButton-primary"]:disabled {
            color: #ffffff !important;
            background: #6e9ac8 !important;
            opacity: .72 !important;
        }

        .side-card {
            margin-bottom: .75rem;
            padding: 1rem;
            border: 1px solid #d5e2ef;
            border-radius: 16px;
            background: rgba(255,255,255,.95);
            box-shadow: 0 12px 30px rgba(27,57,102,.07);
        }
        .side-card h4 { margin: 0 0 .55rem; color: var(--jc-navy); font-size: .86rem; }
        .side-card p { margin: 0; color: var(--jc-muted); font-size: .72rem; line-height: 1.6; }
        .side-card ul { margin: .25rem 0 0; padding-left: 1.05rem; color: var(--jc-muted); font-size: .72rem; line-height: 1.7; }
        .privacy-card { background: linear-gradient(145deg, #f7fbff, #edf7ff); border-color: #c7dff4; }
        .privacy-icon {
            width: 32px;
            height: 32px;
            display: grid;
            place-items: center;
            margin-bottom: .6rem;
            color: white;
            background: var(--jc-blue);
            border-radius: 10px;
            font-size: .85rem;
            font-weight: 900;
        }

        .review-card {
            margin: .45rem 0;
            padding: .95rem 1rem;
            border: 1px solid var(--jc-border);
            border-left: 4px solid var(--jc-blue);
            border-radius: 14px;
            background: linear-gradient(145deg, #ffffff, #f6faff);
            box-shadow: 0 10px 25px rgba(27,57,102,.06);
        }
        .review-card h4 { margin: 0 0 .65rem; color: var(--jc-blue-dark); font-size: .8rem; letter-spacing: .06em; text-transform: uppercase; }
        .review-row { display: grid; grid-template-columns: 160px 1fr; gap: .55rem; padding: .3rem 0; border-bottom: 1px dashed #e1e8f1; font-size: .78rem; }
        .review-row:last-child { border-bottom: 0; }
        .review-row span { color: var(--jc-muted); }
        .review-row strong { color: var(--jc-ink); overflow-wrap: anywhere; }

        .success-card {
            max-width: 720px;
            margin: 2rem auto;
            padding: 2.4rem 1.5rem;
            text-align: center;
            border: 1px solid #bfe0ce;
            border-radius: 22px;
            background: linear-gradient(150deg, #ffffff, #f2fbf6);
            box-shadow: 0 20px 55px rgba(20,115,72,.12);
        }
        .success-mark {
            width: 64px;
            height: 64px;
            display: grid;
            place-items: center;
            margin: 0 auto .9rem;
            color: white;
            background: var(--jc-success);
            border-radius: 50%;
            box-shadow: 0 12px 28px rgba(20,115,72,.24);
            font-size: 1.6rem;
            font-weight: 900;
        }
        .success-card h2 { margin: 0; color: var(--jc-navy); font-size: 1.55rem; }
        .success-card p { max-width: 540px; margin: .55rem auto 0; color: var(--jc-muted); line-height: 1.6; }

        #MainMenu, footer { visibility: hidden; }
        @media (max-width: 680px) {
            .block-container { padding: .75rem .85rem 2.5rem; }
            .jc-header { align-items: flex-start; padding: .9rem; border-radius: 16px; }
            .jc-secure { font-size: .55rem; padding: .35rem .5rem; }
            .jc-brand span { display: none; }
            .jc-intro h1 { font-size: 2rem; }
            .survey-journey {
                display: flex;
                overflow-x: auto;
                padding-bottom: .25rem;
                scroll-snap-type: x mandatory;
            }
            .journey-item { min-width: 128px; scroll-snap-align: start; }
            .review-row { grid-template-columns: 1fr; gap: .08rem; }
            .stButton > button,
            button[data-testid^="stBaseButton-"] { min-height: 3rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    st.markdown(
        """
        <div class="jc-header">
          <div class="jc-brand">
            <div class="jc-mark">JC</div>
            <div><strong>Jesus Calls</strong><span>Staff Engagement Survey</span></div>
          </div>
          <div class="jc-secure"><span class="jc-secure-dot"></span>Internal staff survey</div>
        </div>
        <section class="jc-intro">
          <div class="jc-eyebrow">JC Facets</div>
          <h1>Staff &amp; Family Enrollment Survey</h1>
          <p>This survey helps us understand staff and family involvement across JC facets. Please provide accurate enrollment and donor-code details.</p>
          <div class="jc-chips">
            <span class="jc-chip required">* All applicable fields are mandatory</span>
            <span class="jc-chip">◷ Takes about 3–5 minutes</span>
          </div>
        </section>
        <div class="survey-journey" aria-label="Survey sections">
          <div class="journey-item"><span class="journey-number">1</span><span>Category</span></div>
          <div class="journey-item"><span class="journey-number">2</span><span>Staff details</span></div>
          <div class="journey-item"><span class="journey-number">3</span><span>Self enrollment</span></div>
          <div class="journey-item"><span class="journey-number">4</span><span>Family</span></div>
          <div class="journey-item"><span class="journey-number">5</span><span>Confirm</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_heading(step: int, title: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="section-heading">
          <div class="section-step">{step}</div>
          <div><h3>{html.escape(title)}</h3><p>{html.escape(description)}</p></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def safe(value: Any) -> str:
    text = "—" if value in (None, "") else str(value)
    return html.escape(text)


def review_card(title: str, rows: list[tuple[str, Any]]) -> None:
    row_html = "".join(
        f'<div class="review-row"><span>{html.escape(label)}</span><strong>{safe(value)}</strong></div>'
        for label, value in rows
    )
    st.markdown(
        f'<div class="review-card"><h4>{html.escape(title)}</h4>{row_html}</div>',
        unsafe_allow_html=True,
    )


def get_apps_script_url() -> str:
    try:
        return str(st.secrets.get("APPS_SCRIPT_URL", "")).strip()
    except (FileNotFoundError, KeyError):
        return ""


def submit_to_sheet(payload: dict[str, Any]) -> tuple[bool, str]:
    endpoint = get_apps_script_url()
    if not endpoint.startswith("https://script.google.com/macros/s/") or not endpoint.endswith("/exec"):
        return False, "The submission service is not configured. Please contact the survey coordinator."

    try:
        response = requests.post(
            endpoint,
            data=json.dumps(payload),
            headers={"Content-Type": "text/plain;charset=utf-8"},
            timeout=25,
        )
        response.raise_for_status()
        result = response.json()
        if result.get("ok") is not True:
            return False, "The submission service rejected the response. Please contact the survey coordinator."

        for _ in range(5):
            time.sleep(0.65)
            status = requests.get(
                endpoint,
                params={"action": "status", "submissionId": payload["submissionId"]},
                timeout=15,
            )
            status.raise_for_status()
            status_data = status.json()
            if status_data.get("ok") is True and status_data.get("saved") is True:
                return True, "Response saved successfully."

        return False, "Your response could not be confirmed. Please try again."
    except (requests.RequestException, ValueError):
        return False, "Your response could not be submitted. Check your connection and try again."


def build_response(family_count: int) -> dict[str, Any]:
    family_members = []
    if st.session_state.get("family_enrolled") == "Yes":
        for index in range(family_count):
            family_members.append(
                {
                    "name": st.session_state.get(f"family_{index}_name", "").strip(),
                    "relationship": st.session_state.get(f"family_{index}_relationship", ""),
                    "facets": st.session_state.get(f"family_{index}_facets", "").strip(),
                    "donorCode": st.session_state.get(f"family_{index}_donor_code", "").strip(),
                }
            )

    self_enrolled = st.session_state.get("self_enrolled")
    return {
        "submittedAt": datetime.now(INDIA_TIMEZONE).isoformat(timespec="seconds"),
        "submissionId": f"JC-{datetime.now(INDIA_TIMEZONE):%Y%m%d%H%M%S}-{uuid.uuid4().hex[:6].upper()}",
        "spreadsheetId": SPREADSHEET_ID,
        "staffCategory": st.session_state.get("staff_category", ""),
        "staffName": st.session_state.get("staff_name", "").strip(),
        "staffId": st.session_state.get("staff_id", "").strip(),
        "department": st.session_state.get("department", "").strip(),
        "division": st.session_state.get("division", "").strip(),
        "designation": st.session_state.get("designation", "").strip(),
        "selfEnrolled": self_enrolled,
        "selfFacets": st.session_state.get("self_facets", "").strip() if self_enrolled == "Yes" else "Not enrolled",
        "selfDonorCode": st.session_state.get("self_donor_code", "").strip() if self_enrolled == "Yes" else "Not applicable",
        "familyEnrolled": st.session_state.get("family_enrolled", ""),
        "familyMembers": family_members,
    }


def validate_response(family_count: int) -> list[str]:
    required = [
        ("Staff category", st.session_state.get("staff_category")),
        ("Staff name", st.session_state.get("staff_name", "").strip()),
        ("Staff ID", st.session_state.get("staff_id", "").strip()),
        ("Designation", st.session_state.get("designation", "").strip()),
        ("Department", st.session_state.get("department", "").strip()),
        ("Division", st.session_state.get("division", "").strip()),
        ("Self enrollment", st.session_state.get("self_enrolled")),
        ("Family enrollment", st.session_state.get("family_enrolled")),
    ]
    errors = [f"{label} is required." for label, value in required if not value]

    if st.session_state.get("self_enrolled") == "Yes":
        if not st.session_state.get("self_facets", "").strip():
            errors.append("Please enter the facet/s in which you are enrolled.")
        if not st.session_state.get("self_donor_code", "").strip():
            errors.append("Your donor code is required.")

    if st.session_state.get("family_enrolled") == "Yes":
        for index in range(family_count):
            number = index + 1
            checks = [
                ("name", st.session_state.get(f"family_{index}_name", "").strip()),
                ("relationship", st.session_state.get(f"family_{index}_relationship")),
                ("facet/s", st.session_state.get(f"family_{index}_facets", "").strip()),
                ("donor code", st.session_state.get(f"family_{index}_donor_code", "").strip()),
            ]
            for label, value in checks:
                if not value:
                    errors.append(f"Family member {number}: {label} is required.")

    if not st.session_state.get("declaration", False):
        errors.append("Please confirm the declaration before reviewing your response.")
    return errors


def completion_percentage(family_count: int) -> int:
    checks: list[bool] = [
        bool(st.session_state.get("staff_category")),
        bool(st.session_state.get("staff_name", "").strip()),
        bool(st.session_state.get("staff_id", "").strip()),
        bool(st.session_state.get("designation", "").strip()),
        bool(st.session_state.get("department", "").strip()),
        bool(st.session_state.get("division", "").strip()),
        bool(st.session_state.get("self_enrolled")),
        bool(st.session_state.get("family_enrolled")),
        bool(st.session_state.get("declaration", False)),
    ]
    if st.session_state.get("self_enrolled") == "Yes":
        checks.extend(
            [
                bool(st.session_state.get("self_facets", "").strip()),
                bool(st.session_state.get("self_donor_code", "").strip()),
            ]
        )
    if st.session_state.get("family_enrolled") == "Yes":
        for index in range(family_count):
            checks.extend(
                [
                    bool(st.session_state.get(f"family_{index}_name", "").strip()),
                    bool(st.session_state.get(f"family_{index}_relationship")),
                    bool(st.session_state.get(f"family_{index}_facets", "").strip()),
                    bool(st.session_state.get(f"family_{index}_donor_code", "").strip()),
                ]
            )
    return round(sum(checks) / len(checks) * 100) if checks else 0


def reset_survey() -> None:
    preserved = {"_submitted"}
    for key in list(st.session_state.keys()):
        if key not in preserved:
            del st.session_state[key]
    st.session_state["_submitted"] = False
    st.session_state["_show_review"] = False


inject_styles()
render_header()

st.session_state.setdefault("_submitted", False)
st.session_state.setdefault("_show_review", False)
st.session_state.setdefault("_pending_response", None)

if st.session_state["_submitted"]:
    st.markdown(
        """
        <div class="success-card">
          <div class="success-mark">✓</div>
          <h2>Response submitted</h2>
          <p>Thank you. Your staff and family enrollment details have been recorded successfully.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, center, _ = st.columns([1, 1.25, 1])
    with center:
        st.button("Submit another response", type="primary", use_container_width=True, on_click=reset_survey)
    st.stop()


main_column, help_column = st.columns([3.15, 1], gap="large")

with main_column:
    with st.container(border=True):
        section_heading(1, "Staff category", "Choose the category that applies to you.")
        st.radio(
            "Staff category *",
            ["HQ Department Staff", "Field Staff"],
            index=None,
            horizontal=True,
            key="staff_category",
            label_visibility="collapsed",
        )

    with st.container(border=True):
        section_heading(2, "Staff details", "Enter your official employment information.")
        st.text_input("Staff name *", placeholder="Enter your full name", key="staff_name")
        row_one, row_two = st.columns(2)
        with row_one:
            st.text_input("Staff ID *", placeholder="Example: JC01234", key="staff_id")
            department_placeholder = (
                "Enter Prayer Tower / department"
                if st.session_state.get("staff_category") == "Field Staff"
                else "Enter department"
            )
            st.text_input("Department *", placeholder=department_placeholder, key="department")
        with row_two:
            st.text_input("Designation *", placeholder="Enter designation", key="designation")
            st.text_input("Division *", placeholder="Enter division", key="division")

    with st.container(border=True):
        section_heading(3, "Self enrollment", "Tell us whether you are personally enrolled in a JC facet.")
        st.radio(
            "Are you enrolled in any JC facet? *",
            ["Yes", "No"],
            index=None,
            horizontal=True,
            key="self_enrolled",
        )
        if st.session_state.get("self_enrolled") == "Yes":
            st.info("Enter every facet name, separated by commas if you are enrolled in more than one.", icon="ℹ️")
            st.text_area(
                "Which facet/s? *",
                placeholder="Example: Family Blessing Plan, Young Partners Plan",
                key="self_facets",
                height=90,
            )
            st.text_input("Your donor code *", placeholder="Enter donor code", key="self_donor_code")

    with st.container(border=True):
        section_heading(4, "Family enrollment", "Add each enrolled family member with their facets and donor code.")
        st.radio(
            "Is any family member enrolled in a JC facet? *",
            ["Yes", "No"],
            index=None,
            horizontal=True,
            key="family_enrolled",
        )
        family_count = 0
        if st.session_state.get("family_enrolled") == "Yes":
            family_count = int(
                st.number_input(
                    "Number of enrolled family members *",
                    min_value=1,
                    max_value=10,
                    value=1,
                    step=1,
                    key="family_count",
                )
            )
            for index in range(family_count):
                with st.expander(f"Family member {index + 1}", expanded=index == 0):
                    family_left, family_right = st.columns(2)
                    with family_left:
                        st.text_input(
                            "Family member name *",
                            placeholder="Enter full name",
                            key=f"family_{index}_name",
                        )
                        st.text_area(
                            "Which facet/s? *",
                            placeholder="Enter all facet names",
                            key=f"family_{index}_facets",
                            height=88,
                        )
                    with family_right:
                        st.selectbox(
                            "Relationship *",
                            RELATIONSHIPS,
                            index=None,
                            placeholder="Select relationship",
                            key=f"family_{index}_relationship",
                        )
                        st.text_input(
                            "Family member donor code *",
                            placeholder="Enter donor code",
                            key=f"family_{index}_donor_code",
                        )

    with st.container(border=True):
        section_heading(5, "Declaration", "Confirm the information before reviewing your response.")
        st.checkbox(
            "I confirm that the staff, facet, family-member and donor-code details entered above are correct. *",
            key="declaration",
        )

        clear_column, review_column = st.columns([1, 1.6])
        with clear_column:
            st.button("Clear form", use_container_width=True, on_click=reset_survey)
        with review_column:
            review_clicked = st.button("Review response →", type="primary", use_container_width=True)

        if review_clicked:
            validation_errors = validate_response(family_count)
            if validation_errors:
                st.session_state["_show_review"] = False
                st.error("Please complete the following mandatory information:")
                st.markdown("\n".join(f"- {error}" for error in validation_errors))
            else:
                st.session_state["_pending_response"] = build_response(family_count)
                st.session_state["_show_review"] = True

    if st.session_state.get("_show_review") and st.session_state.get("_pending_response"):
        data = st.session_state["_pending_response"]
        st.markdown("### Review your response")
        st.caption("Please check every detail before submitting.")
        review_card(
            "Staff details",
            [
                ("Staff category", data["staffCategory"]),
                ("Staff name", data["staffName"]),
                ("Staff ID", data["staffId"]),
                ("Department", data["department"]),
                ("Division", data["division"]),
                ("Designation", data["designation"]),
            ],
        )
        review_card(
            "Self enrollment",
            [
                ("Enrolled", data["selfEnrolled"]),
                ("Facet/s", data["selfFacets"]),
                ("Donor code", data["selfDonorCode"]),
            ],
        )
        family_rows: list[tuple[str, Any]] = [("Family enrolled", data["familyEnrolled"])]
        for index, member in enumerate(data["familyMembers"], start=1):
            family_rows.extend(
                [
                    (f"Member {index}", member["name"]),
                    ("Relationship", member["relationship"]),
                    ("Facet/s", member["facets"]),
                    ("Donor code", member["donorCode"]),
                ]
            )
        review_card("Family enrollment", family_rows)

        back_column, submit_column = st.columns([1, 1.6])
        with back_column:
            if st.button("← Back to edit", use_container_width=True):
                st.session_state["_show_review"] = False
                st.rerun()
        with submit_column:
            if st.button("Submit response", type="primary", use_container_width=True):
                with st.spinner("Submitting your response securely…"):
                    success, message = submit_to_sheet(data)
                if success:
                    st.session_state["_submitted"] = True
                    st.session_state["_show_review"] = False
                    st.rerun()
                else:
                    st.error(message)

with help_column:
    percentage = completion_percentage(family_count)
    with st.container(border=True):
        st.markdown("#### Completion")
        st.progress(percentage / 100, text=f"{percentage}% complete")

    st.markdown(
        """
        <div class="side-card">
          <h4>Before you begin</h4>
          <ul>
            <li>Keep your staff ID and work details ready.</li>
            <li>Confirm the exact name of each JC facet.</li>
            <li>Collect the donor code of every enrolled family member.</li>
          </ul>
        </div>
        <div class="side-card privacy-card">
          <div class="privacy-icon">✓</div>
          <h4>Your information is protected</h4>
          <p>Your details are used only for internal staff-enrollment analysis and planning.</p>
        </div>
        <div class="side-card">
          <h4>Need help?</h4>
          <p>If you are unsure of a facet name or donor code, confirm it with your department coordinator before submitting.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
