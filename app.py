from flask import Flask, request, redirect, url_for, render_template_string, send_from_directory, flash
from werkzeug.utils import secure_filename
import os

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'mp4', 'webm', 'ogg', 'mov'}
MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500 MB

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.secret_key = 'replace-this-with-a-random-secret-for-production'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

INDEX_HTML = """
<!doctype html>
<html lang="uz">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Video Sayti - Yuklash va Ko'rish</title>
    <style>
      body {font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: linear-gradient(135deg,#f9f9f9,#e3f2fd); margin:0; padding:0; color:#333;}
      header {background: linear-gradient(90deg,#1976d2,#42a5f5); color:white; padding:20px; box-shadow:0 4px 8px rgba(0,0,0,0.2); display:flex; justify-content:space-between; align-items:center;}
      header h1 {margin:0; font-size:1.8rem;}
      header nav a {color:white; text-decoration:none; font-weight:bold; transition:0.3s;}
      header nav a:hover {text-decoration:underline;}
      main {max-width:1000px; margin:30px auto; padding:0 20px;}
      section {background:white; padding:20px; margin-bottom:30px; border-radius:12px; box-shadow:0 4px 12px rgba(0,0,0,0.1);}
      h2 {margin-top:0; color:#1976d2;}
      form input[type="file"], form input[type="text"] {width:100%; padding:12px; margin:10px 0; border:1px solid #ccc; border-radius:8px; font-size:1rem;}
      form button {background:linear-gradient(90deg,#1976d2,#42a5f5); border:none; color:white; padding:12px 24px; font-size:1rem; border-radius:8px; cursor:pointer; transition:0.3s;}
      form button:hover {background:linear-gradient(90deg,#1565c0,#1e88e5); transform:translateY(-2px); box-shadow:0 4px 12px rgba(0,0,0,0.2);}
      .video-card {margin:20px 0; padding:15px; border-radius:12px; background:#fafafa; border:1px solid #eee; box-shadow:0 2px 8px rgba(0,0,0,0.05);}
      .video-card strong {display:block; font-size:1.1rem; margin-bottom:10px; color:#333;}
      video {width:100%; border-radius:12px; box-shadow:0 4px 12px rgba(0,0,0,0.1);}
      .msg {background:#e8f5e9; color:#2e7d32; padding:12px; border-radius:8px; margin-bottom:15px;}
      .err {background:#ffebee; color:#c62828; padding:12px; border-radius:8px; margin-bottom:15px;}
    </style>
  </head>
  <body>
    <header><h1>🎬 Premium Video Sayti</h1><nav><a href="/">Bosh sahifa</a></nav></header>
    <main>
    {% with messages = get_flashed_messages(category_filter=["error"]) %}{% if messages %}<div class="err">{{ messages[0] }}</div>{% endif %}{% endwith %}
    {% with messages = get_flashed_messages(category_filter=["success"]) %}{% if messages %}<div class="msg">{{ messages[0] }}</div>{% endif %}{% endwith %}
    <section><h2>📤 Yangi video yuklash</h2><form action="{{ url_for('upload') }}" method="post" enctype="multipart/form-data"><input type="file" name="video_file" accept="video/*" required><input type="text" name="title" placeholder="Video sarlavhasi (ixtiyoriy)"><button type="submit">Yuklash</button></form></section>
    <section><h2>🎥 Yuklangan videolar</h2>{% if videos %}{% for v in videos %}<div class="video-card"><strong>{{ v.title }}</strong><video controls><source src="{{ url_for('uploaded_file', filename=v.filename) }}" type="video/{{ v.ext }}">Sizning brauzeringiz qo'llab-quvvatlamaydi.</video></div>{% endfor %}{% else %}<p>Hozircha video yo'q.</p>{% endif %}</section>
    </main>
  </body>
</html>
"""

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    entries = []
    for fname in sorted(os.listdir(app.config['UPLOAD_FOLDER']), reverse=True):
        path = os.path.join(app.config['UPLOAD_FOLDER'], fname)
        if os.path.isfile(path) and allowed_file(fname):
            title = fname
            if '__' in fname:
                possible_title, realname = fname.split('__', 1)
                title = possible_title.replace('_', ' ')
                fname = realname
            ext = fname.rsplit('.', 1)[1].lower()
            entries.append({'filename': fname, 'title': title, 'ext': ext})
    return render_template_string(INDEX_HTML, videos=entries)

@app.route('/upload', methods=['POST'])
def upload():
    if 'video_file' not in request.files:
        flash('Fayl topilmadi', 'error')
        return redirect(url_for('index'))
    file = request.files['video_file']
    if file.filename == '':
        flash('Fayl tanlanmadi', 'error')
        return redirect(url_for('index'))
    if file and allowed_file(file.filename):
        title = request.form.get('title', '').strip()
        filename = secure_filename(file.filename)
        if title:
            safe_title = secure_filename(title).replace('-', '_')
            save_name = f"{safe_title}__{filename}"
        else:
            save_name = filename
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], save_name)
        base, ext = os.path.splitext(save_name)
        counter = 1
        while os.path.exists(save_path):
            save_name = f"{base}({counter}){ext}"
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], save_name)
            counter += 1
        file.save(save_path)
        flash('Video muvaffaqiyatli yuklandi', 'success')
        return redirect(url_for('index'))
    else:
        flash('Ruxsat etilmagan fayl turi. Faqat mp4, webm, ogg, mov.', 'error')
        return redirect(url_for('index'))

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=False)

if __name__ == '__main__':
    app.run(debug=True)
