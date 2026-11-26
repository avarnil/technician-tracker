from flask import Flask, render_template, request, jsonify
from datetime import datetime
import json
import os
import qrcode
from io import BytesIO
import base64

app = Flask(__name__)

TECHNICIANS = [
    'Ιωάνης Γκουντώνας',
    'Γιώργος Κευρεκίδης',
    'Μήνας Δάλλας',
    'Χρήστος Γκιάτας',
    'Χρήστος Λιάκας'
]

DATA_FILE = 'builds.json'

def load_builds():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_builds(builds):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(builds, f, ensure_ascii=False, indent=2)

def get_next_id():
    builds = load_builds()
    if not builds:
        return 1
    return max(b['id'] for b in builds) + 1

@app.route('/')
def index():
    return render_template('index.html', technicians=TECHNICIANS)

@app.route('/form')
def form_page():
    return render_template('form.html', technicians=TECHNICIANS)

@app.route('/api/submit', methods=['POST'])
def submit_build():
    try:
        data = request.get_json()
        builds = load_builds()

        new_build = {
            'id': get_next_id(),
            'technician': data['technician'],
            'date': data['date'],
            'order_id': data['order_id'],
            'description': data['description'],
            'hours': float(data['hours']),
            'notes': data.get('notes', ''),
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M')
        }

        builds.append(new_build)
        save_builds(builds)

        return jsonify({'success': True, 'id': new_build['id']})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', technicians=TECHNICIANS)

@app.route('/api/stats')
def get_stats():
    try:
        builds = load_builds()
        stats = {}

        for build in builds:
            tech = build['technician']
            if tech not in stats:
                stats[tech] = {'total_builds': 0, 'total_hours': 0}
            stats[tech]['total_builds'] += 1
            stats[tech]['total_hours'] += build['hours']

        result = []
        for technician, stat in stats.items():
            result.append({
                'technician': technician,
                'total_builds': stat['total_builds'],
                'total_hours': round(stat['total_hours'], 1)
            })

        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/builds')
def get_builds_api():
    try:
        builds = load_builds()
        technician = request.args.get('technician')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        filtered = builds

        if technician:
            filtered = [b for b in filtered if b['technician'] == technician]
        if start_date:
            filtered = [b for b in filtered if b['date'] >= start_date]
        if end_date:
            filtered = [b for b in filtered if b['date'] <= end_date]

        filtered.sort(key=lambda x: x['date'], reverse=True)

        return jsonify(filtered)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/qrcode')
def generate_qr():
    try:
        import socket

        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
        except Exception:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
        finally:
            s.close()

        form_url = f'http://{local_ip}:5000/form'

        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(form_url)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        img_io = BytesIO()
        img.save(img_io, 'PNG')
        img_io.seek(0)

        img_base64 = base64.b64encode(img_io.getvalue()).decode()
        return jsonify({
            'qr_code': f'data:image/png;base64,{img_base64}',
            'url': form_url,
            'ip': local_ip
        })
    except Exception as e:
        return jsonify({'error': str(e), 'url': 'http://localhost:5000/form', 'ip': 'localhost'}), 400

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
