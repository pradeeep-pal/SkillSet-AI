import os
from pypdf import PdfReader
from werkzeug.utils import secure_filename


def allowed_file(filename, allowed_extensions={"pdf"}):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def save_uploaded_resume(file_storage, upload_folder, user_id):
    filename = secure_filename(file_storage.filename)
    unique_name = f"user_{user_id}_{filename}"
    filepath = os.path.join(upload_folder, unique_name)
    file_storage.save(filepath)
    return unique_name, filepath


def extract_text_from_pdf(filepath):
    try:
        reader = PdfReader(filepath)
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
        return "\n".join(pages_text).strip()
    except Exception as e:
        print(f"[PDF Extract Error]: {e}")
        return ""
