"""Fictional resume fixtures shared by template and export tests."""

SAMPLE_RESUME = """# Aarav Sharma
Chennai, India | +91 98765 43210 | aarav.sharma@example.com
linkedin.com/in/aarav-example | github.com/aarav-example

## PROFESSIONAL SUMMARY
B.Tech student building web apps with **Python** & SQL; won a ₹10,000 prize at St. Joseph’s hackathon – details below.

## TECHNICAL SKILLS
- **Languages:** Python, Java, SQL
- **Frameworks:** Flask, Streamlit, React.js
- **Tools:** Git, Docker <basic>, VS Code

## INTERNSHIPS
**Python Developer Intern** | Example Software Pvt Ltd | May 2026 - Jun 2026
- Built REST API endpoints in Flask for an internal reporting tool
- Wrote SQL queries for weekly summary reports

## PROJECTS
**Smart Expense Tracker** | Python, Streamlit, SQLite
- Built a web app to record and categorise daily expenses
- Added monthly charts that summarise spending by category

## EDUCATION
**B.Tech** | Information Technology | ABC College of Engineering | 2024 - 2028
- CGPA: 8.4

## CERTIFICATIONS
- Python for Everybody – Coursera (2025)

## LANGUAGES
- English (Fluent)
- Tamil (Native) – தமிழ்
"""


def long_resume(projects=12):
    """A resume long enough to need several pages."""

    extra = "\n".join(
        f"**Project {i}** | Python, SQL | 2025\n"
        + "\n".join(f"- Implemented feature {j} of project {i} with careful testing and documentation" for j in range(4))
        for i in range(projects)
    )

    return SAMPLE_RESUME.replace("## EDUCATION", extra + "\n\n## EDUCATION")
