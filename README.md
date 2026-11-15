# 🎬 CreatorStudio - YouTube Downloader & AI Shorts Maker

<p align="center">
  <img src="static/pwa_icons/icon-192.png" alt="CreatorStudio Logo" width="96" height="96" />
</p>

<p align="center">
  <strong>Convert YouTube videos to 1080p MP4, 320kbps MP3, and viral 9:16 Shorts with AI captions and smart crop.</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#deploy-to-vercel">Deploy to Vercel</a> •
  <a href="#local-development">Local Setup</a> •
  <a href="#mobile--pwa">Mobile & PWA</a> •
  <a href="#seo-optimizations">SEO & Schema</a>
</p>

---

## ✨ Features

- 📱 **Viral 9:16 Shorts & Reels Studio**:
  - Interactive Aspect Ratio Switcher: `9:16` (Shorts/Reels/TikTok), `1:1` (Square), `16:9` (Landscape).
  - Smart Framing: Center Crop, Blurred Background padding, Left/Center/Right focus presets, or free interactive drag.
  - Precision Trimmer (15s, 30s, 60s max) with live timeline scrubber and looping playback preview.
  - Viral AI Subtitles: Alex Hormozi style (yellow text, black outline), Modern Minimal, Cyber Neon.
  - Retention Multiplier: 1.15x, 1.25x speed boost, color grading filters (Vibrant Pop, Warm, Noir).
- ⚡ **Instant In-Browser Video Export**:
  - Processes clips directly in the client's web browser using HTML5 Canvas & WebCodecs/MediaRecorder.
  - **Zero server queue**, zero server timeout issues, and 100% free Vercel hosting compatibility!
- 🎬 **Standard MP4 Video Downloader**:
  - 1080p Full HD, 720p HD, 480p SD with estimated file sizes and direct progressive stream links.
- 🎵 **High-Fidelity 320kbps MP3 Extractor**:
  - Extract pristine audio tracks with accurate stereo tags.
- 🖼️ **HD Thumbnail Grabber**:
  - 1-click download and copy URL for 1080p MaxRes, 720p HQ, 480p MQ, and 360p SD thumbnails.
- 🏷️ **YouTube SEO Tags & Keyword Extractor**:
  - Inspect hidden ranking tags and keywords used by top creators.
- 🔍 **Google SEO Optimized**:
  - OpenGraph, Twitter Cards, Schema.org (`WebApplication`, `FAQPage`, `HowTo`) JSON-LD structured data.
  - Pre-configured `sitemap.xml` and `robots.txt`.
- 📱 **Mobile-First Progressive Web App (PWA)**:
  - Installable on iOS (Safari) and Android (Chrome).
  - Touch-friendly gesture controls, offline asset caching, and Web Share API.
- 🔓 **Guest Mode by Default**:
  - Immediate conversion without forced login barriers. Optional user accounts for saving cloud history.

---

## 🚀 Deploy to Vercel (1-Click)

CreatorStudio is pre-configured with `vercel.json` and a serverless entry point `api/index.py`.

1. Push your repository to GitHub:
   ```bash
   git push origin main
   ```
2. Import the repository into [Vercel](https://vercel.com/new).
3. Set an environment variable:
   - `SECRET_KEY`: Any secure random string.
4. Click **Deploy**. Your studio is live at `https://your-project.vercel.app` in under 60 seconds!

Detailed deployment instructions available in [DEPLOYMENT.md](DEPLOYMENT.md).

---

## 💻 Local Development

1. Clone and enter the workspace:
   ```bash
   git clone https://github.com/anujtiwari1427/yt-downloader-app.git
   cd yt-downloader-app
   ```

2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the development server:
   ```bash
   python app.py
   ```

5. Open your browser at `http://localhost:5000`.

---

## 📄 License
MIT License. Built for content creators worldwide.
