
# CreditLift – Credit Score Improvement Platform

## About the Project
CreditLift is a web-based credit score improvement platform designed to help users understand their credit utilization, manage payment schedules, and develop better financial habits.

The platform provides a simple credit analysis system and personalized recommendations to encourage responsible credit management.

## Features

- **User Authentication:** Secure user registration and login.
- **Credit Analyzer:** Analyzes credit utilization based on credit limit and outstanding balance.
- **Personalized Recommendations:** Provides suggestions based on credit utilization, missed payments, and credit enquiries.
- **Payment Tracker:** Allows users to add, view, update, and delete payment records.
- **Dashboard:** Displays credit analysis and payment summaries.
- **Credit Analysis History:** Stores and displays previous analyses.
- **Financial Education:** Provides useful tips for better credit management.

## Technology Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: SQLite
- Version Control: Git and GitHub

## Project Structure

```text
credit lift/
│
├── app.py
├── scoring.py
├── requirements.txt
├── templates/
│   ├── index.html
│   └── dashboard.html
├── static/
│   ├── style.css
│   ├── script.js
│   └── dashboard.js
└── README.md
```

## Installation and Setup

1. Clone the repository:

   git clone https://github.com/muktaj543-ops/creditlift-credit-score-platform.git

2. Navigate to the project folder:

   cd creditlift-credit-score-platform

3. Create a virtual environment:

   python -m venv venv

4. Activate the virtual environment:

   Windows:
   venv\Scripts\activate

5. Install dependencies:

   pip install -r requirements.txt

6. Run the application:

   python app.py

7. Open the application in your browser:

   http://127.0.0.1:5000

## Purpose

The purpose of CreditLift is to encourage better financial awareness by helping users monitor credit utilization, track payments, and follow responsible credit management practices.

## Disclaimer

CreditLift is an educational project. Its analysis and recommendations are indicative only and do not represent an official credit score or guarantee any improvement in a user's credit score.


## Score Estimate
Payments 50%, card usage 35%, enquiries 15%, on a 300-900 scale. These weights are assumptions for education, not a bureau formula.
Includes a what-if simulator, score history chart and overdue payment alerts.
