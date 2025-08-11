# Product Requirements Document (PRD)

## 1. Problem
PMs and founders need a reliable way to track competitor updates and translate them into insights and actions without spending hours reading blogs and changelogs.

## 2. Target User Persona
- Title: Product Manager (B2B SaaS)
- Goals: Understand competitor movement, communicate insights to stakeholders, inform roadmap and GTM
- Pain Points: Information overload, manual tracking, lack of synthesis

## 3. User Journey
- Enter competitor URLs (blogs, changelogs, product pages)
- Choose Live or Dummy mode
- App scrapes and summarizes changes
- SWOT and timeline visualize key takeaways
- Export insights (future roadmap)

## 4. Functional Requirements
- Input multiple URLs
- Scrape page title, headings, and content text (depth configurable)
- Extract date-like strings for timeline
- Summarize activity with AI (OpenAI) with heuristic fallback
- Generate SWOT with AI with heuristic fallback
- Display timeline, SWOT, and word cloud
- Dummy dataset for offline demo

## 5. Non-functional Requirements
- Modular, readable code
- Works without API key (fallback mode)
- Respect robots and avoid aggressive scraping
- Free-tier friendly (Render, Streamlit, OpenAI usage minimal)
- Offline demo must not require internet

## 6. Success Metrics
- Time to first insight (< 1 minute with dummy mode)
- Clear executive summary under 200 words
- Timeline populated for sites with dates in content

## 7. Assumptions & Constraints
- Some competitor pages may block scraping
- Content structure varies; date extraction is heuristic
- AI output may require human review

## 8. Release Plan
- v1: Core scraping, AI summary, SWOT, basic dashboard, dummy mode
- v1.1: Export to PDF/CSV, bookmarking, scheduled runs
- v1.2: Headless browser (Playwright) and site-specific parsers

## 9. Risks & Mitigations
- Scraping blocked → dummy mode and whitelisted demo URLs
- API limits → heuristic fallback and caching
- No dates available → show table and prompt user to adjust depth/URLs

## 10. Open Questions
- Which verticals to optimize first?
- Need per-competitor profiles with history? 