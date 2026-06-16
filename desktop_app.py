import os
import sys
import socket
import threading
import time
# pyrefly: ignore [missing-import]
import webview
from app import app

def get_free_port():
    """Finds a free port on localhost."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port

def run_flask(port):
    """Starts the Flask server in production mode."""
    # Run server locally on the dynamic port
    app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False)

if __name__ == '__main__':
    # Support automated test-only flag
    if len(sys.argv) > 1 and sys.argv[1] == '--test-only':
        print("Verification: desktop_app.py is syntactically correct and loadable.")
        sys.exit(0)

    port = get_free_port()
    
    # Start Flask server in a daemon thread so it exits when the main thread exits
    flask_thread = threading.Thread(target=run_flask, args=(port,))
    flask_thread.daemon = True
    flask_thread.start()
    
    # Wait briefly for Flask to initialize
    time.sleep(1.2)
    
    # Launch PyWebView native browser window
    print(f"Starting CreatorStudio local desktop UI on port {port}...")
    webview.create_window(
        title="CreatorStudio - YouTube Downloader & Editor",
        url=f"http://127.0.0.1:{port}",
        width=1280,
        height=820,
        min_size=(960, 600),
        background_color='#0a0b10' # Custom dark theme background
    )
    
    # Start the webview loop
    webview.start()
