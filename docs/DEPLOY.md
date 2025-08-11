## Deploying to Render

1. Push this repo to GitHub.
2. In Render, create a new Web Service.
3. Select the repo. Render will read `render.yaml`.
4. Confirm the build and start commands.
5. Set `OPENAI_API_KEY` (optional) in Environment.
6. Deploy on the free plan.

### Manual setup (without render.yaml)
- Build Command: `pip install -r requirements.txt`
- Start Command: `streamlit run app/main.py --server.port $PORT --server.address 0.0.0.0` 