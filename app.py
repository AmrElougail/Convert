import os
import subprocess
import uuid
from pathlib import Path
from flask import Flask, request, render_template, send_file, jsonify
from pdf2docx import Converter
from docx import Document
from werkzeug.utils import secure_filename
from pdf2image import convert_from_path
import pytesseract
from PIL import Image

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024

def soffice_convert(input_path: Path, target_ext: str) -> Path:
    out_dir = input_path.parent
    cmd = ['soffice', '--headless', '--convert-to', target_ext, '--outdir', str(out_dir), str(input_path)]
    subprocess.run(cmd, check=True)
    return out_dir / (input_path.stem + '.' + target_ext)

def pdf_to_docx(pdf_path: Path) -> Path:
    docx_path = pdf_path.with_suffix('.docx')
    cv = Converter(str(pdf_path))
    cv.convert(str(docx_path), start=0, end=None)
    cv.close()
    return docx_path

def docx_to_txt(docx_path: Path) -> Path:
    doc = Document(str(docx_path))
    lines = [p.text for p in doc.paragraphs]
    txt_path = docx_path.with_suffix('.txt')
    txt_path.write_text('\n'.join(lines), encoding='utf-8')
    return txt_path

def pdf_to_text_ocr(pdf_path: Path, lang: str = 'ara+eng') -> Path:
    images = convert_from_path(str(pdf_path))
    text_parts = [pytesseract.image_to_string(img, lang=lang) for img in images]
    out_txt = pdf_path.with_suffix('.txt')
    out_txt.write_text('\n'.join(text_parts), encoding='utf-8')
    return out_txt

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/convert', methods=['POST'])
def convert():
    if 'file' not in request.files:
        return jsonify({'error': 'لا يوجد ملف مرفوع'}), 400
    f = request.files['file']
    target_ext = request.form.get('target_ext', '').lower().strip()
    use_ocr = request.form.get('use_ocr') == '1'
    if target_ext.startswith('.'):
        target_ext = target_ext[1:]
    if f.filename == '':
        return jsonify({'error': 'اسم الملف فارغ'}), 400

    uid = uuid.uuid4().hex
    filename = uid + '_' + secure_filename(f.filename)
    in_path = UPLOAD_DIR / filename
    f.save(in_path)

    try:
        ext = in_path.suffix.lower().lstrip('.')
        if ext == target_ext:
            out_path = in_path
        elif ext == 'pdf' and target_ext == 'docx':
            out_path = pdf_to_docx(in_path)
        elif ext == 'pdf' and target_ext == 'txt':
            out_path = pdf_to_text_ocr(in_path) if use_ocr else soffice_convert(in_path, 'txt')
        elif ext == 'docx' and target_ext == 'txt':
            out_path = docx_to_txt(in_path)
        else:
            out_path = soffice_convert(in_path, target_ext)
        return send_file(str(out_path), as_attachment=True, download_name=out_path.name)
    except Exception as e:
        return jsonify({'error': 'فشل التحويل', 'details': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
