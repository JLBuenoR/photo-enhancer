import streamlit as st

from config import PAGE_CONFIG
from src.ui import render_app

st.set_page_config(**PAGE_CONFIG)

render_app()
