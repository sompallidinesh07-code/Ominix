import time
import streamlit as st
from chat_ui import render_copy_button


def stream_response(answer, delay=0.008):
    placeholder = st.empty()
    text = ""

    for ch in answer:
        text += ch
        placeholder.markdown(f'<div class="omnix-assistant-wrapper">{text} ▌</div>', unsafe_allow_html=True)
        time.sleep(delay)

    placeholder.markdown(f'<div class="omnix-assistant-wrapper">{text}</div>', unsafe_allow_html=True)
    render_copy_button(text, key="copy_streamed_answer")
    return text