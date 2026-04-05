"""
Feature Management Page
Configure features available for selection in forms
"""

import streamlit as st
import json
from utils.logger import logger

# Page configuration
st.set_page_config(page_title="Feature Management", page_icon="⚙️", layout="wide")

# Initialize
if 'db_manager' not in st.session_state:
    st.error("Database not initialized. Please return to home page.")
    st.stop()

db_manager = st.session_state.db_manager

# Page header
st.title("⚙️ Feature Management")
st.markdown("Manage features available for selection in onboarding forms")
st.markdown("---")

# Tabs for different feature categories
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10 = st.tabs([
    "🤝 Professional Services",
    "🖥️ Hypatos Studio",
    "📊 Hypatos Insights",
    "📄 Document Processing",
    "🌐 Translation AI",
    "🔍 Data Enrichment",
    "🔗 Integration",
    "📦 Archiving",
    "📋 Requirements & Solutions",
    "➕ Add New Feature"
])

# Helper function to display and edit features
def display_feature_table(category: str):
    """Display features for a specific category"""
    features = db_manager.get_features_by_category(category)

    if not features:
        st.info(f"No {category} features configured yet. Add one using the 'Add New Feature' tab.")
        return

    st.write(f"**{len(features)} feature(s) in this category**")

    for feature in features:
        with st.expander(f"{feature['feature_name']} ({feature['feature_code']})", expanded=False):
            col1, col2 = st.columns([3, 1])

            with col1:
                st.write(f"**Code:** {feature['feature_code']}")
                st.write(f"**Description:** {feature.get('description', 'N/A')}")
                st.write(f"**Default Enabled:** {'Yes' if feature.get('default_enabled') else 'No'}")
                if feature.get('default_use_cases'):
                    use_cases = json.loads(feature['default_use_cases']) if isinstance(feature['default_use_cases'], str) else feature['default_use_cases']
                    if use_cases:
                        st.write(f"**Default for Use Cases:** {', '.join(use_cases)}")
                st.write(f"**Display Order:** {feature.get('display_order', 0)}")
                st.write(f"**Active:** {'Yes' if feature.get('active') else 'No'}")

                if feature.get('template_placeholder'):
                    st.write(f"**Template Placeholder:** {feature['template_placeholder']}")

                if feature.get('affects_documents'):
                    docs = json.loads(feature['affects_documents']) if isinstance(feature['affects_documents'], str) else feature['affects_documents']
                    st.write(f"**Affects Documents:** {', '.join(docs)}")

                # Effort fields
                int_days = feature.get('internal_effort_days')
                int_mult = feature.get('internal_effort_multiplier')
                ext_days = feature.get('external_effort_days')
                ext_mult = feature.get('external_effort_multiplier')
                if any(v is not None for v in [int_days, int_mult, ext_days, ext_mult]):
                    st.markdown("**Effort Estimation:**")
                    if int_days is not None or int_mult is not None:
                        st.caption(f"🔒 Internal: {int_days or '—'} PD × {int_mult or '—'}")
                    if ext_days is not None or ext_mult is not None:
                        st.caption(f"👤 Customer: {ext_days or '—'} PD × {ext_mult or '—'}")

            with col2:
                # Edit button
                if st.button("✏️ Edit", key=f"edit_{feature['id']}", use_container_width=True):
                    st.session_state.editing_feature = feature
                    st.rerun()

                # Toggle active status
                new_status = not feature.get('active', True)
                action_label = "🗑️ Deactivate" if feature.get('active', True) else "✅ Activate"
                if st.button(action_label, key=f"toggle_{feature['id']}", use_container_width=True):
                    db_manager.toggle_feature_active(feature['id'], new_status)
                    st.success(f"Feature {'activated' if new_status else 'deactivated'}!")
                    st.rerun()

# Display features by category in each tab
with tab1:
    st.header("Professional Services")
    display_feature_table("professional_services")

with tab2:
    st.header("Hypatos Studio")
    display_feature_table("hypatos_studio")

with tab3:
    st.header("Hypatos Insights")
    display_feature_table("hypatos_insights")

with tab4:
    st.header("Document Processing")
    display_feature_table("document_processing")

with tab5:
    st.header("Translation AI")
    display_feature_table("translation_ai")

with tab6:
    st.header("Data Enrichment")
    display_feature_table("data_enrichment")

with tab7:
    st.header("Integration")
    display_feature_table("integration")

with tab8:
    st.header("Archiving")
    display_feature_table("archiving")

with tab9:
    st.header("Requirements & Solutions")
    st.markdown("Define requirement-solution mappings per feature. These will be used in the Solution Design Document.")

    # Get all features for the dropdown
    all_features = db_manager.get_all_features()
    active_features = [f for f in all_features if f.get('active', True)]

    if not active_features:
        st.info("No active features found. Add features first.")
    else:
        # Feature selector
        feature_options = {f['feature_name']: f['feature_code'] for f in active_features}
        selected_feature_name = st.selectbox(
            "Select Feature",
            options=list(feature_options.keys()),
            help="Select a feature to manage its requirement-solution mappings"
        )
        selected_feature_code = feature_options[selected_feature_name]

        st.markdown("---")

        # Load existing requirements for this feature
        requirements = db_manager.get_requirements_by_feature(selected_feature_code)

        # Display existing rows as an editable table
        if requirements:
            st.markdown(f"**{len(requirements)} requirement(s) for {selected_feature_name}:**")

            for req in requirements:
                with st.expander(f"#{req['id']} — {req['requirement'][:60]}{'...' if len(req['requirement']) > 60 else ''}", expanded=False):
                    col1, col2 = st.columns([4, 1])

                    with col1:
                        with st.form(f"edit_req_{req['id']}"):
                            edit_req = st.text_input("Requirement *", value=req['requirement'], key=f"req_r_{req['id']}")
                            edit_desc = st.text_area("Description", value=req.get('description', ''), key=f"req_d_{req['id']}", height=80)
                            edit_sol = st.text_area("Solution", value=req.get('solution', ''), key=f"req_s_{req['id']}", height=80)
                            edit_order = st.number_input("Display Order", value=req.get('display_order', 0), min_value=0, key=f"req_o_{req['id']}")

                            save_col, _ = st.columns([1, 3])
                            with save_col:
                                if st.form_submit_button("💾 Save", type="primary", use_container_width=True):
                                    if edit_req.strip():
                                        db_manager.update_requirement(req['id'], {
                                            'requirement': edit_req,
                                            'description': edit_desc,
                                            'solution': edit_sol,
                                            'display_order': edit_order
                                        })
                                        st.success("Saved!")
                                        st.rerun()
                                    else:
                                        st.error("Requirement field cannot be empty.")

                    with col2:
                        st.markdown("<br>", unsafe_allow_html=True)
                        if st.button("🗑️ Delete", key=f"del_req_{req['id']}", use_container_width=True):
                            db_manager.delete_requirement(req['id'])
                            st.rerun()
        else:
            st.info(f"No requirements defined for **{selected_feature_name}** yet.")

        st.markdown("---")
        st.subheader("➕ Add New Requirement")

        with st.form("add_requirement_form", clear_on_submit=True):
            new_req = st.text_input("Requirement *", placeholder="e.g., System must extract invoice header data")
            new_desc = st.text_area("Description", placeholder="Detailed description of the requirement", height=80)
            new_sol = st.text_area("Solution", placeholder="How Hypatos addresses this requirement", height=80)
            new_order = st.number_input("Display Order", min_value=0, value=len(requirements))

            if st.form_submit_button("➕ Add Requirement", type="primary"):
                if new_req.strip():
                    db_manager.add_requirement({
                        'feature_code': selected_feature_code,
                        'requirement': new_req,
                        'description': new_desc,
                        'solution': new_sol,
                        'display_order': new_order
                    })
                    st.success(f"Requirement added for **{selected_feature_name}**!")
                    st.rerun()
                else:
                    st.error("Requirement field is required.")

with tab10:
    st.header("Add New Feature")

    # Check if editing an existing feature
    editing_feature = st.session_state.get('editing_feature', None)

    if editing_feature:
        st.info(f"📝 Editing feature: {editing_feature['feature_name']}")
        if st.button("❌ Cancel Edit"):
            del st.session_state.editing_feature
            st.rerun()

    with st.form("feature_form", clear_on_submit=True):
        st.subheader("Feature Details")

        col1, col2 = st.columns(2)

        with col1:
            feature_code = st.text_input(
                "Feature Code *",
                value=editing_feature['feature_code'] if editing_feature else "",
                help="Unique identifier for this feature (e.g., 'INVOICE_PROCESSING')",
                disabled=bool(editing_feature)  # Can't change code when editing
            )

            feature_name = st.text_input(
                "Feature Name *",
                value=editing_feature['feature_name'] if editing_feature else "",
                help="Display name shown in the form"
            )

            feature_category = st.selectbox(
                "Category *",
                options=["professional_services", "hypatos_studio", "hypatos_insights", "document_processing", "translation_ai", "data_enrichment", "integration", "archiving"],
                index=["professional_services", "hypatos_studio", "hypatos_insights", "document_processing", "translation_ai", "data_enrichment", "integration", "archiving"].index(editing_feature['feature_category']) if editing_feature and editing_feature['feature_category'] in ["professional_services", "hypatos_studio", "hypatos_insights", "document_processing", "translation_ai", "data_enrichment", "integration", "archiving"] else 0
            )

        with col2:
            default_enabled = st.checkbox(
                "Default Enabled",
                value=editing_feature.get('default_enabled', False) if editing_feature else False,
                help="Should this feature be selected by default in new forms?"
            )

            display_order = st.number_input(
                "Display Order",
                min_value=0,
                value=editing_feature.get('display_order', 0) if editing_feature else 0,
                help="Order in which this feature appears (lower numbers first)"
            )

            active = st.checkbox(
                "Active",
                value=editing_feature.get('active', True) if editing_feature else True,
                help="Only active features are shown in forms"
            )

        default_use_cases = st.multiselect(
            "Default for Use Cases",
            options=[
                "Invoice Processing Automation",
                "Order to Cash Automation",
                "Delivery Note Automation",
                "Order Confirmation Automation",
                "Travel Expense Automation"
            ],
            default=json.loads(editing_feature['default_use_cases']) if editing_feature and editing_feature.get('default_use_cases') else [],
            help="This feature will be auto-selected when any of these use cases are chosen"
        )

        description = st.text_area(
            "Description",
            value=editing_feature.get('description', '') if editing_feature else "",
            help="Detailed description of what this feature does",
            height=100
        )

        template_placeholder = st.text_input(
            "Template Placeholder",
            value=editing_feature.get('template_placeholder', '') if editing_feature else "",
            help="Placeholder variable in templates (e.g., '{{FEATURE_NAME}}')"
        )

        affects_documents = st.multiselect(
            "Affects Documents",
            options=["Success Contract", "Statement of Work", "Solution Design"],
            default=json.loads(editing_feature['affects_documents']) if editing_feature and editing_feature.get('affects_documents') else [],
            help="Which documents are affected by this feature?"
        )

        st.markdown("---")
        st.subheader("Effort Estimation")

        effort_col1, effort_col2 = st.columns(2)

        with effort_col1:
            st.markdown("**🔒 Internal (not shown in customer documents)**")
            internal_effort_days = st.number_input(
                "Internal Effort (Person Days)",
                min_value=0.0,
                step=0.5,
                value=float(editing_feature['internal_effort_days']) if editing_feature and editing_feature.get('internal_effort_days') is not None else 0.0,
                help="Estimated Hypatos team effort in person days"
            )
            internal_effort_multiplier = st.number_input(
                "Internal Effort Multiplier",
                min_value=0.0,
                step=0.1,
                value=float(editing_feature['internal_effort_multiplier']) if editing_feature and editing_feature.get('internal_effort_multiplier') is not None else 1.0,
                help="Multiplier applied to the internal effort (e.g. 1.5 for complex setups)"
            )

        with effort_col2:
            st.markdown("**👤 Customer Effort**")
            external_effort_days = st.number_input(
                "Customer Effort (Person Days)",
                min_value=0.0,
                step=0.5,
                value=float(editing_feature['external_effort_days']) if editing_feature and editing_feature.get('external_effort_days') is not None else 0.0,
                help="Estimated customer-side effort in person days"
            )
            external_effort_multiplier = st.number_input(
                "Customer Effort Multiplier",
                min_value=0.0,
                step=0.1,
                value=float(editing_feature['external_effort_multiplier']) if editing_feature and editing_feature.get('external_effort_multiplier') is not None else 1.0,
                help="Multiplier applied to the customer effort"
            )

        st.markdown("---")

        col1, col2, col3 = st.columns([2, 1, 1])

        with col1:
            st.caption("* Required fields")

        with col2:
            submitted = st.form_submit_button(
                "💾 Update Feature" if editing_feature else "➕ Add Feature",
                type="primary",
                use_container_width=True
            )

        with col3:
            if editing_feature and st.form_submit_button("❌ Cancel", use_container_width=True):
                del st.session_state.editing_feature
                st.rerun()

    if submitted:
        # Validate required fields
        if not feature_code or not feature_name or not feature_category:
            st.error("❌ Please fill in all required fields (Feature Code, Name, and Category)")
        else:
            try:
                feature_data = {
                    'feature_code': feature_code,
                    'feature_name': feature_name,
                    'feature_category': feature_category,
                    'description': description,
                    'default_enabled': default_enabled,
                    'default_use_cases': json.dumps(default_use_cases),
                    'template_placeholder': template_placeholder,
                    'affects_documents': json.dumps(affects_documents),
                    'display_order': display_order,
                    'active': active,
                    'internal_effort_days': internal_effort_days if internal_effort_days != 0.0 else None,
                    'internal_effort_multiplier': internal_effort_multiplier if internal_effort_multiplier != 1.0 else None,
                    'external_effort_days': external_effort_days if external_effort_days != 0.0 else None,
                    'external_effort_multiplier': external_effort_multiplier if external_effort_multiplier != 1.0 else None,
                }

                if editing_feature:
                    # Update existing feature
                    db_manager.update_feature(editing_feature['id'], feature_data)
                    st.success(f"✅ Feature '{feature_name}' updated successfully!")
                    del st.session_state.editing_feature
                else:
                    # Add new feature
                    db_manager.add_feature(feature_data)
                    st.success(f"✅ Feature '{feature_name}' added successfully!")

                st.rerun()

            except Exception as e:
                st.error(f"❌ Error saving feature: {e}")
                logger.error(f"Error saving feature: {e}")

# Sidebar info
with st.sidebar:
    st.markdown("### 📊 Feature Statistics")

    try:
        all_features = db_manager.get_all_features()
        active_features = [f for f in all_features if f.get('active', True)]

        st.metric("Total Features", len(all_features))
        st.metric("Active Features", len(active_features))

        # Count by category
        categories = {}
        for feature in active_features:
            cat = feature['feature_category']
            categories[cat] = categories.get(cat, 0) + 1

        st.markdown("**By Category:**")
        for cat, count in categories.items():
            st.write(f"- {cat}: {count}")

    except Exception as e:
        st.warning("Could not load feature statistics")
        logger.error(f"Error loading feature stats: {e}")

    st.markdown("---")
    st.markdown("### 💡 Tips")
    st.info("""
    - **Feature Code** must be unique and cannot be changed after creation
    - **Display Order** determines the order features appear in forms
    - Deactivated features won't appear in new forms but remain in the database
    - Use **Template Placeholder** to reference features in document templates
    """)
