import streamlit as st
import sqlite3
from openai import OpenAI

# 1. Streamlit Secrets se OpenAI API Key uthana (Security ke liye)
# Yeh key hum cloud server par chupakar set karenge
try:
    api_key = st.secrets["OPENAI_API_KEY"]
except:
    api_key = "YOUR_LOCAL_KEY_IF_ANY"

client = OpenAI(api_key=api_key)

# 2. DATABASE BANANA: SQLite automatically file bana deta hai
conn = sqlite3.connect("my_diary.db", check_same_thread=False)
cursor = conn.cursor()

# SQL Table banana (Agar pehle se nahi bana hai)
cursor.execute('''
    CREATE TABLE IF NOT EXISTS SecretVault (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT,
        topic TEXT,
        information TEXT
    )
''')
conn.commit()

# 3. STREAMLIT WEB APP DISPLAY
st.set_page_config(page_title="My Secret GPT", page_icon="🔐")
st.title("🔐 Private AI Dashboard & Chatbot")

# --- TREND / DATA KAISE DETE HAIN (TRAINING SIDEBAR) ---
st.sidebar.header("🧠 Train Your AI (Add Data)")
category = st.sidebar.selectbox("Category", ["Family", "Personal", "Secret"])
topic = st.sidebar.text_input("Topic (e.g., Papa Phone, Locker PIN)")
information = st.sidebar.text_area("Detail / Secret Info")

if st.sidebar.button("Save & Teach AI"):
    if topic and information:
        # DATA KAISE DETE HAIN: SQL INSERT Command se data diary me save hota hai
        cursor.execute("INSERT INTO SecretVault (category, topic, information) VALUES (?, ?, ?)", 
                       (category, topic, information))
        conn.commit()
        st.sidebar.success(f"AI trained successfully on: {topic}")
    else:
        st.sidebar.error("Sabh fields bhariye!")

# --- CHAT INTERFACE ---
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

user_query = st.chat_input("Apne personal data ke baare me puchiye...")

if user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.write(user_query)

    # 🔍 RAG IN ACTION (Database se secret nikalna)
    cursor.execute("SELECT topic, information FROM SecretVault")
    all_secrets = cursor.fetchall()
    
    # Saare data ko ek text context me badalna jo AI padh sake
    diary_context = ""
    for row in all_secrets:
        diary_context += f"Topic: {row[0]}, Secret Detail: {row[1]}\n"

    # ChatGPT ko instruction dena ki hamari diary padh kar jawab de
    system_prompt = f"""
    Aap ek personal private assistant hain. Aapko niche diye gaye DIARY DATA ke aadhar par hi user ke sawal ka jawab dena hai.
    Agar data me jawab na mile, toh saaf keh dein 'Mujhe is baare me nahi sikhaya gaya hai'. 
    Koi bhi jhoota jawab khud se mat banana.
    
    DIARY DATA:
    {diary_context}
    """

    with st.chat_message("assistant"):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_query}
                ]
            )
            ai_reply = response.choices.message.content
        except Exception as e:
            ai_reply = "API Key check karein ya data sahi se dalein."
        
        st.write(ai_reply)
        st.session_state.messages.append({"role": "assistant", "content": ai_reply})
      
