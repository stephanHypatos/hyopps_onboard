"""
New Submission Form
Main form for creating onboarding submissions
"""

import streamlit as st
from datetime import datetime, date

from config.form_questions import FORM_SECTIONS, PROJECT_TYPE_SUCCESS_CRITERIA, USE_CASE_OBJECTIVES
from modules.form_handler import FormHandler
from modules.validation import FormValidator
from components.feature_selector import get_selected_features_summary, render_feature_section
from utils.logger import logger


# Page configuration
st.set_page_config(page_title="New Submission", page_icon="📝", layout="wide")

# Initialize
if 'db_manager' not in st.session_state:
    st.error("Database not initialized. Please return to home page.")
    st.stop()

db_manager = st.session_state.db_manager
form_handler = FormHandler(db_manager)
validator = FormValidator()

# Initialize form state
form_handler.initialize_form_state()

# Page header
editing_mode = st.session_state.get('editing_submission_id') is not None

if editing_mode:
    st.title("✏️ Edit Onboarding Submission")
    st.warning(f"📝 Editing Submission ID: {st.session_state.editing_submission_id}")
    st.markdown("Update the form below and click 'Update Submission' to save changes")
else:
    st.title("📝 New Onboarding Submission")
    st.markdown("Fill out the form below to generate your onboarding documents")

# Mock data button
col1, col2 = st.columns([3, 1])
with col2:
    if st.button("🎲 Fill with Mock Data", type="secondary", use_container_width=True):
        # Populate session state with mock data
        st.session_state.customer_name = "Acme Corporation"
        st.session_state.project_name = "Next Generation AI for Document Automation – Accounts Payables"
        st.session_state.industry = "Manufacturing"
        st.session_state.company_overview = "Global manufacturing company with operations across EMEA and North America."
        st.session_state.regions_operation = ["EMEA", "North America", "APAC"]
        st.session_state.number_subsidiaries = 15
        st.session_state.languages = ["English", "German", "French"]

        st.session_state.main_objectives = USE_CASE_OBJECTIVES.get("Invoice Processing Automation", [])
        st.session_state.top_three_pain_points = "1. Manual data entry is time-consuming and error-prone\n2. Lack of visibility into invoice status\n3. High exception handling costs"
        st.session_state.use_cases = "Invoice Processing Automation"
        st.session_state._last_use_case = "Invoice Processing Automation"

        st.session_state.annual_document_volume = 120000
        st.session_state.cost_per_document = 8.50
        st.session_state.processing_time_minutes = 15
        st.session_state.current_automation_percentage = 30
        st.session_state.supplier_customer_count = 450

        st.session_state.project_type = "Pilot"
        st.session_state._last_project_type = "Pilot"  # Track to prevent rerun loop
        st.session_state.project_start_date = date(2026, 3, 1)
        st.session_state.go_live_date = date(2026, 6, 1)
        st.session_state.project_background = "This project validates the business benefits of Hypatos' AI-powered Document Automation solution by processing real transactions against historical and master data. The solution will reflect the customer's current and/or target processes, with IT landscape integration included for Pilot projects, enabling seamless transition to production upon successful validation."
        st.session_state.success_criteria = [
            "Standard Agentic Setup is configured",
            "Touchless Rate: 40% of 80% of all transactions are fully touchless (one fiscal year)",
            "100% Duplicate Detection",
            "Manual Validation performed in Hypatos Studio (50 documents (25 FI / 25 MM))",
            "End-to-End Integration",
            "Special Requirements implemented (max 10h additional effort)"
        ]
        st.session_state.success_criteria_custom = ""
        st.session_state.go_live_regions = "Germany, UK, France"
        st.session_state.rollout_regions = "Spain, Italy, Poland (Phase 2)"
        st.session_state.project_risks = "Data quality in legacy systems, change management, resource availability during peak season"
        st.session_state.language_constraints = "No language constraints - English is fine"

        # Stakeholders - Customer
        st.session_state.project_sponsor_name = "John Smith"
        st.session_state.project_sponsor_email = "john.smith@acme.com"
        st.session_state.project_lead_name = "Sarah Johnson"
        st.session_state.project_lead_email = "sarah.johnson@acme.com"
        st.session_state.business_lead_name = "Michael Brown"
        st.session_state.business_lead_email = "michael.brown@acme.com"
        st.session_state.technical_lead_name = "David Wilson"
        st.session_state.technical_lead_email = "david.wilson@acme.com"
        st.session_state.ap_accountants_lead_name = "Emma Davis"
        st.session_state.ap_accountants_lead_email = "emma.davis@acme.com"

        # Stakeholders - Hypatos
        st.session_state.ae_name = "Alex Turner"
        st.session_state.ae_email = "alex.turner@hypatos.ai"
        st.session_state.sa_name = "Maria Garcia"
        st.session_state.sa_email = "maria.garcia@hypatos.ai"
        st.session_state.pm_name = "James Miller"
        st.session_state.pm_email = "james.miller@hypatos.ai"

        # Technical
        st.session_state.target_erp = "SAP S/4HANA"
        st.session_state.sap_addon_concerns = "Need to schedule installation during maintenance window. Security review required."
        st.session_state.current_workflow = "custom workflow"
        st.session_state.existing_services = "Kofax for scanning, OpenText for archiving, custom Excel macros for validation"
        st.session_state.document_receipt_channels = ["Email", "Scan", "Portal"]
        st.session_state.data_points_current = "Vendor, Invoice Number, Date, Amount, Tax, PO Number, GL Account, Cost Center"
        st.session_state.number_erp_systems = 1

        # Discovery details
        st.session_state.users_work_in_studio = "Users work in Studio"
        st.session_state.supplier_guidelines = "Yes, we have vendor guidelines requiring PDF format, one invoice per email, subject line format: [PO#] Invoice [Invoice#]"
        st.session_state.file_formats_received = ["PDF", "PDF/A", "TIFF"]
        st.session_state.poor_quality_scans = "Sometimes"
        st.session_state.multi_invoice_documents = "Sometimes"
        st.session_state.out_of_scope_handling = "Forward"
        st.session_state.po_nonpo_distribution = "70% PO, 30% Non-PO"
        st.session_state.po_types_common = ["Standard PO", "Service PO"]

        st.success("✅ Form filled with mock data!")
        st.rerun()

st.markdown("---")

# Helper function to render question based on type
def render_question(question):
    """Render a single form question based on its type"""
    q_id = question["id"]
    label = question["label"]
    q_type = question["type"]
    required = question.get("required", False)

    # Add asterisk for required fields
    if required:
        label = f"{label} *"

    # Get help text
    help_text = question.get("help", None)

    # Apply default value if not already set in session state
    default_value = question.get("default", None)
    if default_value is not None and q_id not in st.session_state:
        st.session_state[q_id] = default_value

    # Render based on type
    if q_type == "text":
        value = st.text_input(
            label,
            key=q_id,
            placeholder=question.get("placeholder", ""),
            help=help_text
        )

    elif q_type == "textarea":
        value = st.text_area(
            label,
            key=q_id,
            height=question.get("rows", 3) * 30,
            placeholder=question.get("placeholder", ""),
            help=help_text
        )

    elif q_type == "number":
        value = st.number_input(
            label,
            key=q_id,
            min_value=0,
            step=1,
            help=help_text
        )

    elif q_type == "email":
        value = st.text_input(
            label,
            key=q_id,
            placeholder="user@company.com",
            help=help_text
        )

    elif q_type == "date":
        value = st.date_input(
            label,
            key=q_id,
            help=help_text,
            value=None
        )

    elif q_type == "select":
        options = question.get("options", [])
        value = st.selectbox(
            label,
            options=[""] + options,
            key=q_id,
            help=help_text
        )

    elif q_type == "multiselect":
        options = question.get("options", [])
        # Special handling for success_criteria to show project-type specific options
        if q_id == "success_criteria":
            project_type = st.session_state.get('project_type', '')
            if project_type and project_type in PROJECT_TYPE_SUCCESS_CRITERIA:
                # Show info about default criteria
                st.info(f"📋 Default criteria for **{project_type}** project are pre-selected. You can modify if needed.")

                # Check if we need to update defaults (project type changed or first load)
                last_project_type = st.session_state.get('_last_project_type', '')
                current_criteria = st.session_state.get('success_criteria', [])

                if project_type != last_project_type:
                    # Project type changed - update to new defaults
                    st.session_state['_last_project_type'] = project_type
                    st.session_state['success_criteria'] = PROJECT_TYPE_SUCCESS_CRITERIA[project_type].copy()

            value = st.multiselect(
                label,
                options=options,
                key=q_id,
                help=help_text
            )
        else:
            value = st.multiselect(
                label,
                options=options,
                key=q_id,
                help=help_text
            )

    else:
        st.warning(f"Unknown question type: {q_type}")
        value = None

    return value


# Use Cases selector OUTSIDE the form (to dynamically update objectives and features)
st.subheader("🎯 Use Case")
st.caption("Select the use case to automatically set the project objectives and default features")

use_case_options = ["", "Invoice Processing Automation", "Order to Cash Automation", "Delivery Note Automation", "Order Confirmation Automation", "Travel Expense Automation"]
selected_use_case = st.selectbox(
    "Use cases to be automated with Hypatos *",
    options=use_case_options,
    key="use_cases",
    help="Select the primary use case for this project"
)

# Update objectives and features based on use case selection
if selected_use_case and selected_use_case in USE_CASE_OBJECTIVES:
    last_use_case = st.session_state.get('_last_use_case', '')
    if selected_use_case != last_use_case:
        st.session_state['_last_use_case'] = selected_use_case
        st.session_state['main_objectives'] = USE_CASE_OBJECTIVES[selected_use_case].copy()
        # Clear feature selections so they get re-initialized based on new use case
        for key in ['selected_professional_services', 'selected_hypatos_studio', 'selected_document_processing',
                     'selected_translation_ai', 'selected_data_enrichment', 'selected_integration', 'selected_archiving']:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

    st.success(f"Objectives and default features set for **{selected_use_case}**")
elif not selected_use_case:
    st.info("Select a use case above to auto-populate project objectives and features")

st.markdown("---")

# Feature section OUTSIDE the form (allows interactive checkboxes/sliders)
with st.expander("🎯 Features & Capabilities", expanded=False):
    render_feature_section(db_manager)

st.markdown("---")

# Project Type selector OUTSIDE the form (to dynamically update success criteria)
st.subheader("📋 Project Type")
st.caption("Select the project type to automatically set the appropriate success criteria")

project_type_options = ["", "Custom Demo", "PoC", "Pilot"]
selected_project_type = st.selectbox(
    "Project Type *",
    options=project_type_options,
    key="project_type",
    help="PoC Projects have reduced scope and integration is not part of the project"
)

# Update success criteria based on project type selection
if selected_project_type and selected_project_type in PROJECT_TYPE_SUCCESS_CRITERIA:
    # Check if project type changed
    last_project_type = st.session_state.get('_last_project_type', '')
    if selected_project_type != last_project_type:
        st.session_state['_last_project_type'] = selected_project_type
        st.session_state['success_criteria'] = PROJECT_TYPE_SUCCESS_CRITERIA[selected_project_type].copy()
        st.rerun()

    # Show the current success criteria for this project type
    st.success(f"✅ Success criteria set for **{selected_project_type}** project:")
    for criterion in PROJECT_TYPE_SUCCESS_CRITERIA[selected_project_type]:
        st.write(f"  • {criterion}")
elif not selected_project_type:
    st.info("👆 Select a project type above to set the success criteria")

st.markdown("---")

# Create form
with st.form("onboarding_form", clear_on_submit=False):

    # Render all sections
    for section_id, section_data in FORM_SECTIONS.items():
        with st.expander(
            f"{section_data['icon']} {section_data['title']}",
            expanded=section_data.get('expanded', False)
        ):
            # Show description if available
            if 'description' in section_data:
                st.caption(section_data['description'])

            # Render questions in this section
            questions = section_data['questions']

            # For stakeholders, use columns for name+email pairs
            if section_id == "stakeholders":
                for i in range(0, len(questions), 2):
                    if i + 1 < len(questions):
                        col1, col2 = st.columns(2)
                        with col1:
                            render_question(questions[i])  # Name
                        with col2:
                            render_question(questions[i + 1])  # Email
                    else:
                        render_question(questions[i])
            else:
                # Regular rendering
                for question in questions:
                    # Skip fields rendered outside the form
                    if question["id"] in ("project_type", "use_cases"):
                        continue

                    # Check if question has a condition
                    condition = question.get("condition", None)
                    if condition:
                        # Simple condition check (can be enhanced)
                        # For now, just show all questions
                        pass

                    render_question(question)

    st.markdown("---")

    # Form submission buttons - different buttons for editing vs creating
    if editing_mode:
        col1, col2, col3, col4 = st.columns([2, 1, 1, 1])

        with col1:
            st.caption("* Required fields")

        with col2:
            update_submission = st.form_submit_button(
                "💾 Update Submission",
                type="primary",
                use_container_width=True
            )

        with col3:
            preview = st.form_submit_button(
                "👁️ Preview",
                type="secondary",
                use_container_width=True
            )

        with col4:
            generate = st.form_submit_button(
                "✨ Generate Documents",
                type="secondary",
                use_container_width=True
            )

        # Variables for non-editing mode (set to False)
        save_draft = False
    else:
        col1, col2, col3, col4 = st.columns([2, 1, 1, 1])

        with col1:
            st.caption("* Required fields")

        with col2:
            save_draft = st.form_submit_button(
                "💾 Save Draft",
                type="secondary",
                use_container_width=True
            )

        with col3:
            preview = st.form_submit_button(
                "👁️ Preview",
                type="secondary",
                use_container_width=True
            )

        with col4:
            generate = st.form_submit_button(
                "✨ Generate Documents",
                type="primary",
                use_container_width=True
            )

        # Variables for editing mode (set to False)
        update_submission = False


# Handle form submission
if save_draft:
    st.info("Saving draft...")

    # Collect form data
    form_data = form_handler.collect_form_data()

    # Validate (non-strict for drafts)
    errors = validator.validate_form_data(form_data, strict=False)

    if errors:
        st.warning("⚠️ Some fields have issues, but draft saved anyway:")
        for error in errors[:5]:  # Show first 5 errors
            st.warning(f"• {error}")

    try:
        submission_id = form_handler.save_submission(form_data, status='draft')
        st.success(f"✅ Draft saved successfully! Submission ID: {submission_id}")
    except Exception as e:
        st.error(f"❌ Error saving draft: {e}")
        logger.error(f"Error saving draft: {e}")


if update_submission:
    st.info("Updating submission...")

    # Collect form data
    form_data = form_handler.collect_form_data()

    # Validate (non-strict for updates)
    errors = validator.validate_form_data(form_data, strict=False)

    if errors:
        st.warning("⚠️ Some fields have issues:")
        for error in errors[:5]:  # Show first 5 errors
            st.warning(f"• {error}")

    try:
        # Update uses the same save method but with the existing submission_id
        # The database will need to handle updates (currently saves new entries)
        # For now, we'll save a new version and mark as updated
        submission_id = st.session_state.editing_submission_id

        # Delete old submission and create new one
        # TODO: Implement proper UPDATE in DatabaseManager
        # For MVP, we'll just save with status update
        form_data['submission_id'] = submission_id
        new_submission_id = form_handler.save_submission(form_data, status='draft')

        st.success(f"✅ Submission updated! New version saved as ID: {new_submission_id}")
        st.info("💡 Note: A new version was created. Original submission preserved.")

        # Clear editing mode
        if st.button("✅ Done - Clear Form"):
            del st.session_state.editing_submission_id
            form_handler.clear_form()
            st.rerun()

    except Exception as e:
        st.error(f"❌ Error updating submission: {e}")
        logger.error(f"Error updating submission: {e}")


if preview:
    st.info("Generating preview...")

    # Collect form data
    form_data = form_handler.collect_form_data()

    # Validate
    errors = validator.validate_form_data(form_data, strict=False)

    if errors:
        st.error("⚠️ Please fix the following errors:")
        for error in errors:
            st.error(f"• {error}")
    else:
        # Show preview
        st.markdown("---")
        st.subheader("📋 Preview")

        st.write("### Basic Information")
        st.write(f"**Customer:** {form_data.get('customer_name', 'N/A')}")
        st.write(f"**Industry:** {form_data.get('industry', 'N/A')}")
        st.write(f"**Project Type:** {form_data.get('project_type', 'N/A')}")
        st.write(f"**Go-Live Date:** {form_data.get('go_live_date', 'N/A')}")

        st.write("### Objectives")
        objectives = form_data.get('main_objectives', [])
        if objectives:
            for obj in objectives:
                st.write(f"- {obj}")
        else:
            st.write("N/A")

        st.write("### Use Cases")
        st.write(form_data.get('use_cases', 'N/A'))

        st.write("### Key Stakeholders")
        st.write(f"**Project Sponsor:** {form_data.get('project_sponsor_name', 'N/A')} ({form_data.get('project_sponsor_email', 'N/A')})")
        st.write(f"**Project Lead:** {form_data.get('project_lead_name', 'N/A')} ({form_data.get('project_lead_email', 'N/A')})")

        st.info("📄 Documents will include: Success Contract, Statement of Work, Solution Design")


if generate:
    st.info("Generating documents...")

    # Collect form data
    form_data = form_handler.collect_form_data()

    # Strict validation for generation
    errors = validator.validate_form_data(form_data, strict=True)

    if errors:
        st.error("❌ Cannot generate documents. Please fix the following errors:")
        for error in errors:
            st.error(f"• {error}")
    else:
        try:
            # Save submission
            submission_id = form_handler.save_submission(form_data, status='completed')
            st.success(f"✅ Submission saved! ID: {submission_id}")

            # Generate documents
            from pathlib import Path
            from modules.document_generator import DocumentGenerator

            output_dir = Path("generated_documents")
            doc_gen = DocumentGenerator(output_dir, db_manager=db_manager)

            with st.spinner("Generating documents..."):
                documents = doc_gen.generate_all_documents(form_data, submission_id)

                if documents.get('sow'):
                    sow_path = documents['sow']
                    sow_docx_path = documents.get('sow_docx')
                    sow_docx_bytes = documents.get('sow_docx_bytes')
                    success_contract_path = documents.get('success_contract')
                    solution_design_path = documents.get('solution_design')

                    # Save documents to database
                    db_manager.save_generated_document(
                        submission_id=submission_id,
                        document_type='sow',
                        file_path=sow_path,
                        file_size_bytes=Path(sow_path).stat().st_size if Path(sow_path).exists() else None
                    )

                    if sow_docx_path:
                        db_manager.save_generated_document(
                            submission_id=submission_id,
                            document_type='sow_docx',
                            file_path=sow_docx_path,
                            file_size_bytes=Path(sow_docx_path).stat().st_size if Path(sow_docx_path).exists() else None
                        )

                    if success_contract_path:
                        db_manager.save_generated_document(
                            submission_id=submission_id,
                            document_type='success_contract',
                            file_path=success_contract_path,
                            file_size_bytes=Path(success_contract_path).stat().st_size if Path(success_contract_path).exists() else None
                        )

                    if solution_design_path:
                        db_manager.save_generated_document(
                            submission_id=submission_id,
                            document_type='solution_design',
                            file_path=solution_design_path,
                            file_size_bytes=Path(solution_design_path).stat().st_size if Path(solution_design_path).exists() else None
                        )

                    st.success("✅ Documents generated successfully!")

                    # Read markdown content for previews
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

                    # Statement of Work section
                    st.markdown("**Statement of Work**")
                    col1, col2 = st.columns(2)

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

                    with col2:
                        st.download_button(
                            label="📝 SOW - Markdown (.md)",
                            data=sow_content,
                            file_name=Path(sow_path).name,
                            mime="text/markdown",
                            use_container_width=True
                        )

                    # Success Contract section
                    if success_contract_content:
                        st.markdown("**Success Contract**")
                        col3, col4 = st.columns(2)

                        with col3:
                            st.download_button(
                                label="📋 Success Contract (.md)",
                                data=success_contract_content,
                                file_name=Path(success_contract_path).name,
                                mime="text/markdown",
                                use_container_width=True
                            )

                    # Solution Design section
                    if solution_design_content:
                        st.markdown("**Solution Design Document**")
                        col5, col6 = st.columns(2)

                        with col5:
                            st.download_button(
                                label="🏗️ Solution Design (.md)",
                                data=solution_design_content,
                                file_name=Path(solution_design_path).name,
                                mime="text/markdown",
                                use_container_width=True
                            )

                    st.info(f"📁 Documents saved to: `{output_dir}/`")

                    # Preview options
                    with st.expander("👁️ Preview Statement of Work"):
                        st.markdown(sow_content)

                    if success_contract_content:
                        with st.expander("👁️ Preview Success Contract"):
                            st.markdown(success_contract_content)

                    if solution_design_content:
                        with st.expander("👁️ Preview Solution Design"):
                            st.markdown(solution_design_content)

        except Exception as e:
            st.error(f"❌ Error: {e}")
            logger.error(f"Error generating documents: {e}")


# Sidebar helper
with st.sidebar:
    st.markdown("### 📊 Form Progress")

    # Count filled fields
    total_fields = sum(len(section['questions']) for section in FORM_SECTIONS.values())
    filled_fields = 0

    for section in FORM_SECTIONS.values():
        for question in section['questions']:
            value = st.session_state.get(question['id'])
            if value:
                filled_fields += 1

    progress = filled_fields / total_fields if total_fields > 0 else 0
    st.progress(progress)
    st.caption(f"{filled_fields} of {total_fields} fields filled ({progress:.0%})")

    st.markdown("---")
    st.markdown("### 💡 Tips")
    st.info("""
    - **Save Draft** frequently to avoid losing data
    - **Preview** to see what will be generated
    - **Required fields** marked with *
    - All projects are managed in English
    """)
