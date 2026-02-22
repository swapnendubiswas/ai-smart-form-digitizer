from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import os
import uuid
import pytesseract
import cv2
import numpy as np
from pdf2image import convert_from_path

# ----------------------------
# IMPORTANT PATHS
# ----------------------------
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

POPPLER_PATH = r"C:\Users\91707\Downloads\Release-25.12.0-0\poppler-25.12.0\Library\bin"

app = Flask(__name__, static_folder="../frontend", static_url_path="/")
CORS(app)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ----------------------------
# Serve Frontend
# ----------------------------
@app.route("/")
def serve_frontend():
    return send_from_directory(app.static_folder, "index.html")


# ----------------------------
# Extract Fields (PDF + Image)
# ----------------------------
@app.route("/extract-fields", methods=["POST"])
def extract_fields():

    file = request.files.get("file")

    if not file:
        return jsonify({"error": "No file uploaded"}), 400

    unique_filename = str(uuid.uuid4()) + "_" + file.filename
    filepath = os.path.join(UPLOAD_FOLDER, unique_filename)
    file.save(filepath)

    # 🔥 Handle PDF or Image
    try:
        if file.filename.lower().endswith(".pdf"):
            pages = convert_from_path(filepath, poppler_path=POPPLER_PATH)
            image = cv2.cvtColor(np.array(pages[0]), cv2.COLOR_RGB2BGR)
        else:
            image = cv2.imread(filepath)
    except Exception as e:
        print("FILE READ ERROR:", e)
        return jsonify({"error": "File processing failed"}), 400

    if image is None:
        return jsonify({"error": "Image could not be read"}), 400

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)

    lines = {}

    # Group by line
    for i in range(len(data["text"])):
        text = data["text"][i].strip()

        if not text:
            continue

        try:
            conf = int(float(data["conf"][i]))
        except:
            conf = -1

        if conf < 40:
            continue

        line_num = data["line_num"][i]

        if line_num not in lines:
            lines[line_num] = []

        lines[line_num].append({
            "text": text,
            "conf": conf,
            "left": data["left"][i],
            "top": data["top"][i],
            "width": data["width"][i],
            "height": data["height"][i]
        })

    extracted_fields = []

    keywords = [
        "name", "date", "birth", "email", "phone",
        "nationality", "address", "city", "state",
        "postal", "country", "degree", "institution",
        "year", "grade", "company", "position",
        "duration", "signature"
    ]

    for line in lines.values():

        words = [w["text"] for w in line]
        line_text = " ".join(words)
        lower_line = line_text.lower()

        avg_conf = int(sum([w["conf"] for w in line]) / len(line))

        # Case 1: Label: Value
        if ":" in line_text:
            parts = line_text.split(":")
            if len(parts) >= 2:
                extracted_fields.append({
                    "label": parts[0].strip(),
                    "value": parts[1].strip(),
                    "confidence": avg_conf
                })

        # Case 2: Keyword fallback
        else:
            for keyword in keywords:
                if keyword in lower_line:
                    extracted_fields.append({
                        "label": line_text.strip(),
                        "value": "",
                        "confidence": avg_conf
                    })
                    break

    return jsonify({"fields": extracted_fields})


# ----------------------------
# Generate PDF
# ----------------------------
@app.route("/generate-pdf", methods=["POST"])
def generate_pdf():

    data = request.json

    if not data:
        return jsonify({"error": "No data received"}), 400

    unique_id = str(uuid.uuid4())
    pdf_path = os.path.join(OUTPUT_FOLDER, f"{unique_id}.pdf")

    c = canvas.Canvas(pdf_path, pagesize=A4)

    y_position = 800

    for key, value in data.items():
        c.drawString(100, y_position, f"{key.title()}: {value}")
        y_position -= 30

    c.save()

    return send_file(pdf_path, as_attachment=True, download_name="filled_form.pdf")


if __name__ == "__main__":
    app.run(debug=True)
