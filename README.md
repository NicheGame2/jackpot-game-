# Jackpot — Streamlit Edition

A mobile-friendly Python slot-machine game for a CS capstone project.

## Files
- `app.py` — Streamlit game
- `requirements.txt` — Python dependency

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Upload `app.py` and `requirements.txt` to a public GitHub repository, then deploy that repository from Streamlit Community Cloud.

Note: the SQLite leaderboard is shared while this app instance is running, but local app storage may reset when the hosted app restarts or is redeployed. For durable leaderboard storage, connect an external database.
