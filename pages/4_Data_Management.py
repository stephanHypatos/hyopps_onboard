"""
Data Management Page
View, edit, and manage submission data
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from modules.form_handler import FormHandler
from modules.document_generator import DocumentGenerator
from utils.logger import logger
from pathlib import Path


# Page configuration
st.set_page_config(page_title="Data Management", page_icon="🗄️", layout="wide")

# Initialize
if 'db_manager' not in st.session_state:
    st.error("Database not initialized. Please return to home page.")
    st.stop()

db_manager = st.session_state.db_manager
form_handler = FormHandler(db_manager)

# Page header
st.title("🗄️ Data Management")
st.markdown("View, edit, and manage submission data")
st.markdown("---")

# Tabs for different views
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Overview",
    "👥 Stakeholder Assignments",
    "✏️ Edit Submission",
    "🔄 Regenerate Documents"
])

# Fetch all submissions
try:
    submissions = db_manager.get_submission_history(limit=500)
except Exception as e:
    st.error(f"Error loading submissions: {e}")
    submissions = []

# Tab 1: Overview
with tab1:
    st.header("Submissions Overview")

    if not submissions:
        st.info("No submissions found. Create your first submission!")
    else:
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Submissions", len(submissions))

        with col2:
            completed = len([s for s in submissions if s['status'] == 'completed'])
            st.metric("Completed", completed)

        with col3:
            drafts = len([s for s in submissions if s['status'] == 'draft'])
            st.metric("Drafts", drafts)

        with col4:
            # Count unique customers
            unique_customers = len(set(s['customer_name'] for s in submissions))
            st.metric("Unique Customers", unique_customers)

        st.markdown("---")

        # Submissions table
        st.subheader("All Submissions")

        df = pd.DataFrame(submissions)
        df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M')

        # Rename columns for display
        df_display = df[['id', 'customer_name', 'project_name', 'project_type', 'status', 'created_at']].copy()
        df_display.columns = ['ID', 'Customer', 'Project', 'Type', 'Status', 'Created']

        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # Group by project type
        st.subheader("Submissions by Project Type")
        type_counts = df['project_type'].value_counts()
        col1, col2 = st.columns(2)
        with col1:
            st.bar_chart(type_counts)
        with col2:
            for ptype, count in type_counts.items():
                st.write(f"**{ptype}:** {count} submission(s)")

# Tab 2: Stakeholder Assignments
with tab2:
    st.header("Stakeholder Assignments")
    st.caption("View which team members are assigned to which projects")

    if not submissions:
        st.info("No submissions found.")
    else:
        # Build stakeholder data
        stakeholder_data = []

        for submission in submissions:
            # Get full submission data
            full_data = db_manager.get_submission_by_id(submission['id'])
            if full_data:
                extended_data = full_data.get('extended_data', {}) or {}

                stakeholder_data.append({
                    'ID': submission['id'],
                    'Customer': submission['customer_name'],
                    'Project': submission['project_name'],
                    'Type': submission['project_type'],
                    'Status': submission['status'],
                    # Hypatos Team
                    'Account Executive': full_data.get('ae_name', 'N/A'),
                    'Solutions Architect': full_data.get('sa_name', 'N/A'),
                    'Project Manager': full_data.get('pm_name', 'N/A'),
                    'Customer Success Manager': full_data.get('csm_name', 'N/A'),
                    # Customer Team
                    'Project Sponsor': extended_data.get('project_sponsor_name', 'N/A'),
                    'Project Lead': extended_data.get('project_lead_name', 'N/A'),
                })

        df_stakeholders = pd.DataFrame(stakeholder_data)

        # Filter options
        st.subheader("Filter by Team Member")
        col1, col2 = st.columns(2)

        with col1:
            # Get unique AEs
            ae_list = sorted(set(d['Account Executive'] for d in stakeholder_data if d['Account Executive'] != 'N/A'))
            selected_ae = st.selectbox("Account Executive", ["All"] + ae_list)

        with col2:
            # Get unique SAs
            sa_list = sorted(set(d['Solutions Architect'] for d in stakeholder_data if d['Solutions Architect'] != 'N/A'))
            selected_sa = st.selectbox("Solutions Architect", ["All"] + sa_list)

        # Filter dataframe
        df_filtered = df_stakeholders.copy()
        if selected_ae != "All":
            df_filtered = df_filtered[df_filtered['Account Executive'] == selected_ae]
        if selected_sa != "All":
            df_filtered = df_filtered[df_filtered['Solutions Architect'] == selected_sa]

        st.markdown("---")

        # Display filtered data
        st.subheader(f"Assignments ({len(df_filtered)} projects)")
        st.dataframe(df_filtered, use_container_width=True, hide_index=True)

        # Summary by person
        st.markdown("---")
        st.subheader("Projects per Team Member")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.write("**Account Executives**")
            ae_counts = df_stakeholders[df_stakeholders['Account Executive'] != 'N/A']['Account Executive'].value_counts()
            for name, count in ae_counts.items():
                st.write(f"- {name}: {count} project(s)")

        with col2:
            st.write("**Solutions Architects**")
            sa_counts = df_stakeholders[df_stakeholders['Solutions Architect'] != 'N/A']['Solutions Architect'].value_counts()
            for name, count in sa_counts.items():
                st.write(f"- {name}: {count} project(s)")

        with col3:
            st.write("**Project Managers**")
            pm_counts = df_stakeholders[df_stakeholders['Project Manager'] != 'N/A']['Project Manager'].value_counts()
            for name, count in pm_counts.items():
                st.write(f"- {name}: {count} project(s)")

# Tab 3: Edit Submission
with tab3:
    st.header("Edit Submission Data")
    st.caption("Select a submission to view and edit its data")

    if not submissions:
        st.info("No submissions found.")
    else:
        # Submission selector
        submission_options = {f"{s['id']} - {s['customer_name']} ({s['project_name']})": s['id'] for s in submissions}
        selected_submission_key = st.selectbox(
            "Select Submission",
            options=[""] + list(submission_options.keys())
        )

        if selected_submission_key:
            submission_id = submission_options[selected_submission_key]
            full_data = db_manager.get_submission_by_id(submission_id)

            if full_data:
                extended_data = full_data.get('extended_data', {}) or {}

                st.markdown("---")
                st.subheader(f"Submission #{submission_id}")

                # Display current data in editable form
                with st.form(f"edit_form_{submission_id}"):
                    st.write("### Basic Information")
                    col1, col2 = st.columns(2)

                    with col1:
                        edit_customer_name = st.text_input(
                            "Customer Name",
                            value=full_data.get('customer_name', '')
                        )
                        edit_project_name = st.text_input(
                            "Project Name",
                            value=full_data.get('project_name', '')
                        )
                        edit_project_type = st.selectbox(
                            "Project Type",
                            options=["Custom Demo", "PoC", "Pilot"],
                            index=["Custom Demo", "PoC", "Pilot"].index(full_data.get('project_type', 'Pilot')) if full_data.get('project_type') in ["Custom Demo", "PoC", "Pilot"] else 2
                        )

                    with col2:
                        edit_industry = st.text_input(
                            "Industry",
                            value=full_data.get('industry', '')
                        )
                        edit_status = st.selectbox(
                            "Status",
                            options=["draft", "completed", "archived"],
                            index=["draft", "completed", "archived"].index(full_data.get('status', 'draft')) if full_data.get('status') in ["draft", "completed", "archived"] else 0
                        )

                    st.write("### Hypatos Team")
                    col1, col2 = st.columns(2)

                    with col1:
                        edit_ae_name = st.text_input("Account Executive - Name", value=full_data.get('ae_name', ''))
                        edit_sa_name = st.text_input("Solutions Architect - Name", value=full_data.get('sa_name', ''))
                        edit_pm_name = st.text_input("Project Manager - Name", value=full_data.get('pm_name', ''))
                        edit_csm_name = st.text_input("Customer Success Manager - Name", value=full_data.get('csm_name', ''))

                    with col2:
                        edit_ae_email = st.text_input("Account Executive - Email", value=full_data.get('ae_email', ''))
                        edit_sa_email = st.text_input("Solutions Architect - Email", value=full_data.get('sa_email', ''))
                        edit_pm_email = st.text_input("Project Manager - Email", value=full_data.get('pm_email', ''))
                        edit_csm_email = st.text_input("Customer Success Manager - Email", value=full_data.get('csm_email', ''))

                    st.write("### Customer Team")
                    col1, col2 = st.columns(2)

                    with col1:
                        edit_sponsor_name = st.text_input("Project Sponsor - Name", value=extended_data.get('project_sponsor_name', ''))
                        edit_lead_name = st.text_input("Project Lead - Name", value=extended_data.get('project_lead_name', ''))
                        edit_business_name = st.text_input("Business Lead - Name", value=extended_data.get('business_lead_name', ''))
                        edit_tech_name = st.text_input("Technical Lead - Name", value=extended_data.get('technical_lead_name', ''))

                    with col2:
                        edit_sponsor_email = st.text_input("Project Sponsor - Email", value=extended_data.get('project_sponsor_email', ''))
                        edit_lead_email = st.text_input("Project Lead - Email", value=extended_data.get('project_lead_email', ''))
                        edit_business_email = st.text_input("Business Lead - Email", value=extended_data.get('business_lead_email', ''))
                        edit_tech_email = st.text_input("Technical Lead - Email", value=extended_data.get('technical_lead_email', ''))

                    st.markdown("---")

                    col1, col2, col3 = st.columns([2, 1, 1])
                    with col2:
                        save_changes = st.form_submit_button("💾 Save Changes", type="primary", use_container_width=True)
                    with col3:
                        update_status = st.form_submit_button("📋 Update Status Only", use_container_width=True)

                if save_changes:
                    try:
                        # Update the submission in database
                        cursor = db_manager.connection.cursor()

                        # Update main fields
                        cursor.execute('''
                            UPDATE submissions SET
                                customer_name = ?,
                                project_name = ?,
                                project_type = ?,
                                industry = ?,
                                ae_name = ?,
                                ae_email = ?,
                                sa_name = ?,
                                sa_email = ?,
                                pm_name = ?,
                                pm_email = ?,
                                csm_name = ?,
                                csm_email = ?,
                                status = ?,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE id = ?
                        ''', (
                            edit_customer_name,
                            edit_project_name,
                            edit_project_type,
                            edit_industry,
                            edit_ae_name,
                            edit_ae_email,
                            edit_sa_name,
                            edit_sa_email,
                            edit_pm_name,
                            edit_pm_email,
                            edit_csm_name,
                            edit_csm_email,
                            edit_status,
                            submission_id
                        ))

                        # Update extended_data with customer stakeholders
                        import json
                        extended_data['project_sponsor_name'] = edit_sponsor_name
                        extended_data['project_sponsor_email'] = edit_sponsor_email
                        extended_data['project_lead_name'] = edit_lead_name
                        extended_data['project_lead_email'] = edit_lead_email
                        extended_data['business_lead_name'] = edit_business_name
                        extended_data['business_lead_email'] = edit_business_email
                        extended_data['technical_lead_name'] = edit_tech_name
                        extended_data['technical_lead_email'] = edit_tech_email

                        cursor.execute('''
                            UPDATE submissions SET extended_data = ? WHERE id = ?
                        ''', (json.dumps(extended_data), submission_id))

                        db_manager.connection.commit()

                        st.success(f"✅ Submission #{submission_id} updated successfully!")
                        st.info("💡 Go to the 'Regenerate Documents' tab to create new documents with the updated data.")
                        st.rerun()

                    except Exception as e:
                        st.error(f"❌ Error updating submission: {e}")
                        logger.error(f"Error updating submission: {e}")

                if update_status:
                    try:
                        db_manager.update_submission_status(submission_id, edit_status)
                        st.success(f"✅ Status updated to '{edit_status}'")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Error updating status: {e}")

                # Show raw data for reference
                with st.expander("📋 View Raw Data"):
                    st.json(full_data)

# Tab 4: Regenerate Documents
with tab4:
    st.header("Regenerate Documents")
    st.caption("Regenerate SOW and Success Contract for a submission with updated data")

    if not submissions:
        st.info("No submissions found.")
    else:
        # Submission selector
        regen_submission_options = {f"{s['id']} - {s['customer_name']} ({s['project_name']})": s['id'] for s in submissions}
        selected_regen_key = st.selectbox(
            "Select Submission to Regenerate",
            options=[""] + list(regen_submission_options.keys()),
            key="regen_selector"
        )

        if selected_regen_key:
            regen_submission_id = regen_submission_options[selected_regen_key]
            full_data = db_manager.get_submission_by_id(regen_submission_id)
            features = db_manager.get_submission_features(regen_submission_id)

            if full_data:
                st.markdown("---")

                # Show current submission info
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.write(f"**Customer:** {full_data.get('customer_name', 'N/A')}")
                    st.write(f"**Project:** {full_data.get('project_name', 'N/A')}")
                with col2:
                    st.write(f"**Type:** {full_data.get('project_type', 'N/A')}")
                    st.write(f"**Status:** {full_data.get('status', 'N/A')}")
                with col3:
                    st.write(f"**AE:** {full_data.get('ae_name', 'N/A')}")
                    st.write(f"**SA:** {full_data.get('sa_name', 'N/A')}")

                # Show previously generated documents
                existing_docs = db_manager.get_generated_documents(regen_submission_id)
                if existing_docs:
                    st.markdown("---")
                    st.subheader("Previously Generated Documents")
                    for doc in existing_docs:
                        st.write(f"- **{doc['document_type']}** (v{doc['version']}) - Generated: {doc['generated_at']}")

                st.markdown("---")

                # Regenerate button
                if st.button("🔄 Regenerate All Documents", type="primary", use_container_width=True):
                    with st.spinner("Generating documents..."):
                        try:
                            # Prepare form_data from database
                            extended_data = full_data.get('extended_data', {}) or {}

                            form_data = {
                                **full_data,
                                'extended_data': extended_data,
                                'document_types': features.get('document_types', []),
                                'core_features': features.get('core', []),
                                'validation_features': features.get('validation', []),
                                'integrations': features.get('integrations', []),
                                'governance_features': features.get('governance', []),
                            }

                            # Generate documents
                            output_dir = Path("generated_documents")
                            doc_gen = DocumentGenerator(output_dir, db_manager=db_manager)
                            documents = doc_gen.generate_all_documents(form_data, regen_submission_id)

                            if documents.get('sow'):
                                sow_path = documents['sow']
                                sow_docx_path = documents.get('sow_docx')
                                sow_docx_bytes = documents.get('sow_docx_bytes')
                                success_contract_path = documents.get('success_contract')
                                solution_design_path = documents.get('solution_design')

                                # Save to database
                                db_manager.save_generated_document(
                                    submission_id=regen_submission_id,
                                    document_type='sow',
                                    file_path=sow_path,
                                    file_size_bytes=Path(sow_path).stat().st_size if Path(sow_path).exists() else None
                                )

                                if sow_docx_path:
                                    db_manager.save_generated_document(
                                        submission_id=regen_submission_id,
                                        document_type='sow_docx',
                                        file_path=sow_docx_path,
                                        file_size_bytes=Path(sow_docx_path).stat().st_size if Path(sow_docx_path).exists() else None
                                    )

                                if success_contract_path:
                                    db_manager.save_generated_document(
                                        submission_id=regen_submission_id,
                                        document_type='success_contract',
                                        file_path=success_contract_path,
                                        file_size_bytes=Path(success_contract_path).stat().st_size if Path(success_contract_path).exists() else None
                                    )

                                if solution_design_path:
                                    db_manager.save_generated_document(
                                        submission_id=regen_submission_id,
                                        document_type='solution_design',
                                        file_path=solution_design_path,
                                        file_size_bytes=Path(solution_design_path).stat().st_size if Path(solution_design_path).exists() else None
                                    )

                                st.success("✅ Documents regenerated successfully!")

                                # Read content for downloads
                                with open(sow_path, 'r', encoding='utf-8') as f:
                                    sow_content = f.read()

                                success_contract_content = ""
                                if success_contract_path and Path(success_contract_path).exists():
                                    with open(success_contract_path, 'r', encoding='utf-8') as f:
                                        success_contract_content = f.read()

                                solution_design_content = ""
                                if solution_design_path and Path(solution_design_path).exists():
                                    with open(solution_design_path, 'r', encoding='utf-8') as f:
                                        solution_design_content = f.read()

                                # Download buttons
                                st.markdown("### 📥 Download Documents")

                                col1, col2, col3 = st.columns(3)

                                with col1:
                                    if sow_docx_bytes:
                                        st.download_button(
                                            label="📄 SOW - Word (.docx)",
                                            data=sow_docx_bytes,
                                            file_name=Path(sow_docx_path).name if sow_docx_path else "Statement_of_Work.docx",
                                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                            use_container_width=True,
                                            type="primary"
                                        )

                                    st.download_button(
                                        label="📝 SOW - Markdown (.md)",
                                        data=sow_content,
                                        file_name=Path(sow_path).name,
                                        mime="text/markdown",
                                        use_container_width=True
                                    )

                                with col2:
                                    if success_contract_content:
                                        st.download_button(
                                            label="📋 Success Contract (.md)",
                                            data=success_contract_content,
                                            file_name=Path(success_contract_path).name,
                                            mime="text/markdown",
                                            use_container_width=True
                                        )

                                with col3:
                                    if solution_design_content:
                                        st.download_button(
                                            label="🏗️ Solution Design (.md)",
                                            data=solution_design_content,
                                            file_name=Path(solution_design_path).name,
                                            mime="text/markdown",
                                            use_container_width=True
                                        )

                                # Preview
                                with st.expander("👁️ Preview SOW"):
                                    st.markdown(sow_content)

                                if success_contract_content:
                                    with st.expander("👁️ Preview Success Contract"):
                                        st.markdown(success_contract_content)

                        except Exception as e:
                            st.error(f"❌ Error generating documents: {e}")
                            logger.error(f"Error regenerating documents: {e}")

# Sidebar
with st.sidebar:
    st.markdown("### 📊 Quick Stats")

    if submissions:
        st.metric("Total Submissions", len(submissions))

        # By status
        st.markdown("**By Status:**")
        status_counts = {}
        for s in submissions:
            status = s['status']
            status_counts[status] = status_counts.get(status, 0) + 1

        for status, count in status_counts.items():
            st.write(f"- {status.capitalize()}: {count}")

        # By type
        st.markdown("**By Type:**")
        type_counts = {}
        for s in submissions:
            ptype = s['project_type']
            type_counts[ptype] = type_counts.get(ptype, 0) + 1

        for ptype, count in type_counts.items():
            st.write(f"- {ptype}: {count}")
    else:
        st.info("No data yet")

    st.markdown("---")
    st.markdown("### 💡 Tips")
    st.info("""
    - Use **Overview** for a quick summary
    - Use **Stakeholder Assignments** to see who's working on what
    - Use **Edit Submission** to update data
    - Use **Regenerate Documents** to create new docs after edits
    """)
