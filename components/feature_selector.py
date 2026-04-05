"""
Feature Selector Component
Displays available features from database for user selection
"""

import json
import streamlit as st
from typing import List, Dict, Any
from database.db_manager import DatabaseManager


def _is_default_for_use_case(feature: Dict, use_case: str) -> bool:
    """Check if a feature is a default for the given use case"""
    default_use_cases = feature.get('default_use_cases')
    if not default_use_cases:
        return False
    if isinstance(default_use_cases, str):
        try:
            default_use_cases = json.loads(default_use_cases)
        except (json.JSONDecodeError, TypeError):
            return False
    return use_case in default_use_cases if isinstance(default_use_cases, list) else False


def render_feature_section(db_manager: DatabaseManager):
    """
    Render complete feature selection section with tabs for each category

    Args:
        db_manager: Database manager instance
    """
    st.subheader("🎯 Features & Capabilities")
    st.caption("Select the features and capabilities needed for this project")

    # Create tabs for each feature category
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
        "🤝 Professional Services",
        "🖥️ Hypatos Studio",
        "📊 Hypatos Insights",
        "📄 Document Processing",
        "🌐 Translation AI",
        "🔍 Data Enrichment",
        "🔗 Integration",
        "📦 Archiving"
    ])

    with tab1:
        render_category_selector(db_manager, "professional_services", "Professional Services")

    with tab2:
        render_category_selector(db_manager, "hypatos_studio", "Hypatos Studio")

    with tab3:
        render_category_selector(db_manager, "hypatos_insights", "Hypatos Insights")

    with tab4:
        render_category_selector(db_manager, "document_processing", "Document Processing")

    with tab5:
        render_category_selector(db_manager, "translation_ai", "Translation AI")

    with tab6:
        render_category_selector(db_manager, "data_enrichment", "Data Enrichment")

    with tab7:
        render_category_selector(db_manager, "integration", "Integration")

    with tab8:
        render_category_selector(db_manager, "archiving", "Archiving")


def render_category_selector(db_manager: DatabaseManager, category: str, title: str):
    """Render feature selector for a category"""
    st.markdown(f"**Select {title.lower()}:**")

    # Get available features from database
    try:
        features = db_manager.get_active_features_by_category(category)
    except Exception as e:
        st.error(f"Error loading {title.lower()}: {e}")
        return

    if not features:
        st.info(f"ℹ️ No {title.lower()} configured yet.")
        st.caption("Go to Feature Management to add features.")
        return

    # Get currently selected use case
    current_use_case = st.session_state.get('use_cases', '')

    # Map category codes to session state keys
    _session_key_map = {
        'professional_services': 'selected_professional_services',
        'hypatos_studio': 'selected_hypatos_studio',
        'hypatos_insights': 'selected_hypatos_insights',
        'document_processing': 'selected_document_processing',
        'translation_ai': 'selected_translation_ai',
        'data_enrichment': 'selected_data_enrichment',
        'integration': 'selected_integration',
        'archiving': 'selected_archiving',
    }
    session_key = _session_key_map.get(category, f'selected_{category}_features')
    if session_key not in st.session_state:
        st.session_state[session_key] = []
        # Auto-select features that are defaults for the current use case
        for f in features:
            if current_use_case and _is_default_for_use_case(f, current_use_case):
                st.session_state[session_key].append({
                    'feature_code': f['feature_code'],
                    'feature_name': f['feature_name'],
                    'enabled': True,
                    'configuration': {}
                })
            elif f.get('default_enabled', False) and not current_use_case:
                st.session_state[session_key].append({
                    'feature_code': f['feature_code'],
                    'feature_name': f['feature_name'],
                    'enabled': True,
                    'configuration': {}
                })

    # Display available features
    selected_codes = [f['feature_code'] for f in st.session_state[session_key]]

    for feature in features:
        is_selected = feature['feature_code'] in selected_codes

        checkbox_val = st.checkbox(
            feature['feature_name'],
            value=is_selected,
            key=f"{category}_{feature['feature_code']}",
            help=feature.get('description', '')
        )

        if checkbox_val:
            # Add if not already selected
            if not is_selected:
                st.session_state[session_key].append({
                    'feature_code': feature['feature_code'],
                    'feature_name': feature['feature_name'],
                    'enabled': True,
                    'configuration': {}
                })
        else:
            # Remove if unchecked
            st.session_state[session_key] = [
                f for f in st.session_state[session_key]
                if f['feature_code'] != feature['feature_code']
            ]

    # Show summary
    if st.session_state[session_key]:
        st.success(f"✅ {len(st.session_state[session_key])} feature(s) selected")
    else:
        st.info("Select features above as needed")


def get_selected_features_summary() -> Dict[str, Any]:
    """Get summary of all selected features"""
    summary = {
        'professional_services': len(st.session_state.get('selected_professional_services', [])),
        'hypatos_studio': len(st.session_state.get('selected_hypatos_studio', [])),
        'hypatos_insights': len(st.session_state.get('selected_hypatos_insights', [])),
        'document_processing': len(st.session_state.get('selected_document_processing', [])),
        'translation_ai': len(st.session_state.get('selected_translation_ai', [])),
        'data_enrichment': len(st.session_state.get('selected_data_enrichment', [])),
        'integration': len(st.session_state.get('selected_integration', [])),
        'archiving': len(st.session_state.get('selected_archiving', [])),
    }

    summary['total'] = sum(summary.values())

    return summary
