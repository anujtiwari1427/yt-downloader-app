import os
import uuid
import threading
import time
import json
import urllib.parse
import requests
from flask import Flask, request, jsonify, render_template, redirect, url_for, session, Response, send_from_directory
from database import create_user, verify_user
import downloader

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'),
    static_url_path='/static'
)
app.secret_key = os.getenv('SECRET_KEY', 'creatorstudio_secret_key_8f93a0c4e12d')

# WSGI Middleware to restore original request path from Vercel headers
class StripVercelPrefixMiddleware:
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        # Vercel preserves original user request path in HTTP_X_MATCHED_PATH, REQUEST_URI, or RAW_URI
        matched_path = environ.get('HTTP_X_MATCHED_PATH') or environ.get('REQUEST_URI') or environ.get('RAW_URI')
        if matched_path:
            clean_path = matched_path.split('?')[0]
            if clean_path and clean_path not in ('/api/index', '/api/index.py'):
                environ['PATH_INFO'] = clean_path

        path = environ.get('PATH_INFO', '')
        for prefix in ('/api/index.py', '/api/index'):
            if path == prefix:
                environ['PATH_INFO'] = '/'
                break
            elif path.startswith(prefix + '/'):
                environ['PATH_INFO'] = path[len(prefix):]
                break
        return self.wsgi_app(environ, start_response)

app.wsgi_app = StripVercelPrefixMiddleware(app.wsgi_app)

# Enable CORS headers for API routes
@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Range'
    return response

# Homepage: Open to all visitors (Guest Mode by default for instant downloads & 100% SEO indexing)
@app.route('/')
@app.route('/api/index')
@app.route('/api/index.py')
def dashboard():
    username = session.get('username')
    return render_template('dashboard.html', username=username)

# SEO: robots.txt
@app.route('/robots.txt')
def robots():
    content = """User-agent: *
Allow: /
Disallow: /api/
Disallow: /downloads/

Sitemap: https://creatorstudio.app/sitemap.xml
"""
    return Response(content, mimetype='text/plain')

# SEO: sitemap.xml
@app.route('/sitemap.xml')
def sitemap():
    content = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://creatorstudio.app/</loc>
    <lastmod>2026-11-15</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://creatorstudio.app/#shorts-studio</loc>
    <lastmod>2026-11-15</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.9</priority>
  </url>
  <url>
    <loc>https://creatorstudio.app/#video-downloader</loc>
    <lastmod>2026-11-15</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.9</priority>
  </url>
  <url>
    <loc>https://creatorstudio.app/#mp3-converter</loc>
    <lastmod>2026-11-15</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.9</priority>
  </url>
  <url>
    <loc>https://creatorstudio.app/#thumbnail-grabber</loc>
    <lastmod>2026-11-15</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>
  <url>
    <loc>https://creatorstudio.app/#tag-extractor</loc>
    <lastmod>2026-11-15</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>
</urlset>
"""
    return Response(content, mimetype='application/xml')

# PWA: Manifest & Service Worker route helpers
@app.route('/manifest.json')
def pwa_manifest():
    return send_from_directory('static', 'manifest.json', mimetype='application/manifest+json')

@app.route('/service-worker.js')
def service_worker():
    return send_from_directory('static', 'service-worker.js', mimetype='application/javascript')

# User Authentication Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if verify_user(username, password):
            session['username'] = username
            return redirect(url_for('dashboard'))
        else:
            error = "Invalid username or password."
            
    return render_template('login.html', error=error)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'username' in session:
        return redirect(url_for('dashboard'))
        
    error = None
    success = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not username or not password:
            error = "All fields are required."
        elif password != confirm_password:
            error = "Passwords do not match."
        else:
            ok, msg = create_user(username, password)
            if ok:
                success = "Registration successful! You can now log in."
            else:
                error = msg
                
    return render_template('login.html', register_error=error, register_success=success, show_register=True)

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('dashboard'))

# API: Fetch comprehensive video metadata, stream links, thumbnails, tags
@app.route('/api/metadata', methods=['POST'])
@app.route('/metadata', methods=['POST'])
def get_metadata():
    data = request.get_json() or {}
    url = data.get('url')
    if not url:
        return jsonify({'error': 'YouTube URL is required'}), 400
    
    metadata = downloader.fetch_metadata(url)
    if 'error' in metadata and not metadata.get('id'):
        return jsonify(metadata), 400
    return jsonify(metadata)

# API: Fetch YouTube timed captions for browser rendering
@app.route('/api/subtitles', methods=['POST'])
@app.route('/subtitles', methods=['POST'])
def get_subtitles():
    data = request.get_json() or {}
    url = data.get('url')
    lang = data.get('lang', 'en')
    if not url:
        return jsonify({'error': 'URL is required'}), 400
        
    sub_data = downloader.fetch_subtitles(url, lang=lang)
    return jsonify(sub_data)

# API: Stream proxy for HTML5 Canvas / Video preview (avoids CORS canvas tainting)
@app.route('/api/stream-proxy')
def stream_proxy():
    stream_url = request.args.get('url')
    if not stream_url:
        return jsonify({'error': 'Stream URL parameter is required'}), 400
        
    try:
        # Forward range headers for smooth scrubbing
        headers = {}
        if 'Range' in request.headers:
            headers['Range'] = request.headers['Range']
            
        req = requests.get(stream_url, headers=headers, stream=True, timeout=10)
        
        def generate():
            for chunk in req.iter_content(chunk_size=65536):
                if chunk:
                    yield chunk
                    
        res = Response(generate(), status=req.status_code, content_type=req.headers.get('Content-Type', 'video/mp4'))
        if 'Content-Range' in req.headers:
            res.headers['Content-Range'] = req.headers['Content-Range']
        if 'Content-Length' in req.headers:
            res.headers['Content-Length'] = req.headers['Content-Length']
        res.headers['Accept-Ranges'] = 'bytes'
        res.headers['Access-Control-Allow-Origin'] = '*'
        return res
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# API: Start background download (for local / server deployment)
@app.route('/api/download', methods=['POST'])
def start_download():
    data = request.get_json() or {}
    url = data.get('url')
    download_type = data.get('type') # 'video', 'mp3', 'short'
    quality = data.get('quality', 'best')
    trim_start = float(data.get('trim_start', 0))
    trim_duration = float(data.get('trim_duration', 30))
    short_style = data.get('short_style', 'crop') # 'crop', 'blur'
    add_captions = bool(data.get('add_captions', False))
    caption_style = data.get('caption_style', 'hormozi')
    
    if not url or not download_type:
        return jsonify({'error': 'URL and download type are required'}), 400
        
    task_id = uuid.uuid4().hex
    
    downloader.update_status(task_id, status="Starting background task...", percent=0, step="start")
    
    thread = threading.Thread(
        target=downloader.process_download,
        args=(url, download_type, quality, trim_start, trim_duration, short_style, add_captions, task_id, caption_style)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({'task_id': task_id})

# API: Server-Sent Events (SSE) progress listener
@app.route('/api/progress/<task_id>')
def task_progress(task_id):
    def event_stream():
        max_checks = 300 # 5 minutes max
        count = 0
        while count < max_checks:
            status = downloader.tasks_status.get(task_id)
            if not status:
                yield f"data: {json.dumps({'status': 'Task not found or initialized', 'percent': 0, 'step': 'init'})}\n\n"
                time.sleep(1)
                count += 1
                continue
                
            yield f"data: {json.dumps(status)}\n\n"
            
            if status.get('step') in ['done', 'error']:
                break
                
            time.sleep(1)
            count += 1
            
    return Response(event_stream(), mimetype='text/event-stream')

# Serve completed downloads
@app.route('/downloads/<filename>')
def serve_download(filename):
    filename = os.path.basename(filename)
    return send_from_directory(downloader.DOWNLOADS_DIR, filename, as_attachment=True)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
