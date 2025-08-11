# AI-Powered Competitive Intelligence Tool

A Streamlit-based web app that scrapes competitor pages, summarizes activity with AI, and presents insights with a SWOT and timeline.

## Problem Statement
Product Managers need a fast way to monitor competitor moves and translate raw updates into actionable insights.

## Features
- Input competitor URLs (blogs, changelogs, product pages)
- Web scraping (requests + BeautifulSoup)
- AI summarization of activity (OpenAI) with offline heuristic fallback
- AI-generated SWOT analysis (JSON) with offline fallback
- Dashboard: timeline, SWOT matrix, and topic word cloud
- Dummy mode (offline) with sample data for portfolio demos

## How it Works
1. Enter URLs and choose Live or Dummy mode.
2. The scraper collects titles, headings, and text, extracting date-like strings.
3. AI summarizes key moves and generates a SWOT.
4. Visualizations show a timeline and word cloud.

## Tech Stack
- Frontend: Streamlit
- Backend: Python (modules)
- Scraping: Requests + BeautifulSoup4
- AI: OpenAI API (optional)
- Data: pandas
- Viz: Plotly, WordCloud
- Deployment: Render (suggested)

## Setup Instructions
1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\\Scripts\\activate  # Windows
   pip install -r requirements.txt
   ```
2. (Optional) Set your OpenAI API key:
   ```bash
   setx OPENAI_API_KEY "your_key"
   ```
   Or create a `.env` file with `OPENAI_API_KEY=...`.
3. Run the app:
   ```bash
   streamlit run app/main.py
   ```

## Screenshots
Place screenshots in `assets/` and reference them here.

## Deployment Guide (Render)
- Create a new Web Service
- Build Command: `pip install -r requirements.txt`
- Start Command: `streamlit run app/main.py --server.port $PORT --server.address 0.0.0.0`
- Add environment variable `OPENAI_API_KEY` if using AI

## Demo Script
- Open the app
- Switch to "Dummy (offline)" mode
- Show summary, SWOT, timeline, and word cloud
- Switch to Live mode, paste competitor URLs, and run 