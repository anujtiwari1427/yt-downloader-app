import os
import sys

def get_app_dir():
    """
    Returns the directory where application data should be stored.
    On Vercel or cloud serverless environments, writable storage is restricted to /tmp.
    If the application is packaged (frozen) via PyInstaller, it stores data in the user's home directory.
    Otherwise, it stores data in the local project directory.
    """
    if os.getenv('VERCEL') or os.getenv('AWS_LAMBDA_FUNCTION_NAME'):
        app_dir = '/tmp'
    elif getattr(sys, 'frozen', False):
        user_home = os.path.expanduser('~')
        app_dir = os.path.join(user_home, 'CreatorStudio')
    else:
        app_dir = os.path.dirname(os.path.abspath(__file__))
        
    try:
        os.makedirs(app_dir, exist_ok=True)
    except Exception:
        app_dir = '/tmp' if os.name != 'nt' else os.environ.get('TEMP', '.')
        os.makedirs(app_dir, exist_ok=True)
        
    return app_dir

def get_binary_path(binary_name):
    """
    Resolves the executable path for a binary (like ffmpeg or yt-dlp).
    Checks the local application directory first, then the PyInstaller _MEIPASS folder (if bundled),
    and falls back to system PATH.
    """
    suffix = '.exe' if sys.platform.startswith('win') else ''
    filename = f"{binary_name}{suffix}"
    
    if getattr(sys, 'frozen', False):
        # Look in the folder where the .exe runs (user-facing folder)
        exe_dir = os.path.dirname(sys.executable)
        local_path = os.path.join(exe_dir, filename)
        if os.path.exists(local_path):
            return local_path
            
        # Look in the extracted temp _MEIPASS folder (if bundled)
        mei_path = os.path.join(getattr(sys, '_MEIPASS', ''), filename)
        if os.path.exists(mei_path):
            return mei_path
    else:
        # Development mode, check project root
        root_dir = os.path.dirname(os.path.abspath(__file__))
        local_path = os.path.join(root_dir, filename)
        if os.path.exists(local_path):
            return local_path
            
    return binary_name

