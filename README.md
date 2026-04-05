# Hypatos Onboarding Automation

A Streamlit web application for generating professional services onboarding documents for document automation projects.

## Features

- **Multi-page form** for capturing project, stakeholder, and feature data
- **Document generation** — SOW, Success Contract, and Solution Design Document in both Markdown and Word (.docx) formats
- **8-category feature management** with use-case-driven auto-selection defaults
- **Requirement-solution mappings** per feature for Solution Design Documents
- **Submission history** with edit and delete support

## Supported Use Cases

- Invoice Processing Automation
- Order to Cash Automation
- Delivery Note Automation
- Order Confirmation Automation
- Travel Expense Automation

## Generated Documents

| Document | Description |
|---|---|
| Statement of Work (SOW) | Scope, deliverables, timeline, stakeholders |
| Success Contract | Measurable outcomes, acceptance criteria, success metrics |
| Solution Design Document (SDD) | Technical architecture, application components, system integrations |

## Tech Stack

- **Framework:** Streamlit 1.38.0
- **Database:** SQLite (WAL mode)
- **Document generation:** python-docx, Mustache-style Markdown templates
- **Python:** 3.9+

## Getting Started

### Prerequisites

- Python 3.9+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/hyopps_onboard.git
cd hyopps_onboard

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Run the App

```bash
streamlit run app.py
```

The app will be available at http://localhost:8501.

## Project Structure

```
├── app.py                      # Main entry point
├── pages/
│   ├── 1_New_Submission.py     # Form for creating submissions
│   ├── 2_Submission_History.py # View/edit past submissions
│   ├── 3_Feature_Management.py # Manage feature definitions
│   └── 4_Data_Management.py    # Data overview and document regeneration
├── config/
│   ├── settings.py             # App configuration and paths
│   └── form_questions.py       # Form structure and use case definitions
├── components/
│   └── feature_selector.py     # Feature selection UI
├── database/
│   ├── db_manager.py           # All database operations
│   └── schema.sql              # SQLite schema
├── modules/
│   ├── document_generator.py   # Document generation logic
│   ├── form_handler.py         # Form state management
│   └── validation.py           # Input validation
└── templates/                  # Markdown document templates
```

## Feature Categories

Features are organized into 8 categories:

| Category | Description |
|---|---|
| Professional Services | PS engagement features |
| Hypatos Studio | Studio platform features |
| Hypatos Insights | Reporting and BI features |
| Document Processing | Document type handling |
| Translation AI | Multilingual processing |
| Data Enrichment | Master data enrichment |
| Integration | ERP and system connectors |
| Archiving | Document archiving features |

## License

Private — all rights reserved.
