import streamlit as st
import ollama
import base64
import traceback
from typing import Any

st.set_page_config(page_title="Mental Health Chatbot", layout="centered")

def get_base64(path: str):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except FileNotFoundError:
        return None
    except Exception:
        return None

bin_str = get_base64("img2.jpg")  

if bin_str:
    st.markdown(
        f"""
        <style>
        /* Apply dark overlay + background image */
        section[data-testid="stAppViewContainer"], .stApp {{
            background-image:
                linear-gradient(rgba(6,10,15,0.66), rgba(6,10,15,0.66)),
                url("data:image/png;base64,{bin_str}");
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            min-height: 100vh;
        }}

        .app-container {{
            display: flex;
            justify-content: center;
            padding-top: 2rem;
            padding-bottom: 2rem;
        }}

        /* Conversation card: semi-opaque box so text stands out */
        .chat-card {{
            background: rgba(255,255,255,0.03);
            backdrop-filter: blur(6px);
            border-radius: 14px;
            padding: 18px;
            max-width: 980px;
            width: 95%;
            box-shadow: 0 6px 30px rgba(0,0,0,0.55);
            color: #ffffff;
        }}

        /* Force text to be solid white and full opacity */
        .chat-card h1, .chat-card h2, .chat-card h3, .chat-card p,
        .chat-card li, .chat-card span, .chat-card div, label,
        .stMarkdown, .stTextInput label, .stButton>button, .stTextInput>div>div>input {{
            color: #ffffff !important;
            opacity: 1 !important;
            text-shadow: 0 1px 2px rgba(0,0,0,0.6);
        }}

        /* Message bubbles */
        .user-msg {{
            background: rgba(255,255,255,0.06);
            padding: 10px 12px;
            border-radius: 10px;
            margin: 6px 0;
            color: #fff;
        }}
        .ai-msg {{
            background: rgba(0,0,0,0.35);
            padding: 10px 12px;
            border-radius: 10px;
            margin: 6px 0;
            color: #fff;
        }}

        /* Buttons: solid color for visibility */
        .stButton>button {{
            background-color: #1e88e5 !important; /* bright blue */
            color: #ffffff !important;
            border: none !important;
            opacity: 1 !important;
            padding: 8px 12px !important;
            border-radius: 8px !important;
        }}

        /* Input box: dark solid background and white text */
        .stTextInput>div>div>input {{
            background: rgba(0,0,0,0.6) !important;
            color: #ffffff !important;
            opacity: 1 !important;
            border-radius: 8px !important;
            padding: 8px !important;
        }}

        /* Make placeholder visible */
        ::placeholder {{
            color: rgba(255,255,255,0.7) !important;
            opacity: 1 !important;
        }}

        /* Slightly style headers in the chat card */
        .chat-card .stAlert, .chat-card .stWarning {{
            color: #fff !important;
        }}

        /* Hide Streamlit footer */
        footer {{
            visibility: hidden;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
else:
    # Fallback styling when no image exists
    st.markdown(
        """
        <style>
        section[data-testid="stAppViewContainer"], .stApp {
            background: linear-gradient(180deg, #071326 0%, #0b2230 100%);
            min-height: 100vh;
        }
        .app-container { display:flex; justify-content:center; padding-top:2rem; padding-bottom:2rem; }
        .chat-card { background: rgba(255,255,255,0.03); backdrop-filter: blur(6px); border-radius:14px; padding:18px; max-width:980px; width:95%; box-shadow:0 6px 30px rgba(0,0,0,0.45); color:#fff; }
        .user-msg { background: rgba(255,255,255,0.06); padding:10px 12px; border-radius:10px; margin:6px 0; color:#fff; }
        .ai-msg { background: rgba(0,0,0,0.35); padding:10px 12px; border-radius:10px; margin:6px 0; color:#fff; }
        .stButton>button { background-color: #1e88e5 !important; color: #fff !important; border: none !important; padding:8px 12px !important; border-radius:8px !important; }
        .stTextInput>div>div>input { background: rgba(0,0,0,0.6) !important; color: #fff !important; padding:8px !important; border-radius:8px !important; }
        ::placeholder { color: rgba(255,255,255,0.7) !important; opacity:1 !important; }
        footer { visibility: hidden; }
        </style>
        """,
        unsafe_allow_html=True,
    )

def extract_assistant_text(resp: Any) -> str:
    try:
        if isinstance(resp, dict):
            msg = resp.get("message")
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                return msg["content"].strip()
            if isinstance(resp.get("content"), str):
                return resp["content"].strip()
            choices = resp.get("choices")
            if isinstance(choices, (list, tuple)) and len(choices) > 0:
                choice = choices[0]
                if isinstance(choice, dict):
                    cmsg = choice.get("message")
                    if isinstance(cmsg, dict) and isinstance(cmsg.get("content"), str):
                        return cmsg["content"].strip()
                    if isinstance(choice.get("text"), str):
                        return choice["text"].strip()
                    if isinstance(choice.get("content"), str):
                        return choice["content"].strip()
        if hasattr(resp, "message"):
            msg = getattr(resp, "message")
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                return msg["content"].strip()
            if hasattr(msg, "content"):
                c = getattr(msg, "content")
                if isinstance(c, str):
                    return c.strip()
        for attr in ("content", "text"):
            if hasattr(resp, attr):
                val = getattr(resp, attr)
                if isinstance(val, str):
                    return val.strip()
        if hasattr(resp, "choices"):
            try:
                choices = getattr(resp, "choices")
                first = list(choices)[0]
                if hasattr(first, "message") and hasattr(first.message, "content"):
                    c = getattr(first.message, "content")
                    if isinstance(c, str):
                        return c.strip()
                if hasattr(first, "text") and isinstance(getattr(first, "text"), str):
                    return getattr(first, "text").strip()
            except Exception:
                pass
        if isinstance(resp, str):
            return resp.strip()
    except Exception:
        return "[Error extracting assistant text]"
    return "[No assistant content found]"

def safe_ollama_chat(messages):
    try:
        resp = ollama.chat(model="llama3.1:8b", messages=messages)
        text = extract_assistant_text(resp)
        return text
    except Exception:
        st.error("Model call failed; check terminal for details.")
        st.text(traceback.format_exc())
        return "Sorry — I'm having trouble right now. Please try again in a moment."

st.session_state.setdefault("conversation_history", [])
st.session_state.setdefault("last_user_message", "")

def append_user(text: str):
    st.session_state["conversation_history"].append({"role": "user", "content": text})

def append_assistant(text: str):
    st.session_state["conversation_history"].append({"role": "assistant", "content": text})

def generate_response(user_input: str):
    append_user(user_input)
    ai_text = safe_ollama_chat(st.session_state["conversation_history"])
    append_assistant(ai_text)
    return ai_text

def generate_affirmation():
    append_user("Please give me a positive affirmation.")
    ai_text = safe_ollama_chat([{"role":"user","content":"Provide a positive affirmation to encourage someone who is feeling stressed or overwhelmed."}])
    append_assistant(ai_text)
    return ai_text

def generate_meditation_guide():
    append_user("Please give me a guided meditation.")
    ai_text = safe_ollama_chat([{"role":"user","content":"Provide a 5-minute guided meditation script to help someone relax and reduce stress."}])
    append_assistant(ai_text)
    return ai_text

st.title("💬 MindCare AI")
st.warning("I am not a substitute for professional medical care. If you are in crisis, contact emergency services or a crisis hotline immediately.")

st.markdown('<div class="app-container"><div class="chat-card">', unsafe_allow_html=True)

for msg in st.session_state["conversation_history"]:
    if msg["role"] == "user":
        st.markdown(f'<div class="user-msg"><strong>You:</strong> {msg["content"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="ai-msg"><strong>AI:</strong> {msg["content"]}</div>', unsafe_allow_html=True)

st.text_input("How can I help you today?", key="user_input")

def send_callback():
    user_text = st.session_state.get("user_input", "").strip()
    if not user_text:
        return
    if user_text == st.session_state.get("last_user_message", ""):
        return
    generate_response(user_text)
    st.session_state["last_user_message"] = user_text
    st.session_state["user_input"] = ""

st.button("Send", on_click=send_callback)
st.button("🌟 Give me a positive Affirmation", on_click=generate_affirmation)
st.button("🧘 Give me a guided meditation", on_click=generate_meditation_guide)

st.markdown('</div></div>', unsafe_allow_html=True)
