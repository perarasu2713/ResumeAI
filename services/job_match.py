"""
Offline Job Match (no AI).

Inspired by Jobscan's match report: skills are found in the job
description with a built-in skills library (with common aliases),
split into required and nice-to-have by the sentence they appear
in, and compared with the candidate's profile and resume.

Because it runs locally it is instant, free and works even when
the Gemini quota is used up.
"""

import re


SKILL_LIBRARY = {
    "Programming languages": {
        "Python": ["python", "python3"], "Java": ["java"], "JavaScript": ["javascript", "js", "es6"],
        "TypeScript": ["typescript", "ts"], "C": ["c language", "c programming"], "C++": ["c++", "cpp"],
        "C#": ["c#", "c sharp"], "Go": ["golang", "go lang"], "Rust": ["rust"], "Kotlin": ["kotlin"],
        "Swift": ["swift"], "PHP": ["php"], "Ruby": ["ruby"], "R": ["r language", "r programming"],
        "Scala": ["scala"], "Dart": ["dart"], "Bash": ["bash", "shell scripting", "shell script"],
        "SQL": ["sql"], "MATLAB": ["matlab"],
    },
    "Web & frameworks": {
        "HTML": ["html", "html5"], "CSS": ["css", "css3"], "React": ["react", "reactjs", "react.js"],
        "Angular": ["angular", "angularjs"], "Vue": ["vue", "vuejs", "vue.js"], "Next.js": ["next.js", "nextjs"],
        "Node.js": ["node.js", "nodejs", "node"], "Express": ["express", "express.js", "expressjs"],
        "Django": ["django"], "Flask": ["flask"], "FastAPI": ["fastapi"], "Streamlit": ["streamlit"],
        "Spring Boot": ["spring boot", "springboot", "spring"], "Bootstrap": ["bootstrap"],
        "Tailwind CSS": ["tailwind", "tailwindcss"], "REST APIs": ["rest api", "rest apis", "restful", "rest"],
        "GraphQL": ["graphql"], "Android": ["android"], "Flutter": ["flutter"], "React Native": ["react native"],
        "jQuery": ["jquery"], ".NET": [".net", "dotnet", "asp.net"],
    },
    "Data & AI": {
        "Machine Learning": ["machine learning", "ml"], "Deep Learning": ["deep learning"],
        "NLP": ["nlp", "natural language processing"], "Computer Vision": ["computer vision", "opencv"],
        "Generative AI": ["generative ai", "genai", "llm", "llms", "large language models"],
        "Pandas": ["pandas"], "NumPy": ["numpy"], "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
        "TensorFlow": ["tensorflow"], "PyTorch": ["pytorch"], "Keras": ["keras"],
        "Data Analysis": ["data analysis", "data analytics"], "Data Visualization": ["data visualization", "data visualisation"],
        "Power BI": ["power bi", "powerbi"], "Tableau": ["tableau"], "Excel": ["excel", "ms excel", "microsoft excel"],
        "Statistics": ["statistics", "statistical"], "Matplotlib": ["matplotlib"], "Spark": ["spark", "pyspark", "apache spark"],
        "ETL": ["etl"], "Hadoop": ["hadoop"],
    },
    "Databases": {
        "MySQL": ["mysql"], "PostgreSQL": ["postgresql", "postgres"], "MongoDB": ["mongodb", "mongo"],
        "SQLite": ["sqlite"], "Oracle": ["oracle"], "Redis": ["redis"], "Firebase": ["firebase"],
        "SQL Server": ["sql server", "mssql"], "NoSQL": ["nosql"], "DBMS": ["dbms", "database management"],
    },
    "Cloud & DevOps": {
        "AWS": ["aws", "amazon web services"], "Azure": ["azure"], "Google Cloud": ["gcp", "google cloud"],
        "Docker": ["docker"], "Kubernetes": ["kubernetes", "k8s"], "CI/CD": ["ci/cd", "cicd", "continuous integration"],
        "Jenkins": ["jenkins"], "GitHub Actions": ["github actions"], "Linux": ["linux", "unix"],
        "Terraform": ["terraform"], "Nginx": ["nginx"], "Cloud Computing": ["cloud computing", "cloud basics", "cloud"],
        "Microservices": ["microservices", "microservice"],
    },
    "Tools & practices": {
        "Git": ["git"], "GitHub": ["github"], "GitLab": ["gitlab"], "Jira": ["jira"], "Postman": ["postman"],
        "VS Code": ["vs code", "vscode", "visual studio code"], "Figma": ["figma"], "Agile": ["agile", "scrum"],
        "Unit Testing": ["unit testing", "unit tests", "pytest", "junit"], "Testing": ["testing", "qa", "quality assurance"],
        "OOP": ["oop", "object-oriented", "object oriented"], "Data Structures": ["data structures", "dsa"],
        "Algorithms": ["algorithms"], "System Design": ["system design"], "API Integration": ["api integration", "third-party apis"],
        "Debugging": ["debugging", "troubleshooting"], "SDLC": ["sdlc", "software development life cycle"],
        "Networking": ["networking", "tcp/ip"], "Cybersecurity": ["cybersecurity", "cyber security", "information security"],
    },
    "Soft skills": {
        "Communication": ["communication", "communicate"], "Teamwork": ["teamwork", "team work", "collaboration", "collaborative"],
        "Problem Solving": ["problem solving", "problem-solving"], "Leadership": ["leadership"],
        "Time Management": ["time management"], "Critical Thinking": ["critical thinking", "analytical thinking", "analytical skills"],
        "Adaptability": ["adaptability", "adaptable"], "Attention to Detail": ["attention to detail"],
        "Presentation": ["presentation skills", "presenting"], "Customer Focus": ["customer focus", "client-facing", "customer service"],
    },
}

# Short or ambiguous aliases count only in this exact spelling, so
# "rest" in "rest of the team" is not read as REST APIs.
EXACT_CASE_ALIASES = {
    "rest": "REST", "ml": "ML", "qa": "QA", "dsa": "DSA", "ts": "TS", "js": "JS",
    "node": "Node", "spring": "Spring", "oracle": "Oracle", "swift": "Swift",
    "ruby": "Ruby", "rust": "Rust", "dart": "Dart", "express": "Express", "agile": "Agile",
}

PREFERRED_MARKERS = re.compile(
    r"nice to have|good to have|preferred|is a plus|are a plus|a plus|bonus|optional|desirable|added advantage|advantage",
    re.IGNORECASE,
)

CATEGORY_OF = {skill: category for category, skills in SKILL_LIBRARY.items() for skill in skills}


def _alias_pattern(alias):
    return r"(?<![A-Za-z0-9+#.])" + re.escape(alias) + r"(?![A-Za-z0-9+#])"


def find_skills(text):
    """Canonical skill names mentioned in the text, in library order."""

    text = text or ""
    found = []

    for skills in SKILL_LIBRARY.values():
        for skill, aliases in skills.items():
            for alias in aliases:
                if alias in EXACT_CASE_ALIASES:
                    hit = re.search(_alias_pattern(EXACT_CASE_ALIASES[alias]), text)
                else:
                    hit = re.search(_alias_pattern(alias), text, flags=re.IGNORECASE)

                if hit:
                    found.append(skill)
                    break

    return found


def _sentences(text):
    return [s for s in re.split(r"(?<=[.!?;])\s+|\n+", text or "") if s.strip()]


def job_requirements(job_description):
    """Split job skills into required and nice-to-have, by the sentence they appear in."""

    required, preferred = [], []
    preferred_section = False

    for sentence in _sentences(job_description):
        if PREFERRED_MARKERS.search(sentence):
            preferred_section = True
        elif re.search(r"\b(required|requirements|must have|must-have|mandatory|responsibilities|qualifications)\b", sentence, re.IGNORECASE):
            preferred_section = False

        target = preferred if preferred_section or PREFERRED_MARKERS.search(sentence) else required

        for skill in find_skills(sentence):
            if skill not in required and skill not in preferred:
                target.append(skill)

    return required, preferred


def profile_text(profile):
    """All candidate evidence in the profile as one text."""

    profile = profile or {}
    parts = [profile.get(field, "") for field in ("technical_skills", "tools", "soft_skills", "summary", "headline")]

    for section in ("experience", "projects", "certifications", "achievements", "education"):
        for entry in profile.get(section) or []:
            if isinstance(entry, dict):
                parts.extend(str(value) for value in entry.values() if isinstance(value, str))

    return "\n".join(str(p) for p in parts if p)


def experience_requirements(job_description):
    """Years of experience and degree requirements mentioned in the job."""

    notes = []
    text = job_description or ""

    years = re.search(r"(\d+)\s*\+?\s*(?:-\s*\d+\s*)?(?:years?|yrs?)", text, re.IGNORECASE)
    if years:
        notes.append(f"Asks for about {years.group(1)}+ years of experience.")

    if re.search(r"\b(b\.?\s?tech|b\.?e\.?|bachelor'?s?|degree|graduate|m\.?tech|master'?s?)\b", text, re.IGNORECASE):
        notes.append("Mentions a degree requirement.")

    if re.search(r"\b(fresher|freshers|entry[- ]level|intern|internship|graduate trainee|0\s*-\s*1\s*years?)\b", text, re.IGNORECASE):
        notes.append("Open to freshers or interns.")

    return notes


def match_job(job_description, profile, resume_text=""):
    """Offline match report between a job and the candidate."""

    if not (job_description or "").strip():
        raise ValueError("Please paste a job description.")

    required, preferred = job_requirements(job_description)

    candidate = set(find_skills(profile_text(profile)))
    in_resume = set(find_skills(resume_text)) if resume_text else set()
    have = candidate | in_resume

    def split(skills):
        return [s for s in skills if s in have], [s for s in skills if s not in have]

    matched_required, missing_required = split(required)
    matched_preferred, missing_preferred = split(preferred)

    # Required skills count four times as much as nice-to-have ones.
    total = 4 * len(required) + len(preferred)
    earned = 4 * len(matched_required) + len(matched_preferred)
    score = round(earned / total * 100) if total else 0

    not_in_resume = sorted(s for s in matched_required + matched_preferred if resume_text and s not in in_resume)

    return {
        "score": score,
        "required": required,
        "preferred": preferred,
        "matched_required": matched_required,
        "missing_required": missing_required,
        "matched_preferred": matched_preferred,
        "missing_preferred": missing_preferred,
        "not_in_resume": not_in_resume,
        "extra_skills": sorted(have - set(required) - set(preferred), key=lambda s: (CATEGORY_OF.get(s, ""), s)),
        "notes": experience_requirements(job_description),
        "categories": {
            category: [s for s in required + preferred if CATEGORY_OF.get(s) == category]
            for category in SKILL_LIBRARY
            if any(CATEGORY_OF.get(s) == category for s in required + preferred)
        },
    }
