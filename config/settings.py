"""
Application Configuration Settings
"""

import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database configuration
DATABASE_CONFIG = {
    "db_path": BASE_DIR / "data" / "ap_onboarding.db",
    "schema_path": BASE_DIR / "database" / "schema.sql"
}

# Template configuration
TEMPLATES_CONFIG = {
    "template_dir": BASE_DIR / "templates",
    "success_contract": "success_contract.docx",
    "sow": "statement_of_work.docx",
    "solution_design": "solution_design.docx"
}

# Generated documents configuration
GENERATED_DOCS_CONFIG = {
    "output_dir": BASE_DIR / "generated_documents",
    "filename_pattern": "{customer_name}_{document_type}_{timestamp}.docx"
}

# Streamlit app configuration
APP_CONFIG = {
    "app_name": "AP Onboarding Automation",
    "page_title": "AP Onboarding Automation",
    "page_icon": "📄",
    "layout": "wide",
    "initial_sidebar_state": "expanded"
}

# Validation configuration
VALIDATION_CONFIG = {
    "email_pattern": r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
    "min_accuracy": 80.0,
    "max_accuracy": 99.9,
    "min_project_duration": 1,
    "max_project_duration": 36
}

# Logging configuration
LOGGING_CONFIG = {
    "log_level": "INFO",
    "log_file": BASE_DIR / "logs" / "app.log",
    "log_format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
}

# Future: SharePoint configuration (placeholder)
SHAREPOINT_CONFIG = {
    "enabled": False,
    "site_url": "",
    "client_id": "",
    "client_secret": ""
}

# Future: Supabase configuration (placeholder)
SUPABASE_CONFIG = {
    "enabled": False,
    "url": "",
    "key": ""
}

def ensure_directories():
    """Ensure all required directories exist"""
    directories = [
        DATABASE_CONFIG["db_path"].parent,
        TEMPLATES_CONFIG["template_dir"],
        GENERATED_DOCS_CONFIG["output_dir"],
        LOGGING_CONFIG["log_file"].parent if LOGGING_CONFIG["log_file"] else None
    ]

    for directory in directories:
        if directory:
            directory.mkdir(parents=True, exist_ok=True)

def get_template_path(document_type):
    """Get full path to template file"""
    template_files = {
        "success_contract": TEMPLATES_CONFIG["success_contract"],
        "sow": TEMPLATES_CONFIG["sow"],
        "solution_design": TEMPLATES_CONFIG["solution_design"]
    }

    filename = template_files.get(document_type)
    if not filename:
        raise ValueError(f"Unknown document type: {document_type}")

    return TEMPLATES_CONFIG["template_dir"] / filename

def get_output_path(customer_name, document_type, timestamp=None):
    """Generate output file path for generated document"""
    from datetime import datetime

    if timestamp is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Sanitize customer name for filename
    safe_customer_name = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in customer_name)
    safe_customer_name = safe_customer_name.replace(' ', '_')

    filename = GENERATED_DOCS_CONFIG["filename_pattern"].format(
        customer_name=safe_customer_name,
        document_type=document_type,
        timestamp=timestamp
    )

    return GENERATED_DOCS_CONFIG["output_dir"] / filename
