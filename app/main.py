import os
import json
from typing import List, Dict, Any

import streamlit as st
import plotly.express as px

from modules.utils import load_env, get_project_paths
from modules.scraper import scrape_competitor_pages
from modules.ai import summarize_activity, generate_swot
from modules.analysis import build_timeline_dataframe, build_wordcloud_image, compute_top_word_frequencies, classify_planned_vs_shipped
from modules.storage import save_snapshot, load_latest_snapshot, diff_pages

load_env()

PROJECT_PATHS = get_project_paths()

st.set_page_config(page_title="AI Competitive Intelligence", page_icon="📊", layout="wide")

# Inject custom CSS
css_path = PROJECT_PATHS["assets"] / "styles.css"
if css_path.exists():
    st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)

st.title("AI-Powered Competitive Intelligence Tool")

with st.sidebar:
    st.header("Controls")
    input_mode = st.radio("Mode", ["Live", "Dummy (offline)"])
    depth = st.slider("Scrape depth per site", min_value=1, max_value=3, value=1)

    st.subheader("AI Settings")
    provider = st.selectbox("Provider", ["Heuristic only", "OpenAI", "Groq", "Ollama"], index=0)
    use_ai = provider != "Heuristic only"

    openai_model = groq_model = ollama_model = None
    ollama_host = None

    if provider == "OpenAI":
        api_key = st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
        if api_key:
            os.environ["OPENAI_API_KEY"] = api_key
        openai_model = st.text_input("OpenAI model", value=os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    elif provider == "Groq":
        groq_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")
        if groq_key:
            os.environ["GROQ_API_KEY"] = groq_key
        groq_model = st.text_input("Groq model", value=os.getenv("GROQ_MODEL", "llama3-8b-8192"))
    elif provider == "Ollama":
        ollama_model = st.text_input("Ollama model", value=os.getenv("OLLAMA_MODEL", "llama3.1:8b"))
        ollama_host = st.text_input("Ollama host", value=os.getenv("OLLAMA_HOST", "http://localhost:11434"))

    st.markdown("---")
    st.subheader("Tracking")
    track_changes = st.checkbox("Track changes locally (snapshots)")
    st.caption("Tip: Use Dummy mode and Heuristic provider for offline demos.")

st.subheader("Enter competitor URLs")
example_urls = [
    "https://slack.com/blog",
    "https://asana.com/guide/help/faq/release-notes",
    "https://notion.so/releases",
]
urls_text = st.text_area(
    "One per line",
    value="\n".join(example_urls),
    height=120,
)

run_btn = st.button("Analyze Competitors", type="primary")
save_btn = st.button("Save Snapshot", type="secondary")

@st.cache_data(show_spinner=False)
def load_dummy_data() -> Dict[str, Any]:
    dummy_path = PROJECT_PATHS["assets"] / "dummy" / "dummy_data.json"
    if dummy_path.exists():
        return json.loads(dummy_path.read_text(encoding="utf-8"))
    return {"pages": [], "summary": "", "swot": {"strengths": [], "weaknesses": [], "opportunities": [], "threats": []}}

session_pages: List[Dict[str, Any]] = st.session_state.get("pages", [])

if run_btn:
    user_urls = [u.strip() for u in urls_text.splitlines() if u.strip()]
    if not user_urls:
        st.warning("Please enter at least one URL.")
        st.stop()

    with st.spinner("Collecting competitor updates..."):
        if input_mode == "Dummy (offline)":
            data = load_dummy_data()
        else:
            pages = scrape_competitor_pages(user_urls, depth=depth)
            data = {"pages": pages}

    st.session_state["pages"] = data["pages"]
    session_pages = data["pages"]

    with st.spinner("Summarizing activity..."):
        prov_key = provider.lower().split()[0]  # heuristic/openai/groq/ollama
        model_name = openai_model or groq_model or ollama_model
        summary = summarize_activity(
            data["pages"],
            use_ai=use_ai,
            provider=prov_key,
            model=model_name,
            ollama_host=ollama_host,
        )
        data["summary"] = summary

    with st.spinner("Generating SWOT analysis..."):
        swot = generate_swot(
            summary,
            use_ai=use_ai,
            provider=prov_key,
            model=model_name,
            ollama_host=ollama_host,
        )
        data["swot"] = swot

    st.success("Analysis complete")

    st.subheader("Key Takeaways")
    st.write(data["summary"])    

    col1, col2 = st.columns([1,1])
    with col1:
        st.markdown("### SWOT Matrix")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Strengths**")
            st.write("\n".join([f"- {s}" for s in data["swot"].get("strengths", [])]) or "- N/A")
            st.markdown("**Opportunities**")
            st.write("\n".join([f"- {o}" for o in data["swot"].get("opportunities", [])]) or "- N/A")
        with c2:
            st.markdown("**Weaknesses**")
            st.write("\n".join([f"- {w}" for w in data["swot"].get("weaknesses", [])]) or "- N/A")
            st.markdown("**Threats**")
            st.write("\n".join([f"- {t}" for t in data["swot"].get("threats", [])]) or "- N/A")

    with col2:
        st.markdown("### Topic Cloud")
        wc_image = build_wordcloud_image(data["pages"])
        if wc_image is not None:
            st.image(wc_image, use_column_width=True)
        else:
            freqs = compute_top_word_frequencies(data["pages"], top_n=20)
            if freqs:
                words, counts = zip(*freqs)
                fig = px.bar(x=counts, y=words, orientation="h", labels={"x": "Count", "y": "Word"})
                fig.update_layout(height=500, yaxis_autorange="reversed")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Not enough text to build a topic chart.")

    st.markdown("### Timeline of Changes")
    timeline_data = build_timeline_dataframe(data["pages"])
    if isinstance(timeline_data, list):
        if timeline_data:
            st.dataframe(timeline_data, use_container_width=True)
        else:
            st.info("No dated events detected. Try a larger depth or different URLs.")
    else:
        if not timeline_data.empty:
            st.dataframe(timeline_data, use_container_width=True)
        else:
            st.info("No dated events detected. Try a larger depth or different URLs.")

    st.markdown("### Planned vs Shipped (by page text)")
    labels = []
    for p in data["pages"]:
        label = classify_planned_vs_shipped(" ".join(p.get("headings", []) + [p.get("summary_text", "")]))
        labels.append({"url": p.get("url"), "title": p.get("title"), "status": label})
    st.dataframe(labels, use_container_width=True)

if save_btn and session_pages:
    save_snapshot(session_pages)
    st.success("Snapshot saved locally.")

# Show diff vs latest snapshot
if st.checkbox("Show diff vs latest snapshot"):
    latest = load_latest_snapshot()
    if not latest:
        st.info("No snapshots yet. Save a snapshot after analyzing.")
    elif not session_pages:
        st.info("Analyze first to compare with snapshot.")
    else:
        changes = diff_pages(latest.get("pages", []), session_pages)
        st.json(changes) 