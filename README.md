# My trusted pros (prototype)

A phone-style web app concept for home-services customers: get back to the professional you trust, or get the same result from a new one. An AI agent picks one of four tools: service passport, pre-visit brief, next-visit plan (with a calendar reminder), backup-pro plan.

It never books, messages a company or a professional, signs in to any account, or reads any company website. Independent student project, not affiliated with any company.

- Run locally: `pip install -r requirements.txt`, put `GROQ_API_KEY` in `.env`, then `streamlit run app.py`. Card buttons work without the key.
- Tool-choice test: `python eval_tools.py [model ...]` (14 messages, prints accuracy).
- Deploy: Streamlit Community Cloud, main file `app.py`, add `GROQ_API_KEY = "..."` under Secrets.
