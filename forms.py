from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import StringField, TextAreaField, SubmitField, HiddenField, FieldList, FormField
from wtforms.form import Form
from wtforms.validators import DataRequired, Email, Optional, Length, Regexp, URL, ValidationError


PHONE_REGEX = r'^\+?[0-9\-() ]{7,20}$'

def file_size_limit(max_size_mb=2):
    """Custom validator for file size."""
    max_bytes = max_size_mb * 1024 * 1024
    def _check(form, field):
        if field.data:
            field.data.stream.seek(0, 2)
            size = field.data.stream.tell()
            field.data.stream.seek(0)
            if size > max_bytes:
                raise ValidationError(f"File size must be under {max_size_mb}MB")
    return _check


class ExperienceForm(Form):
    title = StringField(
        "Job Title",
        validators=[Optional(), Length(max=100)], # Optional here - Top level validator will enforce when needed
        render_kw={"placeholder": "e.g., Frontend Developer", "class": "form-control mb-2"}
    )
    company = StringField(
        "Company",
        validators=[Optional(), Length(max=100)],
        render_kw={"placeholder": "🏢 e.g., Infosys", "class": "form-control mb-2"}
    )
    years = StringField(
        "Years | Location",
        validators=[Optional(), Length(max=100)],
        render_kw={"placeholder": "📆 e.g., 2021 - Present | Remote / Bengaluru", "class": "form-control mb-2"}
    )
    desc = TextAreaField(
        "Description",
        validators=[Optional(), Length(max=800)],
        render_kw={
            "rows": 3,
            "placeholder": "e.g., Led frontend overhaul using React; improved performance by 40%; collaborated with cross-functional team.",
            "class": "form-control"
        }
    )


class EducationForm(FlaskForm):
    degree = StringField(
        "Degree",
        validators=[DataRequired(), Length(max=100)],
        render_kw={"placeholder":"🎓 e.g., B.Tech in Computer Science", "class":"form-control mb-2"}
    )
    institution = StringField(
        "Institution",
        validators=[DataRequired(), Length(max=150)],
        render_kw={"placeholder":"e.g., IIT Delhi / Pune University", "class":"form-control mb-2"}
    )
    years = StringField(
        "Years / Grade",
        validators=[DataRequired(), Length(max=50)],
        render_kw={"placeholder":"e.g., 2018 - 2022 | CGPA: 8.5/10", "class":"form-control"}
    )


class ProjectForm(FlaskForm):
    title = StringField(
        "Project Name",
        validators=[Length(max=150)],
        render_kw={
            "placeholder": "e.g., Resume Generator Web App",
            "class": "form-control mb-2"
        }
    )
    desc = TextAreaField(
        "Project Description",
        validators=[Optional(), Length(max=150)],
        render_kw={
            "rows": 2,
            "placeholder": "e.g., Built with Flask & Bootstrap; Live preview, PDF download...",
            "class": "form-control"
        }
    )


class CertificateForm(FlaskForm):
    cert_name = StringField(
        "Certificate Name and Issuer",
        validators=[Length(max=200)],
        render_kw={
            "placeholder": "e.g., AWS Certified Developer by Amazon / Udemy",
            "class": "form-control mb-2"
        }
    )


class ResumeForm(FlaskForm):

    template = HiddenField("Template")

    # Personal Info section
    name = StringField(
        'Full Name',
        validators=[DataRequired(), Length(max=80)],
        render_kw={"placeholder":"🧑 e.g., Tony Stark", "class": "form-control"}
    )
    job_title = StringField(
        'Job Title',
        validators=[DataRequired(), Length(max=80)],
        render_kw={"placeholder": "💼 e.g., Frontend Developer", "class": "form-control"}
    )
    location = StringField(
        'Location',
        validators=[Length(max=100)],
        render_kw={"placeholder": "📍 e.g., Mumbai, India", "class": "form-control"}
    )
    phone = StringField(
        'Phone',
        validators=[DataRequired(), Regexp(PHONE_REGEX, message="Enter a valid phone number.")],
        render_kw={"placeholder": "📞 +91-9876543210", "class": "form-control"}
    )
    email = StringField(
        'Email',
        validators=[DataRequired(), Email()],
        render_kw={"placeholder":"✉️ you@example.com", "class": "form-control", "autocomplete": "email"}
    )
    linkedin = StringField(
        'LinkedIn',
        validators=[DataRequired(message="LinkedIn is required."), URL(message="Enter a valid URL (https://...)")],
        render_kw={"placeholder": "🔗 https://linkedin.com/in/yourprofile", "class": "form-control"}
    )

    # Profile image (Only for template4)
    profile_image = FileField(
        "Profile Image",
        validators=[Optional(), FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!'), file_size_limit(2)],
        render_kw={"class":"form-control"}
    )

    # Profile Summary
    summary = TextAreaField(
        "Profile Summary",
        validators=[DataRequired(message="This field is required."), Length(max=500)],
        render_kw={
            "rows":3,
            "placeholder": "e.g., Passionate backend developer with 3+ years experience building scalable web apps using Flask and PostgreSQL. Strong believer in clean code and continuous learning.",
            "class":"form-control"
        }
    )

    skills = StringField(
        "Skills (comma-separated)",
        validators=[DataRequired(message="Please enter at least one skill.")],
        render_kw={
            "placeholder": "🧠 Languages: Python, Java | Frontend: HTML, React | Tools: Git, Docker",
            "class": "form-control"
        }
    )

    experience = FieldList(FormField(ExperienceForm), min_entries=0, max_entries=3)

    education = FieldList(FormField(EducationForm), min_entries=1, max_entries=3)

    projects = FieldList(FormField(ProjectForm), min_entries=1, max_entries=3)

    certifications = FieldList(FormField(CertificateForm),min_entries=1, max_entries=5)

    # Submit Button
    submit = SubmitField('Preview Resume', render_kw={"class": "btn-btn-dark"})

    @property
    def required_fields(self):
        """Return a set of field names that are truly required (DataRequired)."""
        required = set()
        for name, field in self._fields.items():
            for v in field.validators:
                if isinstance(v, (DataRequired,)):
                    required.add(name)
        return required

    # ---------------- conditional validator for experience ----------------
    def validate_location(self, field):
        required_templates = ["template1", "template4", "template6"]

        # If the chosen template requires location but user left it empty
        if self.template.data in required_templates:
            if not field.data or not field.data.strip():
                raise ValidationError("📍 Location is required for this resume template.")

        # If the template doesn’t require location, allow empty
        if self.template.data not in required_templates and not field.data:
            field.data = None

    def validate_projects(self, field):
        if self.template.data != "template3":  # only skip for template3
            has_project = any(p.title.data and p.desc.data for p in field)
            if not has_project:
                raise ValidationError("💡 At least one project is required for this resume template.")

    def validate_certifications(self, field):
        if self.template.data not in ["template4", "template5", "template6"]:
            has_cert = any(c.cert_name.data for c in field)
            if not has_cert:
                raise ValidationError("📜 At least one certification is required for this resume template.")

    def validate_experience(self, field):
        """
            For each entry in the FieldList:
            - If every inner field is empty -> ignore (user left it blank).
            - If any inner field has content -> require all fields to be present.
            When required fields are missing, append per-field errors and raise ValidationError
            so the form shows the errors and rejects the submit.
        """
        for idx, subform in enumerate(field.entries):
            # access each inner field's .data safely, strip whitespace
            title = (getattr(subform, "title").data or "").strip()
            company = (getattr(subform, "company").data or "").strip()
            years = (getattr(subform, "years").data or "").strip()
            desc = (getattr(subform, "desc").data or "").strip()

            # if truly empty (all fields empty) -> user didn't provide this entry; skip validation
            if not (title or company or years or desc):
                continue

            # otherwise at least one field has data -> require all fields
            missing = []
            if not title:
                subform.title.errors.append("This field is required.")
                missing.append("title")
            if not company:
                subform.company.errors.append("This field is required.")
                missing.append("company")
            if not years:
                subform.years.errors.append("This field is required.")
                missing.append("years")
            if not desc:
                subform.desc.errors.append("This field is required.")
                missing.append("description")

            if missing:
                # raise to mark the whole FieldList invalid (we already appended per-field errors)
                raise ValidationError(f"Please complete or remove partially filled experience entry #{idx + 1}.")