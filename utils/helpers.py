import streamlit as st

def card(label: str, value: str, note: str = "") -> None:
    st.markdown(f'''<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>''',unsafe_allow_html=True)

def require_material(text: str) -> bool:
    if text.strip(): return True
    st.info("Upload and process a PDF first."); return False
