"""AutoGuide: a Streamlit chat app for a car-industry Gemini chatbot."""

import base64
import os

import streamlit as st

from chatbot import ChatError, create_client, get_reply

st.set_page_config(page_title="AutoGuide | Your car expert", page_icon="🚘", layout="centered")

# Visual styling is kept in this file so the app never depends on a separate stylesheet.
STYLES = """
<style>
/* Colours and fonts also live in .streamlit/config.toml */
[data-testid="stMainBlockContainer"] { max-width: 820px; padding-top: 4rem; }
[data-testid="stAppViewContainer"] {
  background: radial-gradient(900px 420px at 50% -80px, rgba(255, 90, 54, .16), transparent 70%);
}

.hero { text-align: center; padding: .5rem 0 .25rem; }
.hero .badge {
  display: inline-block; font-size: .7rem; font-weight: 600; letter-spacing: .18em;
  color: #ff8a6b; border: 1px solid rgba(255, 90, 54, .4); border-radius: 99px; padding: .3rem .9rem;
}
.hero h1 { font-size: clamp(2.6rem, 9vw, 4rem); letter-spacing: -.03em; margin: .5rem 0 0; padding: 0; }
.hero h1 span, .topbar span, .brand span { color: #ff5a36; }
.hero p { color: #9aa4b5; font-size: 1.05rem; margin: .25rem 0 0; }
.hero img { width: min(340px, 85%); margin: 1rem auto 0; display: block; }

.topbar, .brand { font-weight: 700; letter-spacing: -.02em; }
.topbar { font-size: 1.5rem; border-bottom: 1px solid #252b36; padding-bottom: .7rem; }
.brand { font-size: 1.7rem; }

.st-key-suggestions button {
  height: 100%; min-height: 6rem; justify-content: flex-start; text-align: left;
  padding: 1rem 1.1rem; background: #151a23; border: 1px solid #252b36;
  transition: border-color .15s, transform .15s;
}
.st-key-suggestions button:hover { border-color: #ff5a36; transform: translateY(-2px); }
.st-key-suggestions button > div { justify-content: flex-start; }
.st-key-suggestions button p { font-size: .9rem; color: #9aa4b5; }
.st-key-suggestions button strong { font-size: 1rem; color: #e8ecf4; }

[data-testid="stChatMessage"] { padding: 1rem 1.1rem; border-radius: 14px; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]),
[data-testid="stChatMessage"]:has([aria-label="Chat message from assistant"]) {
  background: #151a23; border: 1px solid #252b36;
}

@media (prefers-reduced-motion: reduce) { .st-key-suggestions button { transition: none; transform: none !important; } }

[data-testid="stSidebar"] ul { list-style: none; padding-left: 0; }
[data-testid="stSidebar"] li { margin-left: 0; padding-left: 0; }

/* Phones: keep the title and all starter questions on one screen */
@media (max-width: 640px) {
  .hero img { display: none; }
  .hero h1 { margin-top: .25rem; }
  .st-key-suggestions button { min-height: 4.75rem; padding: .65rem .9rem; }
}
</style>
"""
st.html(STYLES)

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
