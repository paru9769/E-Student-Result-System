from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pandas as pd
import os
import numpy as np

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'xlsx', 'xls'}

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def clean_dataframe(df):
    """Clean DataFrame by replacing NaN values with empty strings"""
    return df.fillna('').replace({np.nan: '', 'nan': '', 'NaN': '', None: ''})

def get_default_columns():
    """Return default column structure"""
    return [
        'rollNumber', 'name', 'class', 'dob', 'fatherName', 
        'address', 'Mathematics', 'Science', 'English', 
        'Nepali', 'Social'
    ]

def ensure_columns(df):
    """Ensure all default columns exist in DataFrame"""
    default_columns = get_default_columns()
    for col in default_columns:
        if col not in df.columns:
            df[col] = ''
    # Reorder columns
    existing_cols = [col for col in default_columns if col in df.columns]
    extra_cols = [col for col in df.columns if col not in default_columns]
    return df[existing_cols + extra_cols]

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    # Serve static files
    return send_from_directory('.', filename)

@app.route('/list_files')
def list_files():
    try:
        files = []
        for filename in os.listdir(UPLOAD_FOLDER):
            if allowed_file(filename):
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                try:
                    df = pd.read_excel(filepath)
                    files.append({
                        'name': filename,
                        'size': os.path.getsize(filepath),
                        'students': len(df),
                        'modified': os.path.getmtime(filepath)
                    })
                except Exception as e:
                    print(f"Error reading {filename}: {e}")
        
        return jsonify({
            'success': True,
            'files': files
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/load/<filename>')
def load_file(filename):
    try:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': f'File {filename} not found'
            }), 404
        
        # Read Excel file
        df = pd.read_excel(filepath)
        
        # Clean NaN values and ensure columns
        df = clean_dataframe(df)
        df = ensure_columns(df)
        
        # Convert to list of dictionaries
        data = df.to_dict('records')
        
        return jsonify({
            'success': True,
            'data': data,
            'filename': filename,
            'count': len(data),
            'columns': list(df.columns)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file part'
            }), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No selected file'
            }), 400
        
        if not allowed_file(file.filename):
            return jsonify({
                'success': False,
                'error': 'File type not allowed. Only .xlsx and .xls files are allowed.'
            }), 400
        
        # Save the file
        filename = file.filename
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # Read and clean the file
        df = pd.read_excel(filepath)
        df = clean_dataframe(df)
        df = ensure_columns(df)
        df.to_excel(filepath, index=False)  # Save with proper columns
        
        return jsonify({
            'success': True,
            'message': f'File uploaded successfully with {len(df)} student records',
            'filename': filename,
            'count': len(df)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/save/<filename>', methods=['POST'])
def save_file(filename):
    try:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': f'File {filename} not found'
            }), 404
        
        # Get data from request
        data = request.json.get('data')
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        # Convert back to DataFrame
        df = pd.DataFrame(data)
        
        # Clean NaN values and ensure columns
        df = clean_dataframe(df)
        df = ensure_columns(df)
        
        # Save to Excel
        df.to_excel(filepath, index=False)
        
        return jsonify({
            'success': True,
            'message': f'File {filename} saved successfully with {len(df)} records'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/add_student/<filename>', methods=['POST'])
def add_student(filename):
    try:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': f'File {filename} not found'
            }), 404
        
        # Get student data from request
        student_data = request.json.get('student')
        
        if not student_data:
            return jsonify({
                'success': False,
                'error': 'No student data provided'
            }), 400
        
        # Read current data
        df = pd.read_excel(filepath)
        df = clean_dataframe(df)
        df = ensure_columns(df)
        
        # Convert to list
        data = df.to_dict('records')
        
        # Add new student
        data.append(student_data)
        
        # Save back to Excel
        df = pd.DataFrame(data)
        df = ensure_columns(df)
        df.to_excel(filepath, index=False)
        
        return jsonify({
            'success': True,
            'message': f'Student added successfully. Total records: {len(data)}',
            'count': len(data)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/update_student/<filename>/<int:student_index>', methods=['PUT'])
def update_student(filename, student_index):
    try:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': f'File {filename} not found'
            }), 404
        
        # Get updated student data from request
        updated_data = request.json.get('student')
        
        if not updated_data:
            return jsonify({
                'success': False,
                'error': 'No student data provided'
            }), 400
        
        # Read current data
        df = pd.read_excel(filepath)
        df = clean_dataframe(df)
        df = ensure_columns(df)
        data = df.to_dict('records')
        
        # Check if index is valid
        if student_index < 0 or student_index >= len(data):
            return jsonify({
                'success': False,
                'error': 'Invalid student index'
            }), 400
        
        # Update the student
        data[student_index] = updated_data
        
        # Save back to Excel
        df = pd.DataFrame(data)
        df = ensure_columns(df)
        df.to_excel(filepath, index=False)
        
        return jsonify({
            'success': True,
            'message': f'Student updated successfully.'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/delete_student/<filename>/<int:student_index>', methods=['DELETE'])
def delete_student(filename, student_index):
    try:
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        
        if not os.path.exists(filepath):
            return jsonify({
                'success': False,
                'error': f'File {filename} not found'
            }), 404
        
        # Read current data
        df = pd.read_excel(filepath)
        df = clean_dataframe(df)
        df = ensure_columns(df)
        data = df.to_dict('records')
        
        # Check if index is valid
        if student_index < 0 or student_index >= len(data):
            return jsonify({
                'success': False,
                'error': 'Invalid student index'
            }), 400
        
        # Get student name for message
        student_name = data[student_index].get('name', 'Unknown')
        
        # Remove the student
        del data[student_index]
        
        # Save back to Excel
        df = pd.DataFrame(data)
        df = ensure_columns(df)
        df.to_excel(filepath, index=False)
        
        return jsonify({
            'success': True,
            'message': f'Student "{student_name}" deleted successfully. {len(data)} records remaining.'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/create_template')
def create_template():
    """Create an empty Excel template with proper columns"""
    try:
        # Create DataFrame with default columns
        columns = get_default_columns()
        
        # Add sample student
        sample_data = [{
            'rollNumber': '101',
            'name': 'Sample Student',
            'class': '10',
            'dob': '2005-01-15',
            'fatherName': 'Sample Father',
            'address': 'Sample Address',
            'Mathematics': 85,
            'Science': 78,
            'English': 92,
            'Nepali': 88,
            'Social': 76
        }]
        
        df = pd.DataFrame(sample_data, columns=columns)
        
        # Save template
        template_path = os.path.join(UPLOAD_FOLDER, 'student_template.xlsx')
        df.to_excel(template_path, index=False)
        
        return jsonify({
            'success': True,
            'message': 'Template created successfully',
            'file': 'student_template.xlsx',
            'path': template_path
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("=" * 60)
    print("Shree Chautara Secondary School Result System")
    print("=" * 60)
    print(f"Main Application: http://localhost:5000")
    print(f"Upload folder: {os.path.abspath(UPLOAD_FOLDER)}")
    print("\nAvailable endpoints:")
    print("  GET  /                         - Main application")
    print("  GET  /list_files               - List uploaded Excel files")
    print("  GET  /load/<file>              - Load specific Excel file")
    print("  POST /upload                   - Upload new Excel file")
    print("  POST /save/<file>              - Save updated data to Excel")
    print("  POST /add_student/<file>       - Add new student")
    print("  PUT  /update_student/<file>/<index> - Update student")
    print("  DELETE /delete_student/<file>/<index> - Delete student")
    print("  GET  /create_template          - Create empty template")
    print("\nFeatures:")
    print("  • Complete student management (CRUD operations)")
    print("  • Automatic column standardization")
    print("  • Data validation and cleaning")
    print("  • Real-time updates")
    print("=" * 60)
    
    # Check for upload folder
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
        print(f"Created upload folder: {UPLOAD_FOLDER}")
    
    print("\nStarting server...")
    app.run(debug=True, host='0.0.0.0', port=5000)