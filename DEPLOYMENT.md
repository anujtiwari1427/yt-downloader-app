# Exposing CreatorStudio to the Internet (Local Tunneling)

This guide explains how to deploy your YouTube Downloader and Editor application so that users on the internet can access it. 

Because standard cloud hosts (like Render or Fly.io) have IP addresses that YouTube frequently blocks or throttles, **tunneling from your local machine** is the recommended method. It uses your residential IP address (avoiding YouTube blocks) and your computer's CPU/GPU (speeding up Whisper translation and FFmpeg rendering).

---

## Prerequisites: Run the Server Locally

Before setting up a tunnel, start your application server locally:

1. Open a terminal in the project directory.
2. Activate your virtual environment and start the Flask server:
   ```bash
   venv\Scripts\activate
   python app.py
   ```
3. Verify the application is running locally at `http://127.0.0.1:5000`.

---

## Option 1: Expose via Cloudflare Tunnels (Quick & Free)

Cloudflare Tunnels allow you to expose your local server without registering for an account or installing any complex software. It generates a random `.trycloudflare.com` URL.

### Step-by-Step:
1. **Download Cloudflare's utility (`cloudflared`)**:
   - Go to [Cloudflare's downloads page](https://github.com/cloudflare/cloudflared/releases) and download the version matching your OS.
   - For Windows, you can download the 64-bit `.exe` directly or install it via winget:
     ```powershell
     winget install --id Cloudflare.cloudflared
     ```
2. **Start the tunnel**:
   - Open a new terminal window and run:
     ```powershell
     cloudflared tunnel --url http://localhost:5000
     ```
3. **Get your public URL**:
   - In the terminal output, locate a line that looks like this:
     ```text
     +-------------------------------------------------------------+
     |  Your quick tunnel has been created! Visit it at:           |
     |  https://some-random-words.trycloudflare.com                |
     +-------------------------------------------------------------+
     ```
   - Open the generated `https://...` link in any browser (or on your phone). The application is now live on the internet!

---

## Option 2: Expose via Ngrok (Popular & Robust)

Ngrok is a industry-standard tool to generate secure public URLs for local servers.

### Step-by-Step:
1. **Sign up and download**:
   - Create a free account at [ngrok.com](https://ngrok.com/).
   - Download the ngrok ZIP archive for Windows and extract it, or install via winget:
     ```powershell
     winget install --id ngrok.ngrok
     ```
2. **Connect your account**:
   - Copy your auth token from the ngrok dashboard and run:
     ```powershell
     ngrok config add-authtoken YOUR_AUTHTOKEN_HERE
     ```
3. **Start the tunnel**:
   - Start the tunnel pointing to Flask's port:
     ```powershell
     ngrok http 5000
     ```
4. **Get your public URL**:
   - The terminal will display a dashboard. Copy the **Forwarding** URL (looks like `https://xxxx-xx-xx-xx.ngrok-free.app`).
   - Anyone on the internet can now access your app through this URL!

---

## ⚠️ Important Security Checklist

Since you are exposing a service running on your local machine to the entire web, follow these precautions:

### 1. Set a Custom Secret Key
By default, the app uses a fallback secret key in `app.py`. Change this to a secure random string:
- In your environment variables (or by creating a `.env` file), set:
  ```env
  SECRET_KEY=YOUR_SECURE_RANDOM_LONG_SECRET_KEY
  ```

### 2. Disable Public Registration (If sharing only with friends)
If you do not want random people registering on your app, you can disable the `/register` route or restrict who can register by commenting out the registration route in `app.py` or requiring an invite code.

### 3. Clear Downloaded Files Automatically
Downloaded videos are saved to `downloads/`. They will consume your disk space.
- Set up a script/task to delete files in the `downloads/` folder that are older than 1 hour.
