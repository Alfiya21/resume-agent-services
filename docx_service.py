"""
DOCX Generation Microservice
Converts resume markdown to a clean, ATS-safe Word document.

Deploy: Cloud Run, Render, Railway, or any Python host.
Endpoint called by n8n workflow for DOCX output.

Setup:
    pip install flask python-docx markdown beautifulsoup4 --break-system-packages
    python docx_service.py
"""

from flask import Flask, request, send_file, jsonify
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import markdown as md
from bs4 import BeautifulSoup
import io
import re

app = Flask(__name__)


def set_margins(doc, inches=0.4):
    for section in doc.sections:
        section.top_margin = Inches(inches)
        section.bottom_margin = Inches(inches)
        section.left_margin = Inches(inches)
        section.right_margin = Inches(inches)


def add_styled_heading(doc, text, level):
    if level == 1:
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(16)
        p.paragraph_format.space_after = Pt(2)
    elif level == 2:
        p = doc.add_paragraph()
        run = p.add_run(text.upper())
        run.bold = True
        run.font.size = Pt(11.5)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        # underline-style border simulated with bottom border on paragraph
        pPr = p._p.get_or_add_pPr()
        pBdr = pPr.makeelement('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pBdr')
        bottom = pPr.makeelement('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}bottom')
        bottom.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val', 'single')
        bottom.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}sz', '6')
        bottom.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}color', '333333')
        pBdr.append(bottom)
        pPr.append(pBdr)
    else:
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(10.5)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)


def markdown_to_docx(markdown_text):
    doc = Document()
    set_margins(doc)

    # Set default font for the whole doc
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(10.5)

    html = md.markdown(markdown_text)
    soup = BeautifulSoup(html, 'html.parser')

    for element in soup.children:
        if element.name == 'h1':
            add_styled_heading(doc, element.get_text(), 1)
        elif element.name == 'h2':
            add_styled_heading(doc, element.get_text(), 2)
        elif element.name == 'h3':
            add_styled_heading(doc, element.get_text(), 3)
        elif element.name == 'p':
            text = element.get_text()
            if text.strip():
                p = doc.add_paragraph(text)
                p.paragraph_format.space_after = Pt(2)
        elif element.name == 'ul':
            for li in element.find_all('li', recursive=False):
                p = doc.add_paragraph(li.get_text(), style='List Bullet')
                p.paragraph_format.space_after = Pt(1)
        elif element.name == 'hr':
            doc.add_paragraph('_' * 60)

    return doc


@app.route('/generate', methods=['POST'])
def generate():
    try:
        data = request.get_json()
        markdown_text = data.get('markdown')
        filename = data.get('filename', 'resume.docx')

        if not markdown_text:
            return jsonify({'error': 'markdown field is required'}), 400

        doc = markdown_to_docx(markdown_text)

        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            as_attachment=True,
            download_name=filename,
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 8081))
    app.run(host='0.0.0.0', port=port)
