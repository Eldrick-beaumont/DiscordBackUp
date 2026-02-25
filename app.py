from flask import Flask, render_template, abort, send_from_directory
import json
import os

app = Flask(__name__)

# Base path setup
DATA_ROOT = os.path.join(os.getcwd(), 'Data')

def load_data(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_file_type(filename):
    ext = filename.split('.')[-1].lower()
    if ext in ['jpg', 'png', 'gif', 'webp', 'heic']: return 'image'
    if ext in ['mp4', 'webm', 'mov']: return 'video'
    if ext in ['pdf', 'docx', 'zip']: return 'doc'
    return 'other'

# Pass this function to your template
@app.context_processor
def utility_processor():
    return dict(get_file_type=get_file_type)

# --- DYNAMIC MEDIA ROUTES ---

@app.route('/media/<server_id>/<timestamp>/attachments/<filename>')
def serve_attachment(server_id, timestamp, filename):
    # Construct path: Data/Servers/<id>/<timestamp>/Attachments
    folder = os.path.join(DATA_ROOT, 'Servers', server_id, timestamp, 'Attachments')
    return send_from_directory(folder, filename)

@app.route('/media/<server_id>/<timestamp>/users/<filename>')
def serve_avatar(server_id, timestamp, filename):
    # Construct path: Data/Servers/<id>/<timestamp>/Users
    folder = os.path.join(DATA_ROOT, 'Servers', server_id, timestamp, 'Users')
    return send_from_directory(folder, filename)

# --- VIEW ROUTES ---

@app.route('/')
def home():
    servers_path = os.path.join(DATA_ROOT, 'Servers')
    available_backups = []
    
    if os.path.exists(servers_path):
        for server_id in os.listdir(servers_path):
            server_dir = os.path.join(servers_path, server_id)
            if os.path.isdir(server_dir):
                for timestamp in os.listdir(server_dir):
                    json_path = os.path.join(server_dir, timestamp, 'backup.json')
                    
                    # Default name if file is missing or broken
                    display_name = server_id 
                    
                    if os.path.exists(json_path):
                        try:
                            # We only need the "name" field, so we open and read it
                            with open(json_path, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                display_name = data.get('name', server_id)
                        except Exception:
                            pass # Fallback to ID if JSON is corrupted

                    available_backups.append({
                        "id": server_id,
                        "name": display_name,
                        "date": timestamp
                    })
            
    return render_template('home.html', backups=available_backups)

@app.route('/view/<server_id>/<timestamp>/')
@app.route('/view/<server_id>/<timestamp>/<channel_name>')
def view_backup(server_id, timestamp, channel_name=None):
    # Path to the specific JSON for this backup
    json_path = os.path.join(DATA_ROOT, 'Servers', server_id, timestamp, 'backup.json')
    
    if not os.path.exists(json_path):
        abort(404)

    full_data = load_data(json_path)
    server_name = full_data.get('name', 'Discord Server')
    channels = full_data.get('channels', {})
    
    # Logic: if no channel_name is in the URL, pick the first one from the JSON
    if not channel_name:
        channel_name = list(channels.keys())[0] if channels else None
    
    if not channel_name or channel_name not in channels:
        abort(404)
    
    return render_template('index.html', 
                           server_name=server_name, 
                           channels=channels, 
                           current_channel=channel_name,
                           server_id=server_id, # Must pass these to build image URLs
                           timestamp=timestamp)

if __name__ == '__main__':
    app.run(debug=True)