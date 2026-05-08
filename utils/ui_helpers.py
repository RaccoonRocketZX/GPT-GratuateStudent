from __future__ import annotations

from datetime import date, datetime
from html import escape
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st


_APP_CHROME_CSS = """
<style>
header,
header.stAppHeader,
[data-testid="stHeader"],
.stAppToolbar,
[data-testid="stToolbar"],
[data-testid="stDecoration"],
#MainMenu,
footer {
    display: none !important;
    visibility: hidden !important;
    height: 0 !important;
}

.block-container {
    padding-top: 1.5rem !important;
}

.flight-info-panel {
    display: grid;
    grid-template-columns: repeat(var(--info-panel-columns, 2), minmax(0, 1fr));
    gap: 0.85rem;
    margin-top: 0.5rem;
}

.flight-info-card {
    background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
    border: 1px solid #dbe7f3;
    border-radius: 14px;
    padding: 0.9rem 1rem;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);
}

.flight-info-label {
    color: #64748b;
    font-size: 0.82rem;
    margin-bottom: 0.35rem;
}

.flight-info-value {
    color: #0f172a;
    font-size: 1.05rem;
    font-weight: 600;
    line-height: 1.4;
    word-break: break-word;
}

@media (max-width: 768px) {
    .flight-info-panel {
        grid-template-columns: 1fr;
    }
}
</style>
"""


def apply_app_chrome() -> None:
    """Hide Streamlit chrome and inject shared app styles."""
    st.markdown(_APP_CHROME_CSS, unsafe_allow_html=True)


def render_info_panel(
    data: dict[str, Any],
    columns: int = 2,
    section_class: str = "flight-info-panel",
) -> None:
    """Render business fields as a compact card grid."""
    cols = max(1, columns)
    panel_style = f' style="--info-panel-columns: {cols};"'
    cards = []

    for label, value in data.items():
        cards.append(
            '<div class="flight-info-card">'
            f'<div class="flight-info-label">{escape(str(label))}</div>'
            f'<div class="flight-info-value">{escape(_format_value(value))}</div>'
            "</div>"
        )

    html = f'<div class="{escape(section_class)}"{panel_style}>{"".join(cards)}</div>'
    if hasattr(st, "html"):
        st.html(html)
    else:
        st.markdown(html, unsafe_allow_html=True)


def _format_value(value: Any) -> str:
    if value is None:
        return "--"
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or "--"
    if isinstance(value, (pd.Timestamp, datetime)):
        if pd.isna(value):
            return "--"
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if pd.isna(value):
        return "--"
    if isinstance(value, np.integer):
        return str(int(value))
    if isinstance(value, np.floating):
        return f"{float(value):.2f}".rstrip("0").rstrip(".")
    return str(value)
