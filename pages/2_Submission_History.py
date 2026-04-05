"""
Submission History Page
View and manage all submissions
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from modules.form_handler import FormHandler
from utils.logger import logger


# Page configuration
st.set_page_config(page_title="Submission History", page_icon="📋", layout="wide")

# Initialize
if 'db_manager' not in st.session_state:
    st.error("Database not initialized. Please return to home page.")
    st.stop()

db_manager = st.session_state.db_manager
form_handler = FormHandler(db_manager)

# Page header
st.title("📋 Submission History")
st.markdown("View and manage all onboarding submissions")
st.markdown("---")

# Filters
col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    status_filter = st.selectbox(
        "Filter by Status",
        options=["All", "Draft", "Completed", "Archived"],
        index=0
    )

with col2:
    search_term = st.text_input("Search by Customer Name", placeholder="Type to search...")

with col3:
    limit = st.number_input("Show", min_value=10, max_value=500, value=50, step=10)

# Fetch submissions
try:
    submissions = db_manager.get_submission_history(limit=limit)

    # Apply filters
    if status_filter != "All":
        submissions = [s for s in submissions if s['status'].lower() == status_filter.lower()]

    if search_term:
        submissions = [s for s in submissions if search_term.lower() in s['customer_name'].lower()]

    if not submissions:
        st.info("No submissions found. Create your first submission!")
    else:
        st.success(f"Found {len(submissions)} submission(s)")

        # Convert to DataFrame for better display
        df = pd.DataFrame(submissions)
        df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')

        # Display submissions in a table
        st.markdown("### Submissions")

        for idx, submission in enumerate(submissions):
            with st.expander(
                f"📄 {submission['customer_name']} - {submission['project_name']} ({submission['status'].upper()})",
                expanded=False
            ):
                col1, col2, col3, col4, col5 = st.columns([2, 2, 1, 1, 1])

                with col1:
                    st.write(f"**ID:** {submission['id']}")
                    st.write(f"**Customer:** {submission['customer_name']}")
                    st.write(f"**Project:** {submission['project_name']}")

                with col2:
                    st.write(f"**Type:** {submission['project_type']}")
                    st.write(f"**Status:** {submission['status']}")
                    st.write(f"**Created:** {submission['created_at']}")

                with col3:
                    if st.button("👁️ View", key=f"view_{submission['id']}", use_container_width=True):
                        st.session_state.viewing_submission_id = submission['id']
                        st.rerun()

                with col4:
                    if st.button("✏️ Edit", key=f"edit_{submission['id']}", use_container_width=True):
                        # Load submission into session state, then navigate directly
                        form_handler.load_submission(submission['id'])
                        st.session_state.editing_submission_id = submission['id']
                        st.switch_page("pages/1_New_Submission.py")

                with col5:
                    # Delete with confirmation
                    confirm_key = f"confirm_delete_{submission['id']}"

                    if st.session_state.get(confirm_key):
                        # Show confirmation buttons
                        col_yes, col_no = st.columns(2)
                        with col_yes:
                            if st.button("✓", key=f"yes_{submission['id']}", type="primary", help="Confirm delete"):
                                try:
                                    db_manager.delete_submission(submission['id'])
                                    st.success(f"✅ Deleted!")
                                    del st.session_state[confirm_key]
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Error: {e}")
                        with col_no:
                            if st.button("✗", key=f"no_{submission['id']}", help="Cancel"):
                                del st.session_state[confirm_key]
                                st.rerun()
                    else:
                        if st.button("🗑️ Delete", key=f"del_{submission['id']}", use_container_width=True):
                            st.session_state[confirm_key] = True
                            st.rerun()

                # If viewing details
                if st.session_state.get('viewing_submission_id') == submission['id']:
                    st.markdown("---")
                    st.markdown("#### 📊 Full Details")

                    # Fetch full submission data
                    full_data = db_manager.get_submission_by_id(submission['id'])
                    features = db_manager.get_submission_features(submission['id'])

                    # Display in tabs
                    tab1, tab2, tab3, tab4 = st.tabs(["📋 Basic Info", "👥 Stakeholders", "🔧 Technical", "📄 Features"])

                    with tab1:
                        st.write("**Company Information**")
                        st.write(f"- Customer: {full_data.get('customer_name', 'N/A')}")
                        st.write(f"- Industry: {full_data.get('industry', 'N/A')}")
                        st.write(f"- Project Type: {full_data.get('project_type', 'N/A')}")
                        st.write(f"- Go-Live Date: {full_data.get('go_live_date', 'N/A')}")

                        st.write("")
                        st.write("**Success Metrics**")
                        st.write(f"- Accuracy Target: {full_data.get('overall_accuracy_target', 'N/A')}%")
                        st.write(f"- Processing Speed: {full_data.get('processing_speed_target', 'N/A')}")

                    with tab2:
                        st.write("**Customer Team**")
                        st.write(f"- Project Sponsor: {full_data.get('client_sponsor_name', 'N/A')} ({full_data.get('client_sponsor_email', 'N/A')})")
                        st.write(f"- Technical Lead: {full_data.get('technical_lead_name', 'N/A')} ({full_data.get('technical_lead_email', 'N/A')})")
                        st.write(f"- Business Lead: {full_data.get('business_lead_name', 'N/A')} ({full_data.get('business_lead_email', 'N/A')})")

                        st.write("")
                        st.write("**Hypatos Team**")
                        st.write(f"- Account Executive: {full_data.get('ae_name', 'N/A')} ({full_data.get('ae_email', 'N/A')})")
                        st.write(f"- Solutions Architect: {full_data.get('sa_name', 'N/A')} ({full_data.get('sa_email', 'N/A')})")
                        st.write(f"- Project Manager: {full_data.get('pm_name', 'N/A')} ({full_data.get('pm_email', 'N/A')})")
                        st.write(f"- Customer Success Manager: {full_data.get('csm_name', 'N/A')} ({full_data.get('csm_email', 'N/A')})")

                    with tab3:
                        st.write("**Technical Details**")
                        st.write(f"- ERP System: {full_data.get('primary_erp_system', 'N/A')}")
                        st.write(f"- Document Volume: {full_data.get('estimated_document_volume_monthly', 'N/A')}/month")
                        st.write(f"- Users Work in Studio: {full_data.get('users_work_in_studio', False)}")

                        compliance = full_data.get('compliance_requirements')
                        if compliance:
                            st.write(f"- Compliance: {', '.join(compliance) if isinstance(compliance, list) else compliance}")

                    with tab4:
                        st.write("**Document Types**")
                        doc_types = features.get('document_types', [])
                        if doc_types:
                            for dt in doc_types:
                                st.write(f"- {dt['document_type']}: {dt['accuracy_target']}% accuracy")
                        else:
                            st.write("No document types configured")

                        st.write("")
                        st.write("**Core Features**")
                        core_features = features.get('core', [])
                        if core_features:
                            for feat in core_features:
                                st.write(f"- {feat['feature_code']}")
                        else:
                            st.write("No core features configured")

                        st.write("")
                        st.write("**Integrations**")
                        integrations = features.get('integrations', [])
                        if integrations:
                            for integ in integrations:
                                st.write(f"- {integ['integration_type']}")
                        else:
                            st.write("No integrations configured")

                    # Close button
                    if st.button("✖️ Close Details", key=f"close_{submission['id']}"):
                        del st.session_state.viewing_submission_id
                        st.rerun()

except Exception as e:
    st.error(f"Error loading submissions: {e}")
    logger.error(f"Error in submission history: {e}")

# Show current editing status
st.markdown("---")
if st.session_state.get('editing_submission_id'):
    st.info(f"📝 Currently editing Submission ID: {st.session_state.editing_submission_id}")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("↩️ Go to Form to Edit"):
            st.switch_page("pages/1_New_Submission.py")
    with col2:
        if st.button("🗑️ Cancel Editing"):
            del st.session_state.editing_submission_id
            form_handler.clear_form()
            st.success("Editing cancelled. Form cleared.")
            st.rerun()
