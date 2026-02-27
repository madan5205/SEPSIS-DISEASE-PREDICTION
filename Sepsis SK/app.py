from flask import Flask, render_template, request, jsonify, send_file
import os
import pandas as pd
from utils.predict import get_prediction, get_batch_predictions
from utils.train_model import train_model
from utils.database import get_db_connection, init_db

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MODEL_PATH'] = os.path.join('model', 'model.pkl')
app.config['DATASET_PATH'] = os.path.join('dataset', 'sepsis_data.csv')

# Ensure necessary directories exist
for folder in [app.config['UPLOAD_FOLDER'], 'model', 'dataset']:
    if not os.path.exists(folder):
        os.makedirs(folder)

def initialize_system():
    """Check for model existence and initialize DB."""
    init_db()
    if not os.path.exists(app.config['MODEL_PATH']):
        print("Pre-trained NeoGuard model not found. Retraining ensemble...")
        success, message = train_model()
        if not success:
            return False, f"Intelligence Module Error: {message}"
    return True, "NeoGuard System Ready."

# Initialize model on startup
system_ready, system_message = initialize_system()

@app.route('/')
def home():
    """NeoGuard Clinical Entry."""
    return render_template('index.html', active_page='home', heading="Clinical Entry Portal")

@app.route('/dashboard')
def dashboard():
    """Predictive Intelligence Dashboard."""
    return render_template('dashboard.html', active_page='dashboard', heading="Temporal Analytics")

@app.route('/patients')
def patients():
    """Patient Records Management."""
    conn = get_db_connection()
    patients = conn.execute('SELECT * FROM patients ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('patients.html', patients=patients, active_page='patients', heading="Central Records")

@app.route('/predict', methods=['POST'])
def predict():
    """NeoGuard Intelligence Assessment Logic."""
    try:
        uid = request.form.get('patient_uid')
        data = {
            'HR': float(request.form.get('HR', 0)),
            'O2Sat': float(request.form.get('O2Sat', 0)),
            'Temp': float(request.form.get('Temp', 0)),
            'SBP': float(request.form.get('SBP', 0)),
            'MAP': float(request.form.get('MAP', 0)),
            'DBP': float(request.form.get('DBP', 0)),
            'Resp': float(request.form.get('Resp', 0)),
            'WBC': float(request.form.get('WBC', 0)),
            'Lactate': float(request.form.get('Lactate', 0))
        }
        
        # Run prediction through ensemble (XGBoost + placeholders for CNN/LSTM)
        result = get_prediction(data)
        
        if "error" in result:
            return render_template('index.html', error=result["error"], active_page='home')
            
        # Persistence Logic (Time Series Support)
        conn = get_db_connection()
        # 1. Get or create patient
        patient = conn.execute('SELECT id FROM patients WHERE patient_uid = ?', (uid,)).fetchone()
        if not patient:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO patients (patient_uid) VALUES (?)', (uid,))
            conn.commit()
            p_id = cursor.lastrowid
        else:
            p_id = patient['id']
            
        # 2. Log Vitals & Prediction
        conn.execute('''
            INSERT INTO vital_logs (patient_id, hr, o2sat, temp, sbp, map, dbp, resp, wbc, lactate, prediction_score, prediction_label)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (p_id, data['HR'], data['O2Sat'], data['Temp'], data['SBP'], data['MAP'], data['DBP'], data['Resp'], data['WBC'], data['Lactate'], result['probability']/100, result['status']))
        conn.commit()
        conn.close()
        
        return render_template('result.html', result=result, data=data, uid=uid, heading="Assessment Report")
    except Exception as e:
        return render_template('index.html', error=f"NeoGuard Error: {str(e)}", active_page='home')

@app.route('/api/history/<uid>')
def get_history(uid):
    """Fetch time-series history for a patient."""
    conn = get_db_connection()
    patient = conn.execute('SELECT id FROM patients WHERE patient_uid = ?', (uid,)).fetchone()
    if not patient:
        conn.close()
        return jsonify({"error": "Patient UID not found"}), 404
    
    logs = conn.execute('SELECT * FROM vital_logs WHERE patient_id = ? ORDER BY timestamp ASC', (patient['id'],)).fetchall()
    conn.close()
    
    return jsonify({
        "uid": uid,
        "logs": [dict(log) for log in logs]
    })

@app.route('/upload_page')
def upload_page():
    """Bulk Data Processing Center."""
    return render_template('upload.html', active_page='upload', heading="Batch Intelligence")

@app.route('/upload', methods=['POST'])
def upload():
    """Handle batch file upload."""
    if 'file' not in request.files:
        return render_template('upload.html', error="No file segment detected", active_page='upload')
    
    file = request.files['file']
    if file.filename == '':
        return render_template('upload.html', error="No file selected", active_page='upload')
    
    if file and (file.filename.endswith('.xlsx') or file.filename.endswith('.xls') or file.filename.endswith('.csv')):
        try:
            if file.filename.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)
                
            results_df = get_batch_predictions(df)
            
            if results_df is None:
                return render_template('upload.html', error="Model calibration error.", active_page='upload')
            
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], 'neoguard_batch_results.xlsx')
            results_df.to_excel(output_path, index=False)
            table_data = results_df.to_dict(orient='records')
            
            return render_template('upload.html', table_data=table_data, download=True, active_page='upload')
        except Exception as e:
            return render_template('upload.html', error=f"Batch Error: {str(e)}", active_page='upload')
    else:
        return render_template('upload.html', error="Invalid format. Supported: .csv, .xlsx", active_page='upload')

@app.route('/download')
def download():
    path = os.path.join(app.config['UPLOAD_FOLDER'], 'neoguard_batch_results.xlsx')
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return "File not found", 404

@app.route('/settings')
def settings():
    """System Configuration & Admin."""
    return render_template('settings.html', active_page='settings', heading="System Configuration")

if __name__ == '__main__':
    app.run(debug=True, port=5050)
