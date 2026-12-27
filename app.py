"""Entry point of the web app: streamlit run app.py"""

import streamlit as st

from config import PAGE_CONFIG
from src.ui import render_app

st.set_page_config(**PAGE_CONFIG)

render_app()
