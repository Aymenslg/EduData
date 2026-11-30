"""Thin Streamlit entry point. The UI implementation lives in front/."""
import streamlit as st
from front.home import render_home

st.set_page_config(page_title="EduData Intelligence", page_icon="🎓", layout="wide")
render_home()
