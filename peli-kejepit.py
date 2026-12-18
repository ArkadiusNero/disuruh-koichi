from pathlib import Path
from openai import OpenAI
import streamlit as st

# 1. Konfigurasi Halaman
st.set_page_config(
    page_title="Local AI Studio",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Memuat Custom CSS dari file terpisah (style.css)
css_path = Path(__file__).parent / "style.css"
with open(css_path, "r", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# 3. Fungsi Cek Koneksi & Ambil Daftar Model Lokal
def fetch_local_models(base_url: str):
    try:
        temp_client = OpenAI(base_url=base_url, api_key="local-key", timeout=2.0)
        models = temp_client.models.list()
        model_names = [m.id for m in models.data]
        return model_names, True
    except Exception:
        return [], False


# 4. Sidebar Pengaturan Endpoint & Model
with st.sidebar:
    st.title("⚙️ Pengaturan AI")

    provider = st.selectbox(
        "Preset Server Lokal",
        ["Ollama (Default)", "LM Studio", "Custom Endpoint"],
    )

    default_urls = {
        "Ollama (Default)": "http://localhost:11434/v1",
        "LM Studio": "http://localhost:1234/v1",
        "Custom Endpoint": "http://localhost:8080/v1",
    }

    base_url = st.text_input("Base URL Endpoint", value=default_urls[provider])

    # Cek status server dan daftar model yang tersedia
    available_models, is_online = fetch_local_models(base_url)

    if is_online:
        st.markdown(
            '<span class="status-online">● Server Terhubung</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<span class="status-offline">● Server Offline</span>',
            unsafe_allow_html=True,
        )

    st.write("")

    # Pilihan Model (otomatis dropdown jika terdeteksi, atau input manual jika offline)
    if available_models:
        selected_model = st.selectbox("Pilih Model AI", available_models)
    else:
        selected_model = st.text_input("Nama Model", value="llama3.1:8b")

    st.divider()

    # Pengaturan Parameter AI
    temperature = st.slider(
        "Kreativitas (Temperature)",
        min_value=0.0,
        max_value=1.0,
        value=0.7,
        step=0.1,
        help="Nilai rendah lebih fokus & faktual, nilai tinggi lebih kreatif.",
    )

    system_prompt = st.text_area(
        "System Prompt (Peran AI)",
        value="Kamu adalah asisten AI lokal yang membantu, cerdas, dan menjawab dengan bahasa Indonesia yang jelas.",
        height=100,
    )

    st.divider()

    if st.button("🗑️ Hapus Riwayat Obrolan", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# 5. Inisialisasi State Percakapan
if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# 6. Header UI Utama
st.markdown(
    f"""
<div class="custom-header">
    <div>
        <h2>🤖 Local AI Chatbox</h2>
        <p>Model aktif: <b>{selected_model}</b> &nbsp;|&nbsp; Endpoint: <code>{base_url}</code></p>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# 7. Tampilan Awal (Empty State) & Tombol Prompt Cepat
if len(st.session_state.messages) == 0:
    st.info(
        "👋 Halo! Mulai percakapan dengan mengetik pesan di bawah atau pilih salah satu topik cepat berikut:"
    )
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button(
            "💡 Jelaskan cara kerja REST API", use_container_width=True
        ):
            st.session_state.pending_prompt = (
                "Jelaskan cara kerja REST API secara singkat dengan analogi sehari-hari."
            )
            st.rerun()
    with col2:
        if st.button(
            "🐍 Buat fungsi Python sederhana", use_container_width=True
        ):
            st.session_state.pending_prompt = (
                "Buatkan contoh fungsi Python untuk membaca dan memfilter data JSON."
            )
            st.rerun()
    with col3:
        if st.button("📝 Bantu susun jadwal belajar", use_container_width=True):
            st.session_state.pending_prompt = (
                "Buatkan rencana belajar Python selama 7 hari untuk pemula."
            )
            st.rerun()

# 8. Menampilkan Riwayat Obrolan
for msg in st.session_state.messages:
    avatar = "🧑‍💻" if msg["role"] == "user" else "🤖"
    marker = "marker-user" if msg["role"] == "user" else "marker-ai"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(f'<span class="{marker}"></span>', unsafe_allow_html=True)
        st.markdown(msg["content"])

# 9. Menangani Input (baik dari kotak ketik maupun tombol cepat)
user_input = st.chat_input("Ketik pesan untuk Local AI...")
prompt = user_input or st.session_state.pending_prompt

if prompt:
    st.session_state.pending_prompt = None

    # Tampilkan dan simpan pesan pengguna
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown('<span class="marker-user"></span>', unsafe_allow_html=True)
        st.markdown(prompt)

    # Siapkan pesan lengkap dengan System Prompt di urutan pertama
    api_messages = [
        {"role": "system", "content": system_prompt}
    ] + st.session_state.messages

    # Kirim ke endpoint lokal dengan efek streaming
    with st.chat_message("assistant", avatar="🤖"):
        st.markdown('<span class="marker-ai"></span>', unsafe_allow_html=True)
        try:
            client = OpenAI(base_url=base_url, api_key="local-key")
            # ... lanjutkan isi try/except sama persis seperti sebelumnya

            def generate_stream():
                stream = client.chat.completions.create(
                    model=selected_model,
                    messages=api_messages,
                    temperature=temperature,
                    stream=True,
                )
                for chunk in stream:
                    content = chunk.choices[0].delta.content
                    if content:
                        yield content

            full_reply = st.write_stream(generate_stream())
            st.session_state.messages.append(
                {"role": "assistant", "content": full_reply}
            )

        except Exception as e:
            st.error(
                f"Gagal terhubung ke endpoint `{base_url}`. Pastikan aplikasi Local AI (seperti Ollama) sudah berjalan.\n\nDetail error: `{e}`"
            )
