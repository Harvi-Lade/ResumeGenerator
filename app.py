from flask import Flask, render_template, request, send_file, redirect, flash, url_for
from flask_sqlalchemy import SQLAlchemy
from flask import after_this_request
from flask_wtf.csrf import CSRFProtect
from flask_mail import Mail
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from forms import ResumeForm
from werkzeug.utils import secure_filename
from pdf_generator import generate_pdf_from_html
from datetime import datetime
from config import Config
import json
import os
import uuid
import tempfile
import shutil


# app = Flask(__name__)
app = Flask(__name__, template_folder='templates', static_folder='static')
app.config.from_object(Config)

csrf = CSRFProtect(app)
db = SQLAlchemy(app)
mail = Mail(app)
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# ---- Flask-Limiter setup ----
limiter = Limiter(
    key_func=get_remote_address,  # rate limit per IP
    app=app,
    default_limits=[]
)


class Contacts(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(20), nullable=False)
    phone_no = db.Column(db.String(12), nullable=False)
    msg = db.Column(db.String(300), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow())

    def __repr__(self):
        return f"{self.sno} - {self.name}"


@app.route('/')
def home():
    return render_template("index.html")


@app.route('/contact', methods=["GET", "POST"])
@limiter.limit("2 per minute;5 per day")
def contact():
    if request.method == 'POST':

        # Honeypot check
        if request.form.get('website'):
            flash("Spam detected!", "danger")
            return redirect(url_for('contact'))

        try:
            name = request.form.get('name')
            email = request.form.get('email')
            phone = request.form.get('phone_no')
            message = request.form.get('msg')

            # Basic validation (extra safety server-side)
            if not name or not email or not message:
                flash("All required fields must be filled.", "danger")
                return redirect(url_for('contact'))

            entry = Contacts(name=name, email=email, phone_no=phone, msg=message, date=datetime.now())
            db.session.add(entry)
            db.session.commit()

            mail.send_message(
                subject=f'New Message from {name}',
                sender=email,
                recipients=['ladeharvi2113@gmail.com'],
                body=f"{message}\nPhone: {phone}"
            )
            flash("Thanks for reaching out! We'll get back to you soon.", "success")

        except Exception as e:
            app.logger.error(f"Contact form error: {e}")
            flash("Oops! Something went wrong while sending your message. Please try again later.", "danger")

    return render_template("contact.html")


@app.errorhandler(429)
def ratelimit_handler(e):
    flash("⏳ Too many attempts! Please try again later.", "warning")
    return redirect(url_for('contact'))


@app.route("/form", methods=["GET", "POST"])
def form():
    # template chosen via url_form()
    selected_template = request.args.get("template", "template1")

    template_names = {
        "template1": "ATS Friendly Resume",
        "template2": "Hybrid Resume",
        "template3": "Chronological Resume",
        "template4": "Creative Resume",
        "template5": "Targeted Resume",
        "template6": "Modern Professional Resume",
    }

    chosen_template = template_names.get(selected_template, "Resume")

    form = ResumeForm()

    # Pre-fill only on GET
    if request.method == "GET":
        form.template.data = selected_template

    if form.validate_on_submit():

        # Build the data that your existing resume templates expect
        data = {
            "name": form.name.data.strip(),
            "job_title": form.job_title.data.strip(),
            # "location": form.location.data.strip() if form.location.data else None,
            "location": form.location.data.strip() if form.location.data and form.location.data.strip() else None,

            "phone": form.phone.data.strip(),
            "email": form.email.data.strip(),
            "linkedin": form.linkedin.data.strip(),
            "summary": form.summary.data.strip() if form.summary.data else "",
            "skills": [s.strip() for s in form.skills.data.split(",") if s.strip()],
            "experience": [
                {
                    "title": exp_form.title.data.strip(),
                    "company": exp_form.company.data.strip(),
                    "years": exp_form.years.data.strip(),
                    # split description by ; into bullet points
                    "desc": [d.strip() for d in exp_form.desc.data.split(";") if d.strip()]
                }
                for exp_form in form.experience
                if exp_form.title.data and exp_form.company.data and exp_form.years.data and exp_form.desc.data
            ],
            "education": [
                {
                    "degree": edu_form.degree.data.strip(),
                    "institution": edu_form.institution.data.strip(),
                    "years": edu_form.years.data.strip()
                }
                for edu_form in form.education
                if edu_form.degree.data and edu_form.institution.data and edu_form.years.data
            ],
            "projects": [
                {
                    "title": proj_form.title.data.strip(),
                    "desc": proj_form.desc.data.strip()
                }
                for proj_form in form.projects
                if proj_form.title.data and proj_form.desc.data
            ],
            "certifications": [
                {
                    "cert_name": cert_form.cert_name.data.strip()
                }
                for cert_form in form.certifications
                if cert_form.cert_name.data
            ]
        }

        # Handle profile image only if uploaded and template4
        if form.template.data == "template4" and form.profile_image.data:
            filename = secure_filename(form.profile_image.data.filename)
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            form.profile_image.data.save(filepath)
            data["profile_image"] = f"uploads/{filename}" # relative to /static/
        else:
            data["profile_image"] = None

        return render_template(
            f"resume_templates/preview_{selected_template}.html",
            data=data,
            template=selected_template,
            pdf_mode=False,
        )

    return render_template("form.html", form=form, template=selected_template, chosen_template=chosen_template)


@app.route("/download", methods=["POST"])
def download_pdf():
    payload = json.loads(request.form["payload"])
    template = request.form.get("template", "template1")

    user_name = payload.get("name", "resume").replace(" ", "_").lower()

    # Create temp folder
    temp_dir = tempfile.mkdtemp()

    # Save resume data to temp file
    uid = str(uuid.uuid4())
    json_path = os.path.join(temp_dir, f"{uid}.json")
    pdf_path = os.path.join(temp_dir, f"{user_name}_{uid}.pdf")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"data": payload, "template": template}, f)

    # Preview route expects this
    temp_data_path = f"temp_data/{uid}.json"
    os.makedirs("temp_data", exist_ok=True)
    shutil.copy(json_path, temp_data_path)

    # Render PDF
    preview_url = f"http://localhost:5000/temp_preview/{uid}"
    generate_pdf_from_html(preview_url, pdf_path)

    @after_this_request
    def cleanup(response):
        try:
            shutil.rmtree(temp_dir)  # Deletes all temp files
            os.remove(temp_data_path)  # Delete the copy
            if not os.listdir("temp_data"):
                os.rmdir("temp_data")  # Remove folder if empty
        except Exception as e:
            print(f"Cleanup failed: {e}")
        return response

    return send_file(pdf_path, as_attachment=True, download_name=f"{user_name}_resume.pdf")


@app.route("/templates")
def choose_template():
    return render_template("templates.html")


@app.route("/template/<int:template_id>")
def preview_template(template_id):
    template_file = f"resume_templates/preview_template{template_id}.html"
    return render_template(template_file)


@app.route("/temp_preview/<uid>")
def temp_preview(uid):
    """Temporary preview for PDF generation"""
    path = f"temp_data/{uid}.json"
    if not os.path.exists(path):
        return "Not found", 404

    with open(path, "r") as f:
        temp = json.load(f)

    data = temp["data"]
    template = temp["template"]

    return render_template(f"resume_templates/preview_{template}.html", data=data, template=template, pdf_mode=True)


if __name__ == "__main__":
    app.run(debug=True)