# 🎯 SkillTrack – Student Skill & Progress Tracker

SkillTrack is a web app that helps college students track their technical skills, assessment scores and learning progress, and shows which skills need the most attention. It is built with Python, Streamlit, SQLite, Pandas and Plotly.

## Problem Statement
Students learn many technical skills at once but rarely measure their progress. Scores sit in different places, and it is hard to see which skills are falling behind. SkillTrack puts everything in one dashboard.

## Objectives
- Record skills with a current and a target proficiency level.
- Record assessment results and calculate percentages automatically.
- Visualise progress with interactive charts.
- Point out weak areas with a clear, rule-based method (no fake AI).

## Features
- **Dashboard:** skill and assessment counts, average score, overall progress, recent items, progress chart.
- **Skills:** add, edit, delete; categories Programming, Web Development, Database, AI/ML, Other.
- **Assessments:** add, edit, delete; percentage is calculated automatically.
- **Analytics:** current vs target chart, progress by category, assessment trend and subject averages.
- **Improvement rule:** a skill needs improvement when `target level − current level ≥ 2`.
- **Recommendations:** priority is High (gap ≥ 4), Medium (gap 2–3) or Low (gap 1), with practical tips.
- **Data tools:** CSV export, optional demo data, and a safe "clear demo data" button that never deletes your own entries.
- Input validation with clear error messages, and parameterized SQL queries.

## Technology Stack
Python 3.10+ · Streamlit · SQLite · Pandas · Plotly

## Project Structure
```
SkillTrack/
├── app.py              # Streamlit interface (all pages)
├── database.py         # SQLite tables and all database functions
├── requirements.txt    # Python dependencies
├── README.md
├── .gitignore
└── screenshots/        # Add your screenshots here
```

## Installation (Windows)
```bash
git clone https://github.com/YOUR-GITHUB-USERNAME/SkillTrack.git
cd SkillTrack
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
On PowerShell, if activation is blocked, run `Set-ExecutionPolicy -Scope Process Bypass` first.

## Run the App
```bash
streamlit run app.py
```
Open http://localhost:8501. The database file `skilltrack.db` is created automatically on first run.

## Screenshots
| Dashboard | Analytics |
|---|---|
| ![Dashboard](screenshots/dashboard.png) | ![Analytics](screenshots/analytics.png) |

## Future Enhancements
- User login so each student has a private account.
- Goal deadlines and reminders.
- Import skills from a CSV file.
- Dark mode and a printable progress report.

## Author
**Your Name** – [GitHub](https://github.com/YOUR-GITHUB-USERNAME) – your.email@example.com
