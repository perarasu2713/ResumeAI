"""
Phrase Library: ready-to-adapt resume content by job title (no AI).

Inspired by the pre-written content search in Resume Now and Zety:
pick a job title, then add summaries, bullet points and skills to
your profile with one click.

Honesty rule: phrases are templates, not facts. Anything a user
must supply is in [square brackets] (a number, a tool, a result),
and the app reminds them to replace or delete it. Nothing here is
ever added to a profile without the user clicking "Add".
"""

import re


PLACEHOLDER = re.compile(r"\[[^\]]+\]")


ROLES = {
    "Software Developer": {
        "category": "Technology",
        "aliases": ["software engineer", "sde", "programmer", "developer", "java developer", "backend developer"],
        "summaries": [
            "[Degree] student and software developer who builds reliable applications with [languages]. Completed [number] projects, including [project], and enjoys turning requirements into clean, tested code.",
            "Entry-level software engineer with hands-on experience in [languages] and [framework]. Built [project] used by [users], and comfortable with Git, code reviews and Agile teamwork.",
            "Software developer focused on writing maintainable code and solving problems with data structures and algorithms. Looking to contribute to [type of product] at [company].",
        ],
        "bullets": [
            "Developed [feature] in [language], used by [number] users",
            "Built a [type] application with [framework] and [database], from design to deployment",
            "Reduced [load time / query time] by [percent]% by optimising [code / SQL queries]",
            "Wrote unit tests with [testing tool], raising code coverage to [percent]%",
            "Fixed [number] bugs reported by QA and documented each fix in [tool]",
            "Designed REST API endpoints for [feature] and documented them in Postman",
            "Collaborated with a team of [number] using Git branches and pull-request reviews",
            "Refactored [module] to remove duplicate code and improve readability",
            "Implemented [authentication / search / payments] for [project]",
            "Solved [number]+ data-structure and algorithm problems on [platform]",
        ],
        "skills": {
            "technical_skills": ["Java", "Python", "C++", "SQL", "Data Structures", "OOP", "REST APIs"],
            "tools": ["Git", "GitHub", "VS Code", "Postman", "Jira", "Docker"],
            "soft_skills": ["Problem Solving", "Teamwork", "Communication"],
        },
    },
    "Python Developer": {
        "category": "Technology",
        "aliases": ["python engineer", "django developer", "flask developer", "backend python"],
        "summaries": [
            "Python developer with experience building web apps and automation scripts using [Flask / Django / Streamlit]. Built [project] and enjoys writing clean, well-tested code.",
            "[Degree] student skilled in Python, SQL and REST APIs. Completed a [duration] internship at [company] where I [main achievement].",
            "Detail-oriented Python developer who automates repetitive work and turns data into useful tools. Seeking a [role] role to grow in backend development.",
        ],
        "bullets": [
            "Built REST API endpoints in [Flask / Django] for [feature]",
            "Automated [task] with a Python script, saving about [hours] hours per week",
            "Wrote SQL queries in [database] to generate [daily / weekly] reports",
            "Created a Streamlit dashboard showing [metrics] for [users]",
            "Scraped and cleaned [number] records with [requests / BeautifulSoup / Pandas]",
            "Containerised [app] with Docker for consistent local and cloud deployment",
            "Wrote pytest tests for [module], catching [number] bugs before release",
            "Integrated the [service] API to [purpose]",
            "Validated every form input to prevent invalid data in [database]",
        ],
        "skills": {
            "technical_skills": ["Python", "Flask", "Django", "FastAPI", "SQL", "REST APIs", "Pandas"],
            "tools": ["Git", "Docker", "PostgreSQL", "MySQL", "Postman", "pytest"],
            "soft_skills": ["Problem Solving", "Attention to Detail", "Teamwork"],
        },
    },
    "Web Developer": {
        "category": "Technology",
        "aliases": ["frontend developer", "front end developer", "react developer", "full stack developer", "mern developer"],
        "summaries": [
            "Web developer who builds responsive, accessible websites with HTML, CSS, JavaScript and [React / Angular]. Built [number] projects including [project].",
            "Full-stack developer with experience in [frontend] and [backend]. Delivered [project] for [client / college] with [result].",
            "Frontend-focused developer who cares about fast, mobile-friendly user interfaces and clean component design.",
        ],
        "bullets": [
            "Built a responsive website for [client / purpose] with HTML, CSS and JavaScript",
            "Developed reusable [React] components used across [number] pages",
            "Improved Lighthouse performance score from [score] to [score]",
            "Connected the frontend to a [Node.js / Flask] REST API for [feature]",
            "Made [site] mobile-friendly and accessible, meeting WCAG contrast guidelines",
            "Deployed [project] on [Netlify / Vercel / GitHub Pages] with a custom domain",
            "Implemented form validation and error messages for [form]",
            "Converted [number] Figma screens into pixel-accurate pages",
        ],
        "skills": {
            "technical_skills": ["HTML", "CSS", "JavaScript", "React", "Node.js", "REST APIs", "Tailwind CSS"],
            "tools": ["Git", "GitHub", "VS Code", "Figma", "Chrome DevTools", "Netlify"],
            "soft_skills": ["Attention to Detail", "Creativity", "Communication"],
        },
    },
    "Data Analyst": {
        "category": "Data & AI",
        "aliases": ["business intelligence", "bi analyst", "mis analyst", "reporting analyst", "analytics"],
        "summaries": [
            "Data analyst skilled in Excel, SQL and [Power BI / Tableau] who turns raw data into clear insights. Analysed [dataset] to [result].",
            "[Degree] graduate with strong statistics and SQL skills. Built [number] dashboards that helped [team] track [metric].",
            "Curious, detail-oriented analyst who enjoys finding patterns in data and explaining them simply to non-technical teams.",
        ],
        "bullets": [
            "Built a [Power BI / Tableau] dashboard tracking [metrics] for [team]",
            "Cleaned and analysed [number] rows of [type] data using Python and Pandas",
            "Wrote SQL queries to answer [number] weekly business questions",
            "Identified [insight] that led to [action / result]",
            "Automated a monthly Excel report, cutting preparation time from [time] to [time]",
            "Presented findings on [topic] to [audience] with clear charts",
            "Performed [A/B testing / regression] to measure the impact of [change]",
            "Documented data definitions so [team] used consistent metrics",
        ],
        "skills": {
            "technical_skills": ["SQL", "Excel", "Python", "Pandas", "Statistics", "Data Visualization", "Power BI"],
            "tools": ["Tableau", "Power BI", "Excel", "Google Sheets", "MySQL", "Jupyter"],
            "soft_skills": ["Critical Thinking", "Attention to Detail", "Presentation"],
        },
    },
    "Data Scientist / ML Engineer": {
        "category": "Data & AI",
        "aliases": ["machine learning", "ml engineer", "ai engineer", "data scientist", "deep learning", "nlp engineer"],
        "summaries": [
            "Machine learning enthusiast with hands-on projects in [classification / NLP / computer vision] using Python, scikit-learn and [TensorFlow / PyTorch].",
            "[Degree] student who builds end-to-end ML projects, from data cleaning to deployment. Built [project] with [metric] of [value].",
            "Data scientist who combines statistics, programming and clear communication to solve real problems.",
        ],
        "bullets": [
            "Trained a [model] to predict [target], reaching [metric] of [value] on the test set",
            "Cleaned and engineered features from [number] records of [type] data",
            "Compared [number] models and selected [model] using cross-validation",
            "Deployed the model as a [Streamlit / Flask] app for [users]",
            "Built an NLP pipeline to classify [text type] into [number] categories",
            "Fine-tuned [model] on [dataset] for [task]",
            "Visualised model results and explained key drivers to [audience]",
            "Published the project with documentation on GitHub ([stars / users] if any)",
        ],
        "skills": {
            "technical_skills": ["Python", "Machine Learning", "scikit-learn", "Pandas", "NumPy", "Deep Learning", "NLP", "Statistics"],
            "tools": ["Jupyter", "TensorFlow", "PyTorch", "Git", "Streamlit", "Google Colab"],
            "soft_skills": ["Critical Thinking", "Problem Solving", "Communication"],
        },
    },
    "QA / Software Tester": {
        "category": "Technology",
        "aliases": ["qa engineer", "software tester", "test engineer", "automation tester", "quality assurance", "sdet"],
        "summaries": [
            "QA engineer skilled in manual and automated testing with [Selenium / pytest]. Wrote [number] test cases for [project].",
            "Detail-oriented tester who finds bugs early and documents them clearly so developers can fix them fast.",
            "[Degree] graduate with knowledge of the SDLC, test design and automation, seeking a QA role at [company].",
        ],
        "bullets": [
            "Wrote and executed [number] test cases for [feature / app]",
            "Automated [number] regression tests with [Selenium / pytest], cutting test time by [percent]%",
            "Logged [number] defects in [Jira] with clear steps to reproduce",
            "Performed API testing on [number] endpoints with Postman",
            "Tested [app] across [number] browsers and devices",
            "Created a test plan and traceability matrix for [release]",
        ],
        "skills": {
            "technical_skills": ["Manual Testing", "Automation Testing", "Selenium", "Python", "SQL", "API Testing", "SDLC"],
            "tools": ["Jira", "Postman", "Selenium", "pytest", "Git", "TestRail"],
            "soft_skills": ["Attention to Detail", "Communication", "Critical Thinking"],
        },
    },
    "Cloud / DevOps Engineer": {
        "category": "Technology",
        "aliases": ["devops", "cloud engineer", "site reliability", "sre", "aws engineer", "system administrator"],
        "summaries": [
            "Cloud and DevOps learner with hands-on experience in [AWS / Azure], Docker and CI/CD. Automated the deployment of [project].",
            "[Degree] student certified in [certification], comfortable with Linux, networking and infrastructure as code.",
            "Engineer who likes reliable, automated systems and clear monitoring.",
        ],
        "bullets": [
            "Set up a CI/CD pipeline with [GitHub Actions / Jenkins] for [project]",
            "Containerised [number] services with Docker and Docker Compose",
            "Deployed [app] on [AWS EC2 / Azure / GCP] with [load balancer / auto scaling]",
            "Wrote [Terraform / scripts] to create [resources] repeatably",
            "Configured monitoring and alerts with [tool] for [service]",
            "Automated server tasks with Bash scripts on Linux",
        ],
        "skills": {
            "technical_skills": ["AWS", "Docker", "Kubernetes", "Linux", "CI/CD", "Bash", "Networking"],
            "tools": ["Jenkins", "GitHub Actions", "Terraform", "Git", "Nginx"],
            "soft_skills": ["Problem Solving", "Attention to Detail", "Teamwork"],
        },
    },
    "UI/UX Designer": {
        "category": "Design",
        "aliases": ["ux designer", "ui designer", "product designer", "graphic designer", "visual designer"],
        "summaries": [
            "UI/UX designer who creates simple, user-centred interfaces in Figma. Designed [number] screens for [project].",
            "Designer with a background in [field] who combines user research, wireframing and prototyping.",
            "Creative designer focused on accessibility, consistency and clear visual hierarchy.",
        ],
        "bullets": [
            "Designed [number] screens for [app] in Figma, from wireframes to high-fidelity prototypes",
            "Interviewed [number] users to understand [problem]",
            "Built a design system with [number] reusable components",
            "Ran usability tests that reduced [task] time by [percent]%",
            "Created a clickable prototype to present [concept] to [stakeholders]",
        ],
        "skills": {
            "technical_skills": ["User Research", "Wireframing", "Prototyping", "Design Systems", "Usability Testing", "HTML", "CSS"],
            "tools": ["Figma", "Adobe XD", "Canva", "Photoshop", "Miro"],
            "soft_skills": ["Creativity", "Communication", "Attention to Detail"],
        },
    },
    "Business Analyst": {
        "category": "Business",
        "aliases": ["ba", "functional analyst", "product analyst", "operations analyst"],
        "summaries": [
            "Business analyst who translates business needs into clear requirements and data-backed recommendations.",
            "[Degree] graduate skilled in Excel, SQL and process mapping. Analysed [process] at [company] and suggested [improvement].",
            "Analytical problem solver who bridges business teams and developers.",
        ],
        "bullets": [
            "Gathered requirements from [number] stakeholders for [project]",
            "Mapped the [process] workflow and identified [number] improvement areas",
            "Wrote user stories and acceptance criteria for [feature]",
            "Built an Excel model to forecast [metric]",
            "Presented findings to [audience], leading to [decision]",
        ],
        "skills": {
            "technical_skills": ["Requirements Gathering", "SQL", "Excel", "Process Mapping", "Data Analysis", "Agile"],
            "tools": ["Jira", "Excel", "Power BI", "Confluence", "Visio"],
            "soft_skills": ["Communication", "Critical Thinking", "Presentation"],
        },
    },
    "Digital Marketing Executive": {
        "category": "Business",
        "aliases": ["digital marketing", "marketing executive", "seo", "social media", "content marketing", "marketing"],
        "summaries": [
            "Digital marketer experienced in SEO, social media and content. Grew [channel] followers by [number] in [period].",
            "[Degree] graduate certified in [Google Analytics / Ads] who plans campaigns and measures results.",
            "Creative, data-minded marketer who writes clearly and tests what works.",
        ],
        "bullets": [
            "Managed [platform] accounts and grew followers from [number] to [number]",
            "Wrote [number] SEO blog posts that ranked for [keywords]",
            "Ran a [Google / Meta] ads campaign with a [CTR / ROI] of [value]",
            "Tracked campaign performance in Google Analytics and reported weekly",
            "Designed [number] creatives in Canva for [campaign]",
        ],
        "skills": {
            "technical_skills": ["SEO", "Social Media Marketing", "Content Writing", "Google Analytics", "Email Marketing"],
            "tools": ["Canva", "Google Analytics", "Meta Business Suite", "Mailchimp"],
            "soft_skills": ["Creativity", "Communication", "Time Management"],
        },
    },
    "Sales Executive": {
        "category": "Business",
        "aliases": ["sales", "business development", "bde", "inside sales", "account executive"],
        "summaries": [
            "Sales professional who builds relationships and meets targets. Achieved [percent]% of target in [period].",
            "Confident communicator with experience in [product / industry] sales and CRM tools.",
            "Results-focused executive who listens first and solves customer problems.",
        ],
        "bullets": [
            "Achieved [percent]% of the [monthly / quarterly] sales target",
            "Generated [number] qualified leads through [cold calls / LinkedIn / events]",
            "Managed a pipeline of [number] accounts in [CRM]",
            "Closed [number] deals worth [value]",
            "Trained [number] new team members on [product]",
        ],
        "skills": {
            "technical_skills": ["Lead Generation", "Negotiation", "CRM", "Market Research"],
            "tools": ["Salesforce", "HubSpot", "Excel", "LinkedIn Sales Navigator"],
            "soft_skills": ["Communication", "Customer Focus", "Adaptability"],
        },
    },
    "HR Executive": {
        "category": "Business",
        "aliases": ["hr", "human resources", "recruiter", "talent acquisition", "hr generalist"],
        "summaries": [
            "HR executive experienced in recruitment, onboarding and employee engagement. Hired [number] people for [roles].",
            "[Degree] graduate in HR with knowledge of labour law and HR software.",
            "People-focused professional who makes hiring and onboarding smooth and fair.",
        ],
        "bullets": [
            "Screened [number] resumes and scheduled [number] interviews per month",
            "Onboarded [number] new employees with a structured first-week plan",
            "Organised [number] engagement events for [number] employees",
            "Maintained employee records in [HRMS]",
            "Reduced time-to-hire from [days] to [days]",
        ],
        "skills": {
            "technical_skills": ["Recruitment", "Onboarding", "Employee Engagement", "Payroll", "HR Policies"],
            "tools": ["Excel", "Zoho People", "LinkedIn Recruiter", "Naukri"],
            "soft_skills": ["Communication", "Empathy", "Time Management"],
        },
    },
    "Accountant": {
        "category": "Finance",
        "aliases": ["accounts executive", "finance executive", "junior accountant", "accounting", "tally"],
        "summaries": [
            "Accountant skilled in bookkeeping, GST and reconciliation using Tally and Excel.",
            "[Degree] graduate with [duration] of experience preparing financial statements for [company type].",
            "Accurate, organised finance professional who keeps records clean and deadlines met.",
        ],
        "bullets": [
            "Recorded [number] daily transactions in Tally with full accuracy",
            "Prepared monthly bank reconciliations for [number] accounts",
            "Filed GST returns for [number] clients on time",
            "Prepared [profit and loss / balance sheet] statements for [period]",
            "Reduced reconciliation errors by [percent]% with an Excel checklist",
        ],
        "skills": {
            "technical_skills": ["Bookkeeping", "GST", "Bank Reconciliation", "Financial Statements", "Accounts Payable"],
            "tools": ["Tally", "Excel", "Zoho Books", "QuickBooks"],
            "soft_skills": ["Attention to Detail", "Time Management", "Integrity"],
        },
    },
    "Customer Support Executive": {
        "category": "Business",
        "aliases": ["customer service", "support", "call centre", "technical support", "customer success"],
        "summaries": [
            "Customer support executive who resolves issues quickly and politely. Handled [number] tickets per day with a [score] satisfaction score.",
            "Patient, clear communicator fluent in [languages], experienced with [ticketing tool].",
            "Support professional who turns unhappy customers into loyal ones.",
        ],
        "bullets": [
            "Resolved [number] customer queries per day by [phone / chat / email]",
            "Maintained a customer satisfaction score of [score]",
            "Wrote [number] help articles that reduced repeat questions",
            "Escalated technical issues to [team] with clear reproduction steps",
            "Trained [number] new agents on [process / tool]",
        ],
        "skills": {
            "technical_skills": ["Customer Service", "Troubleshooting", "Ticketing", "CRM"],
            "tools": ["Zendesk", "Freshdesk", "Excel", "Zoho Desk"],
            "soft_skills": ["Communication", "Patience", "Problem Solving"],
        },
    },
}


SKILL_FIELDS = {
    "technical_skills": "Technical skills",
    "tools": "Tools and platforms",
    "soft_skills": "Soft skills",
}


def categories():
    return sorted({role["category"] for role in ROLES.values()})


def _words(text):
    return [w for w in re.findall(r"[a-z+#/]+", (text or "").lower()) if len(w) > 1]


def _role_frequency(word):
    """How many roles mention a word (at least 1)."""

    pattern = re.compile(r"\b" + re.escape(word) + r"\b")
    count = sum(1 for name, role in ROLES.items() if pattern.search(" ".join([name.lower(), *role["aliases"]])))
    return max(count, 1)


def search_roles(query="", category=None):
    """
    Role names matching the query (title or alias) and category, best
    match first. Multi-word queries such as "junior python developer"
    rank roles by how many of their words match.
    """

    query = (query or "").strip().lower()
    scored = []

    for order, (name, role) in enumerate(ROLES.items()):
        if category and role["category"] != category:
            continue

        haystack = [name.lower(), *role["aliases"]]

        if not query:
            scored.append((0, 0, order, name))
            continue

        if any(text.startswith(query) for text in haystack):
            scored.append((0, 0, order, name))
            continue

        if any(query in text for text in haystack):
            scored.append((1, 0, order, name))
            continue

        joined = " ".join(haystack)

        # Rarer words count more: "frontend" says more than "engineer".
        hits = sum(
            1 / _role_frequency(word)
            for word in _words(query)
            if re.search(r"\b" + re.escape(word) + r"\b", joined)
        )

        if hits:
            scored.append((2, -hits, order, name))

    return [name for *_, name in sorted(scored)]


def best_role_for(target_role):
    """The library role closest to a profile's target role, or None."""

    matches = search_roles(target_role or "")
    return matches[0] if matches else None


def placeholders(text):
    """The [bracketed] parts the user must replace."""

    return PLACEHOLDER.findall(text or "")


def add_line(existing, line):
    """Append a line to multi-line text unless it is already there."""

    lines = [l for l in (existing or "").splitlines() if l.strip()]

    if line.strip() in {l.strip() for l in lines}:
        return existing or "", False

    return "\n".join([*lines, line.strip()]), True


def add_items(existing, items):
    """Merge comma-separated items without duplicates (case-insensitive)."""

    current = [i.strip() for i in re.split(r"[,\n]", existing or "") if i.strip()]
    seen = {i.lower() for i in current}
    added = [i for i in items if i.lower() not in seen]

    return ", ".join([*current, *added]), added
