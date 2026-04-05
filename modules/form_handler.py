"""
Form Handler
Manages form state and data collection
"""

import streamlit as st
from typing import Dict, Any, Optional
from database.db_manager import DatabaseManager
from utils.logger import logger


class FormHandler:
    """Manages form state and data collection"""

    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize form handler

        Args:
            db_manager: Database manager instance
        """
        self.db = db_manager
        self.form_data = {}

    def initialize_form_state(self):
        """Initialize session state for form"""
        if 'form_data' not in st.session_state:
            st.session_state.form_data = {}

        if 'current_submission_id' not in st.session_state:
            st.session_state.current_submission_id = None

    def collect_form_data(self) -> Dict[str, Any]:
        """
        Collect all form data from session state

        Returns:
            Dictionary with all form data
        """
        form_data = {}

        # Company Profile
        form_data['customer_name'] = st.session_state.get('customer_name', '')
        form_data['project_name'] = st.session_state.get('project_name', '')
        form_data['industry'] = st.session_state.get('industry', '')
        form_data['company_overview'] = st.session_state.get('company_overview', '')
        form_data['regions_operation'] = st.session_state.get('regions_operation', [])
        form_data['number_subsidiaries'] = st.session_state.get('number_subsidiaries')
        form_data['languages'] = st.session_state.get('languages', [])

        # Business Objectives
        form_data['main_objectives'] = st.session_state.get('main_objectives', [])
        form_data['top_three_pain_points'] = st.session_state.get('top_three_pain_points', '')
        form_data['use_cases'] = st.session_state.get('use_cases', '')

        # Volume & Metrics
        form_data['annual_document_volume'] = st.session_state.get('annual_document_volume')
        form_data['cost_per_document'] = st.session_state.get('cost_per_document')
        form_data['processing_time_minutes'] = st.session_state.get('processing_time_minutes')
        form_data['current_automation_percentage'] = st.session_state.get('current_automation_percentage')
        form_data['supplier_customer_count'] = st.session_state.get('supplier_customer_count')

        # Project Setup
        form_data['project_type'] = st.session_state.get('project_type', 'PoC')
        form_data['project_start_date'] = st.session_state.get('project_start_date')
        form_data['go_live_date'] = st.session_state.get('go_live_date')
        form_data['project_background'] = st.session_state.get('project_background', '')
        form_data['success_criteria'] = st.session_state.get('success_criteria', [])
        form_data['success_criteria_custom'] = st.session_state.get('success_criteria_custom', '')
        form_data['go_live_regions'] = st.session_state.get('go_live_regions', '')
        form_data['rollout_regions'] = st.session_state.get('rollout_regions', '')
        form_data['project_risks'] = st.session_state.get('project_risks', '')
        form_data['language_constraints'] = st.session_state.get('language_constraints', '')
        form_data['project_duration_months'] = st.session_state.get('project_duration_months')

        # Stakeholders - Client (map form field names to database column names)
        form_data['client_sponsor_name'] = st.session_state.get('project_sponsor_name', '')
        form_data['client_sponsor_email'] = st.session_state.get('project_sponsor_email', '')
        form_data['technical_lead_name'] = st.session_state.get('technical_lead_name', '')
        form_data['technical_lead_email'] = st.session_state.get('technical_lead_email', '')
        form_data['business_lead_name'] = st.session_state.get('business_lead_name', '')
        form_data['business_lead_email'] = st.session_state.get('business_lead_email', '')

        # Stakeholders - Our Team
        form_data['ae_name'] = st.session_state.get('ae_name', '')
        form_data['ae_email'] = st.session_state.get('ae_email', '')
        form_data['sa_name'] = st.session_state.get('sa_name', '')
        form_data['sa_email'] = st.session_state.get('sa_email', '')
        form_data['pm_name'] = st.session_state.get('pm_name', '')
        form_data['pm_email'] = st.session_state.get('pm_email', '')

        # Technical scope
        form_data['estimated_document_volume_monthly'] = st.session_state.get('estimated_document_volume_monthly')
        form_data['primary_erp_system'] = st.session_state.get('primary_erp_system', '')
        form_data['compliance_requirements'] = st.session_state.get('compliance_requirements', [])
        form_data['users_work_in_studio'] = st.session_state.get('users_work_in_studio') == "Users work in Studio"

        # Success metrics
        form_data['overall_accuracy_target'] = st.session_state.get('overall_accuracy_target')
        form_data['processing_speed_target'] = st.session_state.get('processing_speed_target', '')

        # Additional context
        form_data['special_requirements'] = st.session_state.get('special_requirements', '')
        form_data['notes'] = st.session_state.get('notes', '')

        # Features (these will be populated by feature selector components)
        form_data['professional_services'] = st.session_state.get('selected_professional_services', [])
        form_data['hypatos_studio'] = st.session_state.get('selected_hypatos_studio', [])
        form_data['hypatos_insights'] = st.session_state.get('selected_hypatos_insights', [])
        form_data['document_processing'] = st.session_state.get('selected_document_processing', [])
        form_data['translation_ai'] = st.session_state.get('selected_translation_ai', [])
        form_data['data_enrichment'] = st.session_state.get('selected_data_enrichment', [])
        form_data['integration'] = st.session_state.get('selected_integration', [])
        form_data['archiving'] = st.session_state.get('selected_archiving', [])

        # Extended Discovery Data (all the additional fields from form_questions.py)
        # Store these in a nested dictionary for database JSON column or extended storage
        extended_data = {}

        # Success criteria (stored here for document generation)
        extended_data['success_criteria'] = form_data['success_criteria']
        extended_data['success_criteria_custom'] = form_data['success_criteria_custom']

        # Business objectives and use case (not in main schema columns)
        extended_data['use_cases'] = form_data['use_cases']
        extended_data['main_objectives'] = form_data['main_objectives']
        extended_data['top_three_pain_points'] = form_data['top_three_pain_points']

        # Additional stakeholders
        extended_data['project_lead_name'] = st.session_state.get('project_lead_name', '')
        extended_data['project_lead_email'] = st.session_state.get('project_lead_email', '')
        extended_data['ap_accountants_lead_name'] = st.session_state.get('ap_accountants_lead_name', '')
        extended_data['ap_accountants_lead_email'] = st.session_state.get('ap_accountants_lead_email', '')
        extended_data['integration_expert_name'] = st.session_state.get('integration_expert_name', '')
        extended_data['integration_expert_email'] = st.session_state.get('integration_expert_email', '')
        extended_data['external_consultant_name'] = st.session_state.get('external_consultant_name', '')
        extended_data['external_consultant_email'] = st.session_state.get('external_consultant_email', '')

        # Technical Integration
        extended_data['target_erp'] = st.session_state.get('target_erp', '')
        extended_data['sap_addon_concerns'] = st.session_state.get('sap_addon_concerns', '')
        extended_data['current_workflow'] = st.session_state.get('current_workflow', '')
        extended_data['existing_services'] = st.session_state.get('existing_services', '')
        extended_data['document_receipt_channels'] = st.session_state.get('document_receipt_channels', [])
        extended_data['data_points_current'] = st.session_state.get('data_points_current', '')
        extended_data['current_process_overview'] = st.session_state.get('current_process_overview', '')
        extended_data['number_erp_systems'] = st.session_state.get('number_erp_systems')

        # Document Processing Details
        extended_data['supplier_guidelines'] = st.session_state.get('supplier_guidelines', '')
        extended_data['other_processing_guidelines'] = st.session_state.get('other_processing_guidelines', '')
        extended_data['multi_invoice_documents'] = st.session_state.get('multi_invoice_documents', '')
        extended_data['multi_invoice_share'] = st.session_state.get('multi_invoice_share')
        extended_data['file_formats_received'] = st.session_state.get('file_formats_received', [])
        extended_data['poor_quality_scans'] = st.session_state.get('poor_quality_scans', '')
        extended_data['document_submission_channels'] = st.session_state.get('document_submission_channels', [])
        extended_data['expected_doc_types_in_channels'] = st.session_state.get('expected_doc_types_in_channels', '')
        extended_data['out_of_scope_handling'] = st.session_state.get('out_of_scope_handling', '')
        extended_data['scanning_method'] = st.session_state.get('scanning_method', '')
        extended_data['barcoding_separation'] = st.session_state.get('barcoding_separation', '')
        extended_data['classify_during_scan'] = st.session_state.get('classify_during_scan', '')

        # Email Processing
        extended_data['email_content_downstream'] = st.session_state.get('email_content_downstream', '')
        extended_data['eml_archiving'] = st.session_state.get('eml_archiving', '')
        extended_data['inbound_email_rules'] = st.session_state.get('inbound_email_rules', '')
        extended_data['email_routing'] = st.session_state.get('email_routing', '')

        # Classification & Matching
        extended_data['document_classification_method'] = st.session_state.get('document_classification_method', '')
        extended_data['statements_classification'] = st.session_state.get('statements_classification', '')
        extended_data['statements_downstream'] = st.session_state.get('statements_downstream', '')
        extended_data['leases_recurring_handling'] = st.session_state.get('leases_recurring_handling', '')
        extended_data['po_nonpo_identification'] = st.session_state.get('po_nonpo_identification', '')
        extended_data['po_nonpo_distribution'] = st.session_state.get('po_nonpo_distribution', '')
        extended_data['rejection_classification'] = st.session_state.get('rejection_classification', '')
        extended_data['rejection_timing'] = st.session_state.get('rejection_timing', '')
        extended_data['rejection_communication'] = st.session_state.get('rejection_communication', '')
        extended_data['standardized_rejection_messages'] = st.session_state.get('standardized_rejection_messages', '')
        extended_data['bounced_rejections_handling'] = st.session_state.get('bounced_rejections_handling', '')

        # Master Data & Verification
        extended_data['verification_team_structure'] = st.session_state.get('verification_team_structure', '')
        extended_data['routing_criteria'] = st.session_state.get('routing_criteria', '')
        extended_data['master_data_assignment'] = st.session_state.get('master_data_assignment', '')
        extended_data['missing_master_data_handling'] = st.session_state.get('missing_master_data_handling', '')
        extended_data['duplicate_master_data'] = st.session_state.get('duplicate_master_data', '')

        # PO Matching
        extended_data['delivery_note_extraction'] = st.session_state.get('delivery_note_extraction', '')
        extended_data['po_types_common'] = st.session_state.get('po_types_common', [])
        extended_data['po_vs_invoice_values'] = st.session_state.get('po_vs_invoice_values', '')
        extended_data['po_deviation_handling'] = st.session_state.get('po_deviation_handling', '')
        extended_data['missing_po_number'] = st.session_state.get('missing_po_number', '')
        extended_data['non_matched_po_processing'] = st.session_state.get('non_matched_po_processing', '')

        # Accounting & Coding
        extended_data['custom_gl_logic'] = st.session_state.get('custom_gl_logic', '')
        extended_data['mandatory_posting_attributes'] = st.session_state.get('mandatory_posting_attributes', [])
        extended_data['accounting_templates_usage'] = st.session_state.get('accounting_templates_usage', '')
        extended_data['gl_costcenter_assignment'] = st.session_state.get('gl_costcenter_assignment', '')
        extended_data['reviewer_approver_derivation'] = st.session_state.get('reviewer_approver_derivation', '')

        # KPIs & Success
        extended_data['current_kpis'] = st.session_state.get('current_kpis', '')
        extended_data['verification_team_kpis'] = st.session_state.get('verification_team_kpis', '')
        extended_data['special_document_handling'] = st.session_state.get('special_document_handling', '')

        form_data['extended_data'] = extended_data

        return form_data

    def save_submission(self, form_data: Dict[str, Any], status: str = 'draft') -> int:
        """
        Save submission to database

        Args:
            form_data: Form data dictionary
            status: Submission status

        Returns:
            Submission ID
        """
        try:
            submission_id = self.db.save_submission(form_data, status)
            st.session_state.current_submission_id = submission_id
            logger.info(f"Saved submission {submission_id} with status {status}")
            return submission_id
        except Exception as e:
            logger.error(f"Error saving submission: {e}")
            raise

    def load_submission(self, submission_id: int):
        """
        Load existing submission into form

        Args:
            submission_id: ID of submission to load
        """
        try:
            # Load submission data
            submission = self.db.get_submission_by_id(submission_id)
            if not submission:
                logger.warning(f"Submission {submission_id} not found")
                return

            # Load features
            features = self.db.get_submission_features(submission_id)

            # Populate session state with main fields
            for key, value in submission.items():
                if key not in ['id', 'submission_uuid', 'created_at', 'updated_at', 'extended_data']:
                    # Map database field names back to form field names
                    if key == 'client_sponsor_name':
                        st.session_state['project_sponsor_name'] = value
                    elif key == 'client_sponsor_email':
                        st.session_state['project_sponsor_email'] = value
                    else:
                        st.session_state[key] = value

            # Populate extended data fields
            extended_data = submission.get('extended_data', {})
            if extended_data:
                for key, value in extended_data.items():
                    st.session_state[key] = value

            # Populate feature selections
            st.session_state.selected_professional_services = features.get('professional_services', [])
            st.session_state.selected_hypatos_studio = features.get('hypatos_studio', [])
            st.session_state.selected_hypatos_insights = features.get('hypatos_insights', [])
            st.session_state.selected_document_processing = features.get('document_processing', [])
            st.session_state.selected_translation_ai = features.get('translation_ai', [])
            st.session_state.selected_data_enrichment = features.get('data_enrichment', [])
            st.session_state.selected_integration = features.get('integration', [])
            st.session_state.selected_archiving = features.get('archiving', [])

            st.session_state.current_submission_id = submission_id

            # Set guard variables to prevent the New Submission page's change-detection
            # logic from wiping the loaded data when it first renders
            use_cases = extended_data.get('use_cases') or submission.get('use_cases', '')
            st.session_state['_last_use_case'] = use_cases
            st.session_state['_last_project_type'] = submission.get('project_type', '')

            logger.info(f"Loaded submission {submission_id}")

        except Exception as e:
            logger.error(f"Error loading submission: {e}")
            raise

    def clear_form(self):
        """Reset form state"""
        keys_to_clear = [
            'customer_name', 'project_name', 'project_type', 'industry',
            'go_live_date', 'project_duration_months',
            'client_sponsor_name', 'client_sponsor_email',
            'technical_lead_name', 'technical_lead_email',
            'business_lead_name', 'business_lead_email',
            'ae_name', 'ae_email', 'sa_name', 'sa_email', 'pm_name', 'pm_email',
            'estimated_document_volume_monthly', 'primary_erp_system',
            'compliance_requirements', 'overall_accuracy_target',
            'processing_speed_target', 'special_requirements', 'notes',
            'selected_professional_services', 'selected_hypatos_studio',
            'selected_hypatos_insights', 'selected_document_processing',
            'selected_translation_ai', 'selected_data_enrichment',
            'selected_integration', 'selected_archiving', 'current_submission_id'
        ]

        for key in keys_to_clear:
            if key in st.session_state:
                del st.session_state[key]

        logger.info("Form state cleared")

    def get_submission_summary(self, submission_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Get summary of submission for preview

        Args:
            submission_id: ID of submission (uses current if not provided)

        Returns:
            Dictionary with summary information
        """
        if submission_id is None:
            submission_id = st.session_state.get('current_submission_id')

        if not submission_id:
            return {}

        submission = self.db.get_submission_by_id(submission_id)
        features = self.db.get_submission_features(submission_id)

        summary = {
            'customer_name': submission.get('customer_name'),
            'project_name': submission.get('project_name'),
            'project_type': submission.get('project_type'),
            'document_types_count': len(features.get('document_types', [])),
            'core_features_count': len(features.get('core', [])),
            'integrations_count': len(features.get('integrations', [])),
            'status': submission.get('status'),
            'created_at': submission.get('created_at')
        }

        return summary
