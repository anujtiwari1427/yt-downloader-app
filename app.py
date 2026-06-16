import os
import uuid
import threading
import time
import json
from flask import Flask, request, jsonify, render_template, redirect, url_for, session, Response, send_from_directory
from database import create_user, verify_user
import downloader

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'antigravity_youtube_downloader_secret_key_12345')

# Helper decorator to restrict pages to logged-in users
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
@login_required
def dashboard():
    return render_template('dashboard.html', username=session['username'])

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
    return redirect(url_for('login'))

@app.route('/api/metadata', methods=['POST'])
@login_required
def get_metadata():
    data = request.get_json() or {}
    url = data.get('url')
    if not url:
        return jsonify({'error': 'URL is required'}), 400
    
    metadata = downloader.fetch_metadata(url)
    return jsonify(metadata)

@app.route('/api/download', methods=['POST'])
@login_required
def start_download():
    data = request.get_json() or {}
    url = data.get('url')
    download_type = data.get('type') # 'video', 'mp3', 'short'
    quality = data.get('quality', 'best')
    trim_start = float(data.get('trim_start', 0))
    trim_duration = float(data.get('trim_duration', 30))
    short_style = data.get('short_style', 'crop') # 'crop', 'blur'
    add_captions = bool(data.get('add_captions', False))
    
    if not url or not download_type:
        return jsonify({'error': 'URL and download type are required'}), 400
        
    task_id = uuid.uuid4().hex
    
    # Initialize task status
    downloader.update_status(task_id, status="Starting background task...", percent=0, step="start")
    
    # Run the processing in a separate background thread
    thread = threading.Thread(
        target=downloader.process_download,
        args=(url, download_type, quality, trim_start, trim_duration, short_style, add_captions, task_id)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({'task_id': task_id})

@app.route('/api/progress/<task_id>')
@login_required
def task_progress(task_id):
    def event_stream():
        while True:
            status = downloader.tasks_status.get(task_id)
            if not status:
                yield f"data: {json.dumps({'status': 'Task not found', 'percent': 0, 'step': 'error'})}\n\n"
                break
                
            yield f"data: {json.dumps(status)}\n\n"
            
            if status['step'] in ['done', 'error']:
                break
                
            time.sleep(1)
            
    return Response(event_stream(), mimetype='text/event-stream')

@app.route('/downloads/<filename>')
@login_required
def serve_download(filename):
    # Sanitize file name to prevent path traversal
    filename = os.path.basename(filename)
    return send_from_directory(downloader.DOWNLOADS_DIR, filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
