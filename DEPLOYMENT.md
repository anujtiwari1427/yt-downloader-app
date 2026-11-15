# 🚀 Deployment Guide: Deploy CreatorStudio to Vercel & Beyond

CreatorStudio is designed as a hybrid modern web application that runs seamlessly on **Vercel** serverless infrastructure, on your **local computer / desktop**, or on a **cloud VPS / Docker container**.

---

## ⚡ Option 1: Deploy on Vercel (Recommended & 100% Free)

Vercel is the ultimate hosting platform for this application. It requires zero server management, provides worldwide edge CDN distribution, and costs $0.

### Why CreatorStudio is Built for Vercel:
1. **Lightweight Python Runtime**: Dependencies install in under 30 seconds without hitting Vercel's 250MB limit.
2. **In-Browser Client-Side Engine**: Trimming, 9:16 vertical cropping, color filters, and viral captions are rendered directly in the user's browser using HTML5 Canvas & WebCodecs/MediaRecorder. This completely bypasses Vercel's 10s execution timeout and eliminates server CPU costs!
3. **Serverless Safe Storage**: All temporary files and user SQLite databases use `/tmp`, preventing read-only file system errors on AWS Lambda/Vercel.

### Step-by-Step Vercel Deployment:

#### Method A: Deploy via GitHub (Easiest)
1. Push your repository to GitHub:
   ```bash
   git add .
   git commit -m "Configure CreatorStudio for Vercel deployment"
   git push origin main
   ```
2. Go to [vercel.com](https://vercel.com/) and click **"Add New Project"**.
3. Import your GitHub repository (`yt-shorts` / `yt-downloader-app`).
4. In the Project Settings:
   - **Framework Preset**: Other
   - **Root Directory**: `./`
   - **Environment Variables**:
     - `SECRET_KEY`: Set to any random 32-character secure string.
5. Click **Deploy**!
6. In ~60 seconds, your application will be live at `https://your-project.vercel.app`!

#### Method B: Deploy via Vercel CLI
1. Install the Vercel CLI:
   ```bash
   npm i -g vercel
   ```
2. Log in and deploy from the root project folder:
   ```bash
   vercel
   ```
3. For production:
   ```bash
   vercel --prod
   ```

---

## 💻 Option 2: Run Locally (Full FFmpeg & Whisper Hardware Acceleration)

When running on your local computer, CreatorStudio unlocks full hardware acceleration (CPU/GPU) with local FFmpeg rendering and local Whisper neural transcription.

### Prerequisites:
- Python 3.10+
- FFmpeg installed in system PATH (or Windows winget: `winget install --id Gyan.FFmpeg`)
- yt-dlp installed in system PATH

### Setup:
1. Clone the repository and navigate to the folder:
   ```bash
   cd yt-shorts
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```
3. Install standard requirements:
   ```bash
   pip install -r requirements.txt
   ```
   *(Optional for local Whisper AI speech model and Desktop GUI)*:
   ```bash
   pip install -r requirements-desktop.txt
   ```
4. Start the server:
   ```bash
   python app.py
   ```
5. Open your browser and go to `http://localhost:5000`.

---

## 📱 Mobile & PWA Usage (iPhone & Android)

CreatorStudio is an installable **Progressive Web App (PWA)**:

- **On iOS (iPhone / iPad)**:
  1. Open your Vercel URL in **Safari**.
  2. Tap the **Share** button (box with upward arrow).
  3. Scroll down and tap **"Add to Home Screen"**.
  4. CreatorStudio will now launch as a standalone, full-screen app with smooth gestures!

- **On Android**:
  1. Open your Vercel URL in **Google Chrome**.
  2. Tap the banner **"Install App"** at the top or the 3 dots menu -> **"Install App"**.
  3. The app is added directly to your app drawer and home screen.

---

## 🐳 Option 3: Deploy with Docker (Render, Railway, Fly.io, VPS)

If you prefer running a dedicated container with FFmpeg preinstalled:

### Dockerfile
```dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

Build and run:
```bash
docker build -t creatorstudio .
docker run -p 5000:5000 creatorstudio
```

---

## 🔍 SEO & Verification Checklist

To rank at the top of Google:
1. **Google Search Console**:
   - Add your live Vercel domain (`https://your-domain.com`) to Google Search Console.
   - Submit your sitemap: `https://your-domain.com/sitemap.xml`.
2. **Schema.org Rich Snippets**:
   - Verify structured data with the [Google Rich Results Test](https://search.google.com/test/rich-results) for `WebApplication` and `FAQPage`.
3. **Robots.txt**:
   - Check `https://your-domain.com/robots.txt` to confirm search bots are allowed to crawl.
