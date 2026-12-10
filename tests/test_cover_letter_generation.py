
import pytest

from services.cover_letter_service import generate_cover_letter


sample_profile = {
    "full_name": "Alex Kumar",
    "email": "alex@example.com",
    "target_role": "Software Developer",
    "degree": "B.Tech Information Technology",
    "institution": "ABC College of Engineering",
    "technical_skills": [
        "Python",
        "Java",
        "SQL",
        "React"
    ],
    "experience_level": "Fresher",
    "projects": [
        {
            "name": "Personal Finance Tracker",
            "description": "A web application for expense tracking."
        }
    ]
}


@pytest.mark.live
def test_cover_letter_generation():

    print("\nTesting ResumeAI Cover Letter Generation\n")

    result = generate_cover_letter(
        profile=sample_profile,
        company_name="Example Technologies",
        job_title="Junior Software Developer",
        job_description="""
        We are looking for a fresher Software Developer.

        Required skills:
        Python, Java, SQL and problem solving.

        Candidates should have strong communication
        and programming fundamentals.
        """,
        hiring_manager=""
    )

    assert isinstance(result, str)
    assert len(result.strip()) > 100

    print("\nCOVER LETTER GENERATED SUCCESSFULLY\n")
    print(result)


if __name__ == "__main__":

    test_cover_letter_generation()
