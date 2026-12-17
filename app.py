"""AutoGuide: a Streamlit chat app for a car-industry Gemini chatbot."""

import base64
import os
from pathlib import Path

import streamlit as st

from chatbot import ChatError, create_client, get_reply

st.set_page_config(page_title="AutoGuide | Your car expert", page_icon="🚘", layout="centered")
st.html(Path(__file__).with_name("styles.css"))

BOT_AVATAR = ":material/directions_car:"
USER_AVATAR = ":material/person:"

# (icon, title, question sent to the chatbot)
SUGGESTIONS = [
    (":material/sell:", "Buy smart", "What should I check before buying a used car?"),
    (":material/electric_car:", "Hybrid or electric?", "Should I choose a hybrid or an electric car?"),
    (":material/build:", "Fix a problem", "My car shakes when I brake. What could cause it?"),
    (":material/local_gas_station:", "Save fuel", "How can I improve my car's fuel economy?"),
]

CAR_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 110" fill="none" stroke="#e8ecf4" '
    'stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M46 80H14c-3 0-5-2-5-5V62c0-6 4-10 10-11l44-7 40-25c6-4 12-5 19-5h62c10 0 18 3 25 9l29 25 '
    '52 9c10 2 17 8 18 17l1 8c0 3-2 5-5 5h-22M84 80h160M66 45h172M160 15v30"/>'
    '<circle cx="65" cy="82" r="18"/><circle cx="263" cy="82" r="18"/>'
    '<path stroke="#ff5a36" d="M65 82h.1M263 82h.1" stroke-width="10"/>'
    '<path stroke="#ff5a36" stroke-width="2" d="M2 105h316"/></svg>'
)
# Embedded as an image because st.html removes inline SVG.
CAR_ART = f'<img alt="" src="data:image/svg+xml;base64,{base64.b64encode(CAR_SVG.encode()).decode()}">'


def load_api_key():
    """Read the key from Streamlit secrets, or from an environment variable."""
    try:
        return st.secrets["GIMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return os.getenv("GIMINI_API_KEY", "")


@st.cache_resource
def get_client(api_key):
    return create_client(api_key)


def queue_question(question):
    st.session_state.pending = question


def new_chat():
    st.session_state.messages = []
    st.session_state.pop("pending", None)


def transcript():
    names = {"user": "You", "assistant": "AutoGuide"}
    return "\n\n".join(f"**{names[m['role']]}:** {m['content']}" for m in st.session_state.messages)


st.session_state.setdefault("messages", [])

try:
    client = get_client(load_api_key())
except ChatError as err:
    st.error(str(err), icon=":material/key_off:")
    st.info("On Streamlit Cloud: app menu → Settings → Secrets, then add GIMINI_API_KEY.")
    st.stop()

typed = st.chat_input("Ask anything about cars...", max_chars=4000)
prompt = (typed or st.session_state.pop("pending", "")).strip()

if not st.session_state.messages and not prompt:
    # Welcome screen
    st.html(f"""
    <div class="hero">
      <div class="badge">CAR INDUSTRY ASSISTANT</div>
      <h1>Auto<span>Guide</span></h1>
      <p>Straight answers on buying, owning and understanding cars.</p>
      {CAR_ART}
    </div>
    """)
    with st.container(key="suggestions"):
        columns = st.columns(2)
        for i, (icon, title, question) in enumerate(SUGGESTIONS):
            columns[i % 2].button(
                f"**{title}**  \n{question}",
                key=f"suggestion_{i}",
                icon=icon,
                width="stretch",
                on_click=queue_question,
                args=(question,),
            )
else:
    st.html('<div class="topbar">Auto<span>Guide</span></div>')

for message in st.session_state.messages:
    avatar = BOT_AVATAR if message["role"] == "assistant" else USER_AVATAR
    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

if prompt:
    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(prompt)
    with st.chat_message("assistant", avatar=BOT_AVATAR):
        try:
            with st.spinner("Checking under the hood..."):
                reply = get_reply(client, st.session_state.messages, prompt)
        except ChatError as err:
            st.error(f"{err} Your earlier chat is safe; send your question again.", icon=":material/error:")
        else:
            st.markdown(reply)
            # Save both turns only after success, so history stays consistent.
            st.session_state.messages += [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": reply},
            ]

# Drawn last so that "Download chat" includes the newest answer.
with st.sidebar:
    st.html('<div class="brand">Auto<span>Guide</span></div>')
    st.button("New chat", icon=":material/add:", type="primary", width="stretch", on_click=new_chat)
    st.download_button(
        "Download chat",
        data=transcript(),
        file_name="autoguide-chat.md",
        icon=":material/download:",
        width="stretch",
        disabled=not st.session_state.messages,
        on_click="ignore",
    )
    st.markdown(
        """
##### What I can help with
- :material/sell: Buying and selling
- :material/build: Maintenance and faults
- :material/electric_car: Hybrids and EVs
- :material/payments: Running costs and finance
- :material/factory: Brands and industry
"""
    )
    st.caption(
        "AutoGuide is AI and can make mistakes. Prices and recalls may be out of date. "
        "For safety problems, see a qualified mechanic. Don't share personal information."
    )
