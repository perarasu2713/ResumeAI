
import pytest

from services.skill_suggestions_service import (
    generate_skill_suggestions
)


@pytest.mark.live
def test_skill_suggestions():

    print("\nRESUMEAI SKILL ANALYSIS TEST")
    print("=" * 50)

    sample_profile = {

        "full_name": "Alex Kumar",

        "target_role": "Junior Software Developer",

        "degree": "B.Tech Information Technology",

        "institution": "ABC College of Engineering",

        "experience_level": "Fresher",

        "technical_skills": [
            "Python",
            "Java",
            "SQL",
            "React",
            "HTML",
            "CSS"
        ],

        "projects": [
            {
                "name": "Personal Finance Tracker",
                "description": (
                    "A web application for tracking expenses."
                )
            }
        ]
    }

    sample_job_description = """
    We are hiring a Junior Software Developer.

    Required technical skills:

    Python, Java, SQL, REST APIs, Git,
    React and Docker.

    Candidates should have problem-solving
    and communication skills.
    """

    result = generate_skill_suggestions(
        profile=sample_profile,
        job_description=sample_job_description
    )

    assert isinstance(result, dict)

    assert "required_skills" in result
    assert "matched_skills" in result
    assert "missing_skills" in result
    assert "learning_roadmap" in result

    print("\nSKILL ANALYSIS SUCCESSFUL")

    print(
        "\nMatch Percentage:",
        result["match_percentage"],
        "%"
    )

    print("\nMatched Skills:")

    for skill in result["matched_skills"]:
        print("-", skill)

    print("\nMissing Skills:")

    for skill in result["missing_skills"]:
        print("-", skill)

    print("\nRecommended Skills:")

    for skill in result["recommended_skills"]:
        print("-", skill)

    print("\nLearning Roadmap:")

    for item in result["learning_roadmap"]:
        print(
            item.get("skill"),
            "|",
            item.get("priority")
        )

    print("\n" + "=" * 50)


if __name__ == "__main__":

    test_skill_suggestions()
