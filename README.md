# CropGuard AI — Crop Leaf Disease Detection, Medicine & Agronomic Advisory

CropGuard AI is a full-stack plant health web platform supporting **14 crops across 38 leaf disease & healthy classes**, powered by Transfer Learning (**EfficientNet-B0** trained on PlantVillage + real-world PlantDoc photos), **Grad-CAM** lesion heatmaps, **SQLite** persistence, Email OTP Farmer ID authentication, live **Karnataka (31 districts) & All-India** weather/schemes advisory, and a bilingual (**English + Kannada**) **AI Agronomist Chatbot** with Wispr-style voice input. It also includes an isolated **Standalone Admin Portal**.

---

## System Architecture

- **User Web App ([app.py](app.py), local port `5000`):**
  - Farmer registration & login with **Email OTP** verification, unique **Farmer ID (`CGF-YYYY-XXXX`)**, and OTP account recovery (`/register`, `/login`, `/recover`)
  - Interactive Leaf Scanner with browser leaf cropper, optional crop filter, **USB / Mobile camera capture**, **3x TTA + Grad-CAM** heatmap, top-3 confidence scores, medicine & preventive guidance, and AI Vision second-opinion (`/`, `/predict`, `/scan/<id>`)
  - Bilingual (**English / ಕನ್ನಡ**) AI Agronomist Chatbot & Wispr-mode voice assistant (`/assistant`, `/api/chat`)
  - Personal Scan History (`/history`), Crop Library (`/crops`), Karnataka & All-India Schemes + District Directory (`/schemes`), Farmer Toolkit with Live Spray & Rain Advisory (`/tools`), and Accuracy Guide (`/metrics`)
- **Separate Admin Portal ([admin_portal/app.py](admin_portal/app.py), local port `5001`, cloud `/admin-portal`):**
  - Isolated Flask application connecting to the shared `data/cropguard.db` and leaf images
  - User account management, scan review & CSV export, live 38-class medicine/advisory editor, AI logs, and central Admin Settings (Gemini/OpenAI API key, OpenWeatherMap key, SMTP OTP config)
- **Production WSGI Entry ([wsgi.py](wsgi.py)):**
  - Serves the User App at `/` and mounts the Admin Portal at `/admin-portal` behind `ProxyFix` for HTTPS cloud hosts.

---

## Quick Start (Local)

```powershell
# 1. Run automated tests (User App + Admin Portal + DB + ML)
.\.venv\Scripts\python.exe -m unittest test_app.py -v

# 2. Launch User Web App (http://127.0.0.1:5000)
.\.venv\Scripts\python.exe app.py

# 3. In a separate terminal, launch Standalone Admin Portal (http://127.0.0.1:5001)
.\.venv\Scripts\python.exe admin_portal\app.py
```

Copy `.env.example` to `.env` for local secrets (never commit `.env`).

---

## Live Cloud Deployment (GitHub + Docker / Hugging Face Spaces)

Because the PyTorch EfficientNet-B0 model uses ~770 MB RAM, **Hugging Face Spaces (Docker SDK — 16 GB RAM Free Tier)** or any Docker host with >= 1 GB RAM (Railway / Render Starter) is recommended.

1. Push this repository to GitHub (`main` branch). The trained checkpoint `models/crop_disease_cnn.pth` (~16.5 MB) is included, while `.env` and `data/` remain excluded by `.gitignore`.
2. Create a new **Hugging Face Space** -> SDK: **Docker** (Blank), or deploy the `Dockerfile` on Railway / Render.
3. Add the environment variables from `.env.example` in your host's **Secrets / Variables** settings (`FLASK_SECRET_KEY`, `GEMINI_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `ADMIN_DEFAULT_EMAIL`, `ADMIN_DEFAULT_PASSWORD`).
4. Once built, open:
   - Farmer Web App: `https://<your-live-url>/`
   - Admin Portal: `https://<your-live-url>/admin-portal`
