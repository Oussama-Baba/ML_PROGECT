# MindScope — Student Depression Prediction (Machine Learning web app)

Flask web application that predicts student depression risk from the *Student Depression Dataset*
(27,901 students), explains every prediction, and gives students and administrators separate spaces.

> MindScope is a screening tool for awareness and research. It is **not** a medical diagnosis.

## Run it

```powershell
pip install -r requirements.txt
python -m ml.train        # train the 5 models (about 30 s) — already done once
python run.py             # open http://127.0.0.1:5000
```

Run the tests: `python -m unittest discover tests -v`

### Test accounts (local development only)

| Role | Email | Password |
|---|---|---|
| Administrator (created automatically on first start) | `admin@mindscope.local` | `Admin@2026` |
| Student (created during testing) | `demo.student@mindscope.local` | `Student2026` |

Change the admin password in **My profile** before using the app with real people, or set the
`ADMIN_EMAIL` / `ADMIN_PASSWORD` environment variables before the first start.

## The 16 interfaces

| # | Page | URL | Who |
|---|---|---|---|
| 1 | Home page | `/` | everyone |
| 2 | Student questionnaire (3 steps) | `/questionnaire` | everyone (guests: result not saved) |
| 3 | Prediction result | `/result/<id>` | owner / admin |
| 4 | Dashboard | `/dashboard` | logged in (admins see extra activity stats) |
| 5 | Data visualization | `/visualization` | logged in |
| 6 | Model performance | `/model-performance` | logged in |
| 7 | About | `/about` | everyone |
| 8 | Login / Register | `/login`, `/register` | everyone |
| 9 | Student profile | `/profile` | logged in |
| 10 | Prediction history | `/history` | logged in |
| 11 | Admin management (accounts, high-risk alerts, messages) | `/admin/users` | admin |
| 12 | Dataset management | `/admin/dataset` | admin |
| 13 | Model management | `/admin/models` | admin |
| 14 | Reports (PDF + CSV export) | `/admin/reports` | admin |
| 15 | Settings (language, theme, privacy; app settings for admins) | `/settings` | logged in |
| 16 | Help & support (FAQ, guide, contact form) | `/help` | everyone |

## Extra features

- **Explainable predictions**: every result shows which factors raise or lower the risk compared with a
  typical student (each factor's share of the total influence, computed in log-odds).
- **What-if simulator**: change sleep, diet, pressure, stress or study hours and see the risk update live.
- **Personal advice** based on the factors that raise *your* risk.
- **Safety first**: a help message appears when the risk is high or the student reports suicidal thoughts;
  admins get a high-risk alert list with follow-up notes. The help text is editable in Settings.
- **Progress tracking**: risk-over-time chart in history and on the result page.
- **English / French**, light / dark theme, mobile-friendly layout.
- **Privacy controls**: students can turn history off, delete results or delete their account.
- **Model management**: retrain all 5 models from the browser (background job) and switch the active model.
- **Security**: hashed passwords, CSRF protection on every form, role-based access, owners-only results.

## Machine learning

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| **Logistic Regression** (active, best F1) | 0.857 | 0.866 | 0.895 | 0.880 | 0.924 |
| Gradient Boosting | 0.851 | 0.861 | 0.888 | 0.874 | 0.922 |
| Random Forest | 0.848 | 0.858 | 0.888 | 0.873 | 0.921 |
| K-Nearest Neighbors | 0.839 | 0.842 | 0.893 | 0.867 | 0.912 |
| Decision Tree | 0.837 | 0.847 | 0.881 | 0.864 | 0.905 |

80/20 stratified split, 22,294 training rows / 5,574 test rows.

- **Cleaning**: removed 30 rows with "Others" in sleep/diet and 3 with missing financial stress.
- **Dropped columns**: `id`, `City` (52 values), `Profession`, `Work Pressure`, `Job Satisfaction` (almost constant).
- **Features**: sleep → hours, diet → 0/1/2, degree → level (high school / bachelor / master / doctorate),
  Yes/No → 0/1, numbers standardized, degree level one-hot encoded.

## Project structure

```
ML_PROGECT/
├── run.py                 start the web app
├── config.py              settings (database, secret key, first admin)
├── data/                  dataset.csv (active) + original_dataset.csv (backup)
├── ml/
│   ├── pipeline.py        cleaning, features, training, prediction, explanation
│   ├── train.py           command-line training
│   └── artifacts/         trained models (.joblib) + metrics.json
├── app/
│   ├── __init__.py        app factory, login, CSRF, translations
│   ├── models.py          User, Prediction, ContactMessage, AppSetting
│   ├── i18n.py, i18n_fr.py
│   ├── routes/            main, auth, student, analytics, admin
│   ├── services/          analytics (stats), reports (PDF), tips, training (background)
│   ├── templates/         16 interfaces
│   └── static/            css, js
├── instance/              SQLite database + secret key (created automatically)
└── tests/test_app.py      smoke tests
```
