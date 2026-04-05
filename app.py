"""
AP Onboarding Automation - Main Application
Streamlit web application for generating onboarding documents
"""

import streamlit as st
from pathlib import Path

from config.settings import APP_CONFIG, ensure_directories
from database.db_manager import DatabaseManager


# Page configuration
st.set_page_config(
    page_title=APP_CONFIG["page_title"],
    page_icon=APP_CONFIG["page_icon"],
    layout=APP_CONFIG["layout"],
    initial_sidebar_state=APP_CONFIG["initial_sidebar_state"]
)


def initialize_app():
    """Initialize application state and database"""
    # Ensure required directories exist
    ensure_directories()

    # Initialize session state
    if 'db_manager' not in st.session_state:
        db_manager = DatabaseManager()
        db_manager.connect()
        db_manager.initialize_schema()
        st.session_state.db_manager = db_manager

    if 'initialized' not in st.session_state:
        st.session_state.initialized = True


def main():
    """Main application"""
    initialize_app()

    # Sidebar
    with st.sidebar:
        st.title("📄 AP Onboarding Automation")
        st.markdown("---")

        st.markdown("""
        ### Quick Start
        1. 📝 Create a new submission
        2. 📋 Fill out the form
        3. ✅ Generate documents
        4. 💾 Download your files

        ### Navigation
        Use the pages in the sidebar to:
        - Create new submissions
        - View submission history
        - Regenerate documents
        - Configure settings
        """)

        st.markdown("---")
        st.caption("Version 1.0.0 - MVP")

    # Main content
    st.title("Welcome to AP Onboarding Automation")

    st.markdown("""
    ## Overview

    This application automates the creation of presales onboarding documents for
    **Accounts Payable (AP) automation projects**.

    ### Generated Documents

    Based on your input, the app generates three essential documents:

    1. **Success Contract** - Defines measurable success criteria and acceptance
    2. **Statement of Work (SOW)** - Outlines scope, deliverables, and timeline
    3. **Solution Design Document** - Details technical architecture and approach

    ### Key Features

    - 📋 **Comprehensive Form** - Capture all project requirements in one place
    - 🎯 **Feature-Based** - Select capabilities to automatically populate relevant sections
    - 📊 **Dynamic Content** - Documents adapt based on your selections
    - 💾 **Local Storage** - All data stored securely in local SQLite database
    - 📄 **Word Templates** - Generate professional Word documents

    ### How It Works

    1. **Fill the Form**: Provide project details, stakeholders, and feature selections
    2. **Select Features**: Choose document types, integrations, and capabilities
    3. **Set Targets**: Define accuracy and performance targets
    4. **Generate**: Create all three documents with one click
    5. **Download**: Get professional Word documents ready for review

    ### Get Started

    Click on **📝 1 New Submission** in the sidebar to create your first onboarding package!
    """)

    # Stats (if we have data)
    st.markdown("---")
    st.subheader("Statistics")

    db_manager = st.session_state.db_manager
    history = db_manager.get_submission_history(limit=100)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Submissions", len(history))

    with col2:
        completed = len([s for s in history if s['status'] == 'completed'])
        st.metric("Completed", completed)

    with col3:
        drafts = len([s for s in history if s['status'] == 'draft'])
        st.metric("Drafts", drafts)

    # Recent submissions
    if history:
        st.markdown("---")
        st.subheader("Recent Submissions")

        for submission in history[:5]:
            with st.expander(f"{submission['customer_name']} - {submission['project_name']}"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.write(f"**Type:** {submission['project_type']}")
                with col2:
                    st.write(f"**Status:** {submission['status']}")
                with col3:
                    st.write(f"**Created:** {submission['created_at'][:10]}")


if __name__ == "__main__":
    main()
