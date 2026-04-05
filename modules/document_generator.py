"""
Document Generator
Generates onboarding documents from submission data
"""

import os
import io
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Tuple
import re

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from config.form_questions import SUCCESS_CRITERIA_DEFINITIONS, PROJECT_TYPE_DELIVERABLES
from utils.logger import logger


class DocumentGenerator:
    """Generates onboarding documents"""

    def __init__(self, output_dir: Path, template_dir: Path = None, db_manager=None):
        """
        Initialize document generator

        Args:
            output_dir: Directory to save generated documents
            template_dir: Directory containing template files
            db_manager: Optional DatabaseManager for fetching feature requirements
        """
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.template_dir = template_dir or Path(__file__).parent.parent / "templates"
        self.db_manager = db_manager

    def _load_template(self, template_name: str) -> str:
        """Load a template file"""
        template_path = self.template_dir / template_name
        if template_path.exists():
            with open(template_path, 'r', encoding='utf-8') as f:
                return f.read()
        return None

    def _render_template(self, template: str, context: Dict[str, Any]) -> str:
        """
        Render a template with mustache-like syntax.

        Supports:
        - {{variable}} - simple variable substitution
        - {{#section}}...{{/section}} - conditional sections (shown if truthy)
        - {{^section}}...{{/section}} - inverted sections (shown if falsy)
        - {{#list}}...{{/list}} - list iteration
        """
        if not template:
            return ""

        result = template

        # Handle list iterations first (e.g., {{#document_types_list}}...{{/document_types_list}})
        list_pattern = r'\{\{#(\w+_list)\}\}(.*?)\{\{/\1\}\}'
        for match in re.finditer(list_pattern, result, re.DOTALL):
            list_name = match.group(1)
            list_template = match.group(2)
            list_data = context.get(list_name, [])

            if list_data:
                rendered_items = []
                for i, item in enumerate(list_data):
                    item_context = {**item, 'index': i + 1}
                    item_rendered = list_template
                    for key, value in item_context.items():
                        item_rendered = item_rendered.replace(f'{{{{{key}}}}}', str(value) if value else '')
                    rendered_items.append(item_rendered.strip())
                result = result.replace(match.group(0), '\n'.join(rendered_items))
            else:
                result = result.replace(match.group(0), '')

        # Handle conditional sections (e.g., {{#section}}...{{/section}})
        section_pattern = r'\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}'
        for match in re.finditer(section_pattern, result, re.DOTALL):
            section_name = match.group(1)
            section_content = match.group(2)
            section_value = context.get(section_name)

            if section_value:
                # Replace section with content, also substitute any nested variables
                rendered = section_content
                for key, value in context.items():
                    if not isinstance(value, (list, dict)):
                        rendered = rendered.replace(f'{{{{{key}}}}}', str(value) if value else '')
                result = result.replace(match.group(0), rendered)
            else:
                result = result.replace(match.group(0), '')

        # Handle inverted sections (e.g., {{^section}}...{{/section}})
        inverted_pattern = r'\{\{\^(\w+)\}\}(.*?)\{\{/\1\}\}'
        for match in re.finditer(inverted_pattern, result, re.DOTALL):
            section_name = match.group(1)
            section_content = match.group(2)
            section_value = context.get(section_name)

            if not section_value:
                result = result.replace(match.group(0), section_content)
            else:
                result = result.replace(match.group(0), '')

        # Handle simple variable substitution
        for key, value in context.items():
            if not isinstance(value, (list, dict)):
                result = result.replace(f'{{{{{key}}}}}', str(value) if value else 'N/A')

        # Clean up any remaining unsubstituted variables
        result = re.sub(r'\{\{[^}]+\}\}', '', result)

        # Clean up excessive blank lines
        result = re.sub(r'\n{3,}', '\n\n', result)

        return result

    def _build_template_context(self, form_data: Dict[str, Any]) -> Dict[str, Any]:
        """Build the context dictionary for template rendering"""
        extended_data = form_data.get('extended_data', {})
        customer_name = form_data.get('customer_name', 'Customer')

        # Build feature lists for all 7 new categories
        def _build_feature_list(items, name_keys=('feature_name', 'feature_code')):
            result = []
            for item in items:
                name = None
                for key in name_keys:
                    if item.get(key):
                        name = item[key]
                        break
                result.append({'feature_name': name or 'Unknown'})
            return result

        professional_services_list = _build_feature_list(form_data.get('professional_services', []))
        hypatos_studio_list = _build_feature_list(form_data.get('hypatos_studio', []))
        hypatos_insights_list = _build_feature_list(form_data.get('hypatos_insights', []))
        document_processing_list = _build_feature_list(form_data.get('document_processing', []))
        translation_ai_list = _build_feature_list(form_data.get('translation_ai', []))
        data_enrichment_list = _build_feature_list(form_data.get('data_enrichment', []))
        integration_list = _build_feature_list(form_data.get('integration', []), name_keys=('feature_name', 'integration_name', 'feature_code', 'integration_type'))
        archiving_list = _build_feature_list(form_data.get('archiving', []))

        # Backward compat lists (for old template sections)
        core_features_list = _build_feature_list(form_data.get('core_features', []))
        validation_features_list = _build_feature_list(form_data.get('validation_features', []))
        governance_features_list = _build_feature_list(form_data.get('governance_features', []))
        integrations_list = _build_feature_list(
            form_data.get('integrations', []) or form_data.get('integration', []),
            name_keys=('feature_name', 'integration_name', 'feature_code', 'integration_type')
        )
        doc_types = form_data.get('document_types', [])
        document_types_list = [{'document_name': dt.get('document_name', dt.get('document_type', 'Unknown')), 'accuracy_target': dt.get('accuracy_target', 95)} for dt in doc_types]

        # Build success criteria list
        success_criteria = extended_data.get('success_criteria', [])
        success_criteria_list = []
        for i, criterion in enumerate(success_criteria, 1):
            success_criteria_list.append({
                'index': i,
                'criterion_name': criterion,
                'criterion_definition': SUCCESS_CRITERIA_DEFINITIONS.get(criterion, ''),
                'measurement_method': 'Automated system metrics',
                'target_value': 'As defined above'
            })

        # Build deliverables list based on project type
        project_type = form_data.get('project_type', '')
        deliverables = PROJECT_TYPE_DELIVERABLES.get(project_type, [])
        deliverables_list = []
        for d in deliverables:
            owner = d['owner']
            # Replace 'customer' with actual customer name
            if owner == 'customer':
                owner = customer_name
            deliverables_list.append({
                'deliverable_name': d['deliverable'],
                'deliverable_description': d['description'],
                'deliverable_owner': owner
            })

        # Determine user interface
        users_in_studio = form_data.get('users_work_in_studio', False)
        if isinstance(users_in_studio, str):
            users_in_studio = 'studio' in users_in_studio.lower()

        # Language check
        language_constraints = form_data.get('language_constraints', 'No language constraints - English is fine')
        is_german = 'German' in str(language_constraints)

        # Project type check (for conditional sections)
        project_type = form_data.get('project_type', '')
        is_pilot = project_type == 'Pilot'

        context = {
            # Basic info
            'customer_name': customer_name,
            'customer_acronym': self.generate_customer_acronym(customer_name),
            'project_name': form_data.get('project_name', 'Automation Project'),
            'project_type': form_data.get('project_type', 'N/A'),
            'industry': form_data.get('industry', 'N/A'),
            'current_date': datetime.now().strftime('%B %d, %Y'),
            'generated_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M'),

            # Company info
            'company_overview': form_data.get('company_overview', ''),
            'project_background': form_data.get('project_background', ''),

            # Objectives (convert list to formatted text for templates)
            'main_objectives': '\n'.join(f'- {obj}' for obj in form_data.get('main_objectives', [])) if isinstance(form_data.get('main_objectives'), list) else form_data.get('main_objectives', ''),
            'top_three_pain_points': form_data.get('top_three_pain_points', ''),
            'use_cases': form_data.get('use_cases', ''),

            # Volume metrics
            'annual_document_volume': form_data.get('annual_document_volume', 'N/A'),
            'processing_time_minutes': form_data.get('processing_time_minutes', 'N/A'),
            'current_automation_percentage': form_data.get('current_automation_percentage', 0),
            'target_automation_percentage': 80,
            'cost_per_document': form_data.get('cost_per_document', 'N/A'),
            'touchless_target': 80,

            # Timeline
            'project_start_date': form_data.get('project_start_date', 'TBD'),
            'go_live_date': form_data.get('go_live_date', 'TBD'),
            'go_live_regions': form_data.get('go_live_regions', ''),
            'rollout_regions': form_data.get('rollout_regions', ''),

            # Technical
            'target_erp': form_data.get('primary_erp_system') or extended_data.get('target_erp', 'N/A'),
            'current_workflow': extended_data.get('current_workflow', ''),
            'user_interface': 'Hypatos Studio' if users_in_studio else 'ERP System',

            # Language
            'language_constraints': language_constraints,
            'is_german': is_german,

            # Project type flags
            'is_pilot': is_pilot,

            # Risks
            'project_risks': form_data.get('project_risks', ''),

            # Success criteria
            'success_criteria_custom': extended_data.get('success_criteria_custom', ''),
            'overall_accuracy_target': form_data.get('overall_accuracy_target', 95),

            # Stakeholders - Customer
            'project_sponsor_name': extended_data.get('project_sponsor_name', ''),
            'project_sponsor_email': extended_data.get('project_sponsor_email', ''),
            'project_lead_name': extended_data.get('project_lead_name', ''),
            'project_lead_email': extended_data.get('project_lead_email', ''),
            'business_lead_name': extended_data.get('business_lead_name', ''),
            'business_lead_email': extended_data.get('business_lead_email', ''),
            'technical_lead_name': extended_data.get('technical_lead_name', ''),
            'technical_lead_email': extended_data.get('technical_lead_email', ''),
            'ap_accountants_lead_name': extended_data.get('ap_accountants_lead_name', ''),
            'ap_accountants_lead_email': extended_data.get('ap_accountants_lead_email', ''),

            # Stakeholders - Hypatos
            'ae_name': form_data.get('ae_name', ''),
            'ae_email': form_data.get('ae_email', ''),
            'sa_name': form_data.get('sa_name', ''),
            'sa_email': form_data.get('sa_email', ''),
            'pm_name': form_data.get('pm_name', ''),
            'pm_email': form_data.get('pm_email', ''),
            'csm_name': form_data.get('csm_name', ''),
            'csm_email': form_data.get('csm_email', ''),

            # New category flags (bool for template conditionals)
            'professional_services': bool(professional_services_list),
            'hypatos_studio': bool(hypatos_studio_list),
            'hypatos_insights': bool(hypatos_insights_list),
            'document_processing': bool(document_processing_list),
            'translation_ai': bool(translation_ai_list),
            'data_enrichment': bool(data_enrichment_list),
            'integration': bool(integration_list),
            'archiving': bool(archiving_list),

            # New category lists
            'professional_services_list': professional_services_list,
            'hypatos_studio_list': hypatos_studio_list,
            'hypatos_insights_list': hypatos_insights_list,
            'document_processing_list': document_processing_list,
            'translation_ai_list': translation_ai_list,
            'data_enrichment_list': data_enrichment_list,
            'integration_list': integration_list,
            'archiving_list': archiving_list,

            # Backward compat lists (for conditionals)
            'document_types': bool(document_types_list),
            'core_features': bool(core_features_list),
            'validation_features': bool(validation_features_list),
            'integrations': bool(integrations_list),
            'governance_features': bool(governance_features_list),
            'deliverables': bool(deliverables_list),

            # Backward compat lists (for iteration)
            'document_types_list': document_types_list,
            'core_features_list': core_features_list,
            'validation_features_list': validation_features_list,
            'integrations_list': integrations_list,
            'governance_features_list': governance_features_list,
            'success_criteria_list': success_criteria_list,
            'deliverables_list': deliverables_list,
        }

        # Build dynamic SDD sections from feature requirements
        if self.db_manager:
            context['application_components_sections'] = self._build_application_components_sections(form_data)
            context['system_integration_sections'] = self._build_system_integration_sections(form_data)
        else:
            context['application_components_sections'] = '_No feature requirements configured. Add requirements via Feature Management._'
            context['system_integration_sections'] = '_No integration requirements configured. Add requirements via Feature Management._'

        return context

    def _build_feature_section_md(self, feature_name: str, requirements: list) -> str:
        """Build a markdown section for a single feature with its requirements/solutions."""
        lines = [f'### {feature_name}', '']

        if not requirements:
            lines.append('_No requirements defined for this feature._')
            lines.append('')
            return '\n'.join(lines)

        # Requirements table
        lines.append('#### Requirements')
        lines.append('')
        lines.append('| Requirement | Description |')
        lines.append('|-------------|-------------|')
        for req in requirements:
            requirement = (req.get('requirement') or '').replace('|', '\\|')
            description = (req.get('description') or '').replace('|', '\\|')
            lines.append(f'| {requirement} | {description} |')
        lines.append('')

        # Solution table (only if any solution text exists)
        if any(req.get('solution') for req in requirements):
            lines.append('#### Solution')
            lines.append('')
            lines.append('| Requirement | Solution |')
            lines.append('|-------------|----------|')
            for req in requirements:
                requirement = (req.get('requirement') or '').replace('|', '\\|')
                solution = (req.get('solution') or '').replace('|', '\\|')
                lines.append(f'| {requirement} | {solution} |')
            lines.append('')

        lines.append('---')
        lines.append('')
        return '\n'.join(lines)

    def _build_application_components_sections(self, form_data: Dict[str, Any]) -> str:
        """Build dynamic Application Components content from selected non-integration features."""
        sections = []

        # All non-integration feature categories
        feature_groups = [
            form_data.get('professional_services', []),
            form_data.get('hypatos_studio', []),
            form_data.get('hypatos_insights', []),
            form_data.get('document_processing', []),
            form_data.get('translation_ai', []),
            form_data.get('data_enrichment', []),
            form_data.get('archiving', []),
        ]

        for group in feature_groups:
            for feature in group:
                feature_code = feature.get('feature_code') or feature.get('document_type', '')
                feature_name = feature.get('feature_name') or feature.get('document_name', feature_code)
                requirements = self.db_manager.get_requirements_by_feature(feature_code)
                sections.append(self._build_feature_section_md(feature_name, requirements))

        if not sections:
            return '_No features selected._'

        return '\n'.join(sections)

    def _build_system_integration_sections(self, form_data: Dict[str, Any]) -> str:
        """Build dynamic System Integration content from selected integration features."""
        sections = []

        for integration in form_data.get('integration', []) or form_data.get('integrations', []):
            feature_code = integration.get('feature_code') or integration.get('integration_type', '')
            feature_name = integration.get('feature_name') or integration.get('integration_name', feature_code)
            requirements = self.db_manager.get_requirements_by_feature(feature_code)
            sections.append(self._build_feature_section_md(feature_name, requirements))

        if not sections:
            return '_No integrations selected._'

        return '\n'.join(sections)

    def generate_customer_acronym(self, customer_name: str) -> str:
        """
        Generate a 3-letter acronym from customer name

        Args:
            customer_name: Customer company name

        Returns:
            3-letter acronym in uppercase
        """
        if not customer_name:
            return "CUS"

        # Remove common company suffixes
        name = re.sub(r'\b(Inc|LLC|Ltd|GmbH|AG|Corp|Corporation|Company|Co)\b\.?', '', customer_name, flags=re.IGNORECASE)

        # Split into words and filter out short words
        words = [w.strip() for w in name.split() if len(w.strip()) > 0]

        if len(words) == 0:
            # Fallback to first 3 letters of customer name
            return customer_name[:3].upper()

        elif len(words) == 1:
            # Single word: take first 3 letters
            return words[0][:3].upper()

        elif len(words) == 2:
            # Two words: first 2 letters of first word + first letter of second
            return (words[0][:2] + words[1][:1]).upper()

        else:
            # Three or more words: first letter of each of first 3 words
            return (words[0][:1] + words[1][:1] + words[2][:1]).upper()

    def generate_sow(self, form_data: Dict[str, Any], submission_id: int) -> str:
        """
        Generate Statement of Work markdown document

        Args:
            form_data: Form submission data
            submission_id: Submission ID

        Returns:
            Path to generated document
        """
        customer_name = form_data.get('customer_name', 'Customer')
        customer_acronym = self.generate_customer_acronym(customer_name)
        extended_data = form_data.get('extended_data', {})

        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d')
        filename = f"{timestamp}_{customer_acronym}_Statement_of_Work.md"
        filepath = self.output_dir / filename

        # Try to use template file first
        template = self._load_template('sow_template.md')
        if template:
            context = self._build_template_context(form_data)
            content = self._render_template(template, context)
            logger.info("Using template file for SOW generation")
        else:
            # Fallback to programmatic generation
            content = self._build_sow_content(form_data, customer_name, customer_acronym, extended_data)
            logger.info("Using programmatic SOW generation (template not found)")

        # Write to file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Generated SOW: {filepath}")
        return str(filepath)

    def _build_sow_content(self, form_data: Dict[str, Any], customer_name: str, customer_acronym: str, extended_data: Dict[str, Any]) -> str:
        """Build the Statement of Work content"""

        content = []

        # Header
        content.append(f"# Statement of Work")
        content.append(f"## {customer_name} ({customer_acronym})")
        content.append(f"### {form_data.get('project_name', 'Automation Project')}")
        content.append("")
        content.append(f"**Document Version:** 1.0")
        content.append(f"**Date:** {datetime.now().strftime('%B %d, %Y')}")
        content.append(f"**Project Type:** {form_data.get('project_type', 'N/A')}")
        content.append("")
        content.append("---")
        content.append("")

        # 1. Project Overview
        content.append("## 1. Project Overview")
        content.append("")
        content.append(f"**Customer:** {customer_name}")
        content.append(f"**Industry:** {form_data.get('industry', 'N/A')}")
        content.append("")

        if form_data.get('company_overview'):
            content.append("**Company Background:**")
            content.append(form_data['company_overview'])
            content.append("")

        if form_data.get('project_background'):
            content.append("**Project Background and Goals:**")
            content.append(form_data['project_background'])
            content.append("")

        # 2. Use Cases & Scope
        content.append("## 2. Use Cases & Scope")
        content.append("")

        # Use cases
        use_cases = form_data.get('use_cases', '')
        if use_cases:
            content.append("### 2.1 Use Cases to be Automated")
            content.append("")
            content.append(f"- **{use_cases}**")
            content.append("")

        # Scope - Features
        content.append("### 2.2 Solution Scope")
        content.append("")
        content.append("The following features and capabilities are included in this project:")
        content.append("")

        # Document types
        doc_types = form_data.get('document_types', [])
        if doc_types:
            content.append("**Document Types:**")
            for dt in doc_types:
                doc_name = dt.get('document_name', dt.get('document_type', 'Unknown'))
                accuracy = dt.get('accuracy_target', 95)
                content.append(f"- {doc_name} (Target Accuracy: {accuracy}%)")
            content.append("")

        # Core features
        core_features = form_data.get('core_features', [])
        if core_features:
            content.append("**Core Capabilities:**")
            for feature in core_features:
                content.append(f"- {feature.get('feature_name', feature.get('feature_code', 'Unknown'))}")
            content.append("")

        # Validation features
        validation_features = form_data.get('validation_features', [])
        if validation_features:
            content.append("**Validation Features:**")
            for feature in validation_features:
                content.append(f"- {feature.get('feature_name', feature.get('feature_code', 'Unknown'))}")
            content.append("")

        # Integrations
        integrations = form_data.get('integrations', [])
        if integrations:
            content.append("**System Integrations:**")
            for integration in integrations:
                content.append(f"- {integration.get('integration_name', integration.get('integration_type', 'Unknown'))}")
            content.append("")

        # Governance
        governance_features = form_data.get('governance_features', [])
        if governance_features:
            content.append("**Governance & Compliance:**")
            for feature in governance_features:
                content.append(f"- {feature.get('feature_name', feature.get('feature_code', 'Unknown'))}")
            content.append("")

        # 3. Project Timeline
        content.append("## 3. Project Timeline")
        content.append("")
        content.append(f"**Earliest Project Start Date:** {form_data.get('project_start_date', 'TBD')}")
        content.append(f"**Target Go-Live Date:** {form_data.get('go_live_date', 'TBD')}")
        content.append("")

        # Go-live regions
        if form_data.get('go_live_regions'):
            content.append(f"**Go-Live Region(s):** {form_data.get('go_live_regions')}")
        if form_data.get('rollout_regions'):
            content.append(f"**Rollout Region(s):** {form_data.get('rollout_regions')}")
        content.append("")

        # 4. Success Criteria
        content.append("## 4. Success Criteria & Exit Criteria")
        content.append("")
        content.append("The project will be considered successful when the following criteria are met:")
        content.append("")

        # Get success criteria from form
        success_criteria_list = extended_data.get('success_criteria', [])
        if success_criteria_list:
            for i, criterion in enumerate(success_criteria_list, 1):
                content.append(f"### 4.{i} {criterion}")
                content.append("")
                # Get the detailed definition
                definition = SUCCESS_CRITERIA_DEFINITIONS.get(criterion, "")
                if definition:
                    for line in definition.split('\n'):
                        content.append(line)
                    content.append("")

        # Custom success criteria
        custom_criteria = extended_data.get('success_criteria_custom', '')
        if custom_criteria:
            content.append(f"### 4.{len(success_criteria_list) + 1} Additional Criteria")
            content.append("")
            content.append(custom_criteria)
            content.append("")

        # 5. Deliverables
        content.append("## 5. Deliverables")
        content.append("")
        content.append("The following deliverables are required to achieve the success criteria:")
        content.append("")

        project_type = form_data.get('project_type', '')
        deliverables = PROJECT_TYPE_DELIVERABLES.get(project_type, [])
        if deliverables:
            content.append("| Deliverable | Description | Owner |")
            content.append("|-------------|-------------|-------|")
            for d in deliverables:
                owner = d['owner']
                if owner == 'customer':
                    owner = customer_name
                content.append(f"| {d['deliverable']} | {d['description']} | {owner} |")
            content.append("")

        # 6. Integration Summary
        content.append("## 6. Technical Integration")
        content.append("")

        primary_erp = form_data.get('primary_erp_system') or extended_data.get('target_erp', 'N/A')
        content.append(f"**Target ERP System:** {primary_erp}")
        content.append("")

        if extended_data.get('current_workflow'):
            content.append(f"**Current Workflow Solution:** {extended_data.get('current_workflow')}")
            content.append("")

        # Integration details
        if integrations:
            content.append("**Integration Points:**")
            for integration in integrations:
                integ_name = integration.get('integration_name', integration.get('integration_type', 'Unknown'))
                content.append(f"- {integ_name}")
            content.append("")

        users_in_studio = form_data.get('users_work_in_studio', False)
        content.append(f"**User Interface:** {'Hypatos Studio' if users_in_studio else 'ERP System'}")
        content.append("")

        # 7. Stakeholders
        content.append("## 7. Project Stakeholders")
        content.append("")

        content.append("### 7.1 Customer Team")
        content.append("")

        # Customer stakeholders
        stakeholders = [
            ('project_sponsor', 'Project Sponsor'),
            ('project_lead', 'Project Lead'),
            ('business_lead', 'Business Lead'),
            ('technical_lead', 'Technical Lead'),
            ('ap_accountants_lead', 'AP Accountants Lead'),
        ]

        for field_prefix, role in stakeholders:
            name = extended_data.get(f'{field_prefix}_name', '')
            email = extended_data.get(f'{field_prefix}_email', '')
            if name or email:
                content.append(f"**{role}:**")
                if name:
                    content.append(f"- Name: {name}")
                if email:
                    content.append(f"- Email: {email}")
                content.append("")

        content.append("### 7.2 Hypatos Team")
        content.append("")

        # Hypatos stakeholders
        hypatos_stakeholders = [
            ('ae', 'Account Executive'),
            ('sa', 'Solutions Architect'),
            ('pm', 'Project Manager'),
            ('csm', 'Customer Success Manager'),
        ]

        for field_prefix, role in hypatos_stakeholders:
            name = form_data.get(f'{field_prefix}_name', '')
            email = form_data.get(f'{field_prefix}_email', '')
            if name or email:
                content.append(f"**{role}:**")
                if name:
                    content.append(f"- Name: {name}")
                if email:
                    content.append(f"- Email: {email}")
                content.append("")

        # 8. Project Delivery & PMO Services
        content.append("## 8. Project Delivery & PMO Services")
        content.append("")

        content.append("### 8.1 Project Management")
        content.append("")
        content.append("Hypatos will provide comprehensive project management services including:")
        content.append("")
        content.append("- Project planning and scheduling")
        content.append("- Regular status updates and reporting")
        content.append("- Risk and issue management")
        content.append("- Change request management")
        content.append("- Stakeholder communication and coordination")
        content.append("")

        # Language constraints
        content.append("### 8.2 Project Language & Documentation")
        content.append("")

        language_constraints = form_data.get('language_constraints', 'No language constraints - English is fine')
        content.append(f"**Language Requirements:** {language_constraints}")
        content.append("")

        if "German" in language_constraints:
            content.append("_Note: German language requirements may impact project costs and timeline. "
                         "All project documentation and meetings will be conducted in German as requested._")
            content.append("")
        else:
            content.append("All project documentation, meetings, and materials will be provided in English.")
            content.append("")

        # 9. Project Risks
        if form_data.get('project_risks'):
            content.append("## 9. Project Risks & Mitigation")
            content.append("")
            content.append(form_data['project_risks'])
            content.append("")

        # Footer
        content.append("---")
        content.append("")
        content.append("## Document Approval")
        content.append("")
        content.append("| Role | Name | Signature | Date |")
        content.append("|------|------|-----------|------|")
        content.append("| Customer Sponsor | | | |")
        content.append("| Hypatos Account Executive | | | |")
        content.append("| Hypatos Solutions Architect | | | |")
        content.append("")
        content.append("---")
        content.append("")
        content.append(f"_Generated by Hypatos Onboarding Automation System on {datetime.now().strftime('%Y-%m-%d %H:%M')}_")

        return '\n'.join(content)

    def generate_sow_docx(self, form_data: Dict[str, Any], submission_id: int) -> Tuple[str, bytes]:
        """
        Generate Statement of Work as a Word document (.docx)

        Args:
            form_data: Form submission data
            submission_id: Submission ID

        Returns:
            Tuple of (filepath, document_bytes) for download
        """
        customer_name = form_data.get('customer_name', 'Customer')
        customer_acronym = self.generate_customer_acronym(customer_name)
        extended_data = form_data.get('extended_data', {})

        # Create document
        doc = Document()

        # Set document styles
        style = doc.styles['Normal']
        style.font.name = 'Calibri'
        style.font.size = Pt(11)

        # Title
        title = doc.add_heading('Statement of Work', level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Subtitle
        subtitle = doc.add_paragraph()
        subtitle_run = subtitle.add_run(f"{customer_name} ({customer_acronym})")
        subtitle_run.bold = True
        subtitle_run.font.size = Pt(16)
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER

        project_name_para = doc.add_paragraph()
        project_run = project_name_para.add_run(form_data.get('project_name', 'Automation Project'))
        project_run.font.size = Pt(14)
        project_name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph()

        # Document info table
        info_table = doc.add_table(rows=3, cols=2)
        info_table.style = 'Table Grid'
        info_cells = [
            ('Document Version:', '1.0'),
            ('Date:', datetime.now().strftime('%B %d, %Y')),
            ('Project Type:', form_data.get('project_type', 'N/A'))
        ]
        for i, (label, value) in enumerate(info_cells):
            info_table.rows[i].cells[0].text = label
            info_table.rows[i].cells[1].text = value
            info_table.rows[i].cells[0].paragraphs[0].runs[0].bold = True

        doc.add_paragraph()

        # 1. Project Overview
        doc.add_heading('1. Project Overview', level=1)

        overview_table = doc.add_table(rows=2, cols=2)
        overview_table.style = 'Table Grid'
        overview_table.rows[0].cells[0].text = 'Customer:'
        overview_table.rows[0].cells[1].text = customer_name
        overview_table.rows[1].cells[0].text = 'Industry:'
        overview_table.rows[1].cells[1].text = form_data.get('industry', 'N/A')
        for row in overview_table.rows:
            row.cells[0].paragraphs[0].runs[0].bold = True

        if form_data.get('company_overview'):
            doc.add_paragraph()
            p = doc.add_paragraph()
            p.add_run('Company Background:').bold = True
            doc.add_paragraph(form_data['company_overview'])

        if form_data.get('project_background'):
            p = doc.add_paragraph()
            p.add_run('Project Background and Goals:').bold = True
            doc.add_paragraph(form_data['project_background'])

        # 2. Use Cases & Scope
        doc.add_heading('2. Use Cases & Scope', level=1)

        use_cases = form_data.get('use_cases', '')
        if use_cases:
            doc.add_heading('2.1 Use Cases to be Automated', level=2)
            doc.add_paragraph(f"• {use_cases}", style='List Bullet')

        doc.add_heading('2.2 Solution Scope', level=2)
        doc.add_paragraph('The following features and capabilities are included in this project:')

        # Document types
        doc_types = form_data.get('document_types', [])
        if doc_types:
            p = doc.add_paragraph()
            p.add_run('Document Types:').bold = True
            for dt in doc_types:
                doc_name = dt.get('document_name', dt.get('document_type', 'Unknown'))
                accuracy = dt.get('accuracy_target', 95)
                doc.add_paragraph(f"{doc_name} (Target Accuracy: {accuracy}%)", style='List Bullet')

        # Core features
        core_features = form_data.get('core_features', [])
        if core_features:
            p = doc.add_paragraph()
            p.add_run('Core Capabilities:').bold = True
            for feature in core_features:
                doc.add_paragraph(feature.get('feature_name', feature.get('feature_code', 'Unknown')), style='List Bullet')

        # Validation features
        validation_features = form_data.get('validation_features', [])
        if validation_features:
            p = doc.add_paragraph()
            p.add_run('Validation Features:').bold = True
            for feature in validation_features:
                doc.add_paragraph(feature.get('feature_name', feature.get('feature_code', 'Unknown')), style='List Bullet')

        # Integrations
        integrations = form_data.get('integrations', [])
        if integrations:
            p = doc.add_paragraph()
            p.add_run('System Integrations:').bold = True
            for integration in integrations:
                doc.add_paragraph(integration.get('integration_name', integration.get('integration_type', 'Unknown')), style='List Bullet')

        # Governance
        governance_features = form_data.get('governance_features', [])
        if governance_features:
            p = doc.add_paragraph()
            p.add_run('Governance & Compliance:').bold = True
            for feature in governance_features:
                doc.add_paragraph(feature.get('feature_name', feature.get('feature_code', 'Unknown')), style='List Bullet')

        # 3. Project Timeline
        doc.add_heading('3. Project Timeline', level=1)

        timeline_table = doc.add_table(rows=2, cols=2)
        timeline_table.style = 'Table Grid'
        timeline_table.rows[0].cells[0].text = 'Earliest Project Start Date:'
        timeline_table.rows[0].cells[1].text = str(form_data.get('project_start_date', 'TBD'))
        timeline_table.rows[1].cells[0].text = 'Target Go-Live Date:'
        timeline_table.rows[1].cells[1].text = str(form_data.get('go_live_date', 'TBD'))
        for row in timeline_table.rows:
            row.cells[0].paragraphs[0].runs[0].bold = True

        if form_data.get('go_live_regions'):
            p = doc.add_paragraph()
            p.add_run('Go-Live Region(s): ').bold = True
            p.add_run(form_data.get('go_live_regions'))

        if form_data.get('rollout_regions'):
            p = doc.add_paragraph()
            p.add_run('Rollout Region(s): ').bold = True
            p.add_run(form_data.get('rollout_regions'))

        # 4. Success Criteria
        doc.add_heading('4. Success Criteria & Exit Criteria', level=1)
        doc.add_paragraph('The project will be considered successful when the following criteria are met:')

        success_criteria_list = extended_data.get('success_criteria', [])
        if success_criteria_list:
            for i, criterion in enumerate(success_criteria_list, 1):
                doc.add_heading(f'4.{i} {criterion}', level=2)
                definition = SUCCESS_CRITERIA_DEFINITIONS.get(criterion, "")
                if definition:
                    doc.add_paragraph(definition)

        custom_criteria = extended_data.get('success_criteria_custom', '')
        if custom_criteria:
            doc.add_heading(f'4.{len(success_criteria_list) + 1} Additional Criteria', level=2)
            doc.add_paragraph(custom_criteria)

        # 5. Deliverables
        doc.add_heading('5. Deliverables', level=1)
        doc.add_paragraph('The following deliverables are required to achieve the success criteria:')

        project_type = form_data.get('project_type', '')
        deliverables = PROJECT_TYPE_DELIVERABLES.get(project_type, [])
        if deliverables:
            deliverables_table = doc.add_table(rows=len(deliverables) + 1, cols=3)
            deliverables_table.style = 'Table Grid'

            # Header row
            headers = ['Deliverable', 'Description', 'Owner']
            for i, header in enumerate(headers):
                deliverables_table.rows[0].cells[i].text = header
                deliverables_table.rows[0].cells[i].paragraphs[0].runs[0].bold = True

            # Data rows
            for i, d in enumerate(deliverables, 1):
                owner = d['owner']
                if owner == 'customer':
                    owner = customer_name
                deliverables_table.rows[i].cells[0].text = d['deliverable']
                deliverables_table.rows[i].cells[1].text = d['description']
                deliverables_table.rows[i].cells[2].text = owner

        doc.add_paragraph()

        # 6. Technical Integration
        doc.add_heading('6. Technical Integration', level=1)

        primary_erp = form_data.get('primary_erp_system') or extended_data.get('target_erp', 'N/A')
        p = doc.add_paragraph()
        p.add_run('Target ERP System: ').bold = True
        p.add_run(primary_erp)

        if extended_data.get('current_workflow'):
            p = doc.add_paragraph()
            p.add_run('Current Workflow Solution: ').bold = True
            p.add_run(extended_data.get('current_workflow'))

        if integrations:
            p = doc.add_paragraph()
            p.add_run('Integration Points:').bold = True
            for integration in integrations:
                integ_name = integration.get('integration_name', integration.get('integration_type', 'Unknown'))
                doc.add_paragraph(integ_name, style='List Bullet')

        users_in_studio = form_data.get('users_work_in_studio', False)
        p = doc.add_paragraph()
        p.add_run('User Interface: ').bold = True
        p.add_run('Hypatos Studio' if users_in_studio else 'ERP System')

        # 7. Stakeholders
        doc.add_heading('7. Project Stakeholders', level=1)

        doc.add_heading('7.1 Customer Team', level=2)

        customer_stakeholders = [
            ('project_sponsor', 'Project Sponsor'),
            ('project_lead', 'Project Lead'),
            ('business_lead', 'Business Lead'),
            ('technical_lead', 'Technical Lead'),
            ('ap_accountants_lead', 'AP Accountants Lead'),
        ]

        for field_prefix, role in customer_stakeholders:
            name = extended_data.get(f'{field_prefix}_name', '')
            email = extended_data.get(f'{field_prefix}_email', '')
            if name or email:
                p = doc.add_paragraph()
                p.add_run(f'{role}:').bold = True
                if name:
                    doc.add_paragraph(f"Name: {name}", style='List Bullet')
                if email:
                    doc.add_paragraph(f"Email: {email}", style='List Bullet')

        doc.add_heading('7.2 Hypatos Team', level=2)

        hypatos_stakeholders = [
            ('ae', 'Account Executive'),
            ('sa', 'Solutions Architect'),
            ('pm', 'Project Manager'),
            ('csm', 'Customer Success Manager'),
        ]

        for field_prefix, role in hypatos_stakeholders:
            name = form_data.get(f'{field_prefix}_name', '')
            email = form_data.get(f'{field_prefix}_email', '')
            if name or email:
                p = doc.add_paragraph()
                p.add_run(f'{role}:').bold = True
                if name:
                    doc.add_paragraph(f"Name: {name}", style='List Bullet')
                if email:
                    doc.add_paragraph(f"Email: {email}", style='List Bullet')

        # 8. Project Delivery & PMO Services
        doc.add_heading('8. Project Delivery & PMO Services', level=1)

        doc.add_heading('8.1 Project Management', level=2)
        doc.add_paragraph('Hypatos will provide comprehensive project management services including:')
        pmo_services = [
            'Project planning and scheduling',
            'Regular status updates and reporting',
            'Risk and issue management',
            'Change request management',
            'Stakeholder communication and coordination'
        ]
        for service in pmo_services:
            doc.add_paragraph(service, style='List Bullet')

        doc.add_heading('8.2 Project Language & Documentation', level=2)
        language_constraints = form_data.get('language_constraints', 'No language constraints - English is fine')
        p = doc.add_paragraph()
        p.add_run('Language Requirements: ').bold = True
        p.add_run(language_constraints)

        if "German" in language_constraints:
            doc.add_paragraph(
                "Note: German language requirements may impact project costs and timeline. "
                "All project documentation and meetings will be conducted in German as requested."
            ).italic = True
        else:
            doc.add_paragraph('All project documentation, meetings, and materials will be provided in English.')

        # 9. Project Risks
        if form_data.get('project_risks'):
            doc.add_heading('9. Project Risks & Mitigation', level=1)
            doc.add_paragraph(form_data['project_risks'])

        # Document Approval
        doc.add_heading('Document Approval', level=1)

        approval_table = doc.add_table(rows=4, cols=4)
        approval_table.style = 'Table Grid'

        # Header row
        headers = ['Role', 'Name', 'Signature', 'Date']
        for i, header in enumerate(headers):
            approval_table.rows[0].cells[i].text = header
            approval_table.rows[0].cells[i].paragraphs[0].runs[0].bold = True

        # Data rows
        approval_roles = ['Customer Sponsor', 'Hypatos Account Executive', 'Hypatos Solutions Architect']
        for i, role in enumerate(approval_roles, 1):
            approval_table.rows[i].cells[0].text = role

        doc.add_paragraph()

        # Footer
        footer = doc.add_paragraph()
        footer_run = footer.add_run(f"Generated by Hypatos Onboarding Automation System on {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        footer_run.italic = True
        footer_run.font.size = Pt(9)
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d')
        filename = f"{timestamp}_{customer_acronym}_Statement_of_Work.docx"
        filepath = self.output_dir / filename

        # Save to file
        doc.save(filepath)

        # Also return bytes for download
        doc_bytes = io.BytesIO()
        doc.save(doc_bytes)
        doc_bytes.seek(0)

        logger.info(f"Generated SOW (Word): {filepath}")
        return str(filepath), doc_bytes.getvalue()

    def generate_success_contract(self, form_data: Dict[str, Any], submission_id: int) -> str:
        """
        Generate Success Contract markdown document from template

        Args:
            form_data: Form submission data
            submission_id: Submission ID

        Returns:
            Path to generated document
        """
        customer_name = form_data.get('customer_name', 'Customer')
        customer_acronym = self.generate_customer_acronym(customer_name)

        # Generate filename
        timestamp = datetime.now().strftime('%Y%m%d')
        filename = f"{timestamp}_{customer_acronym}_Success_Contract.md"
        filepath = self.output_dir / filename

        # Load and render template
        template = self._load_template('success_contract_template.md')
        if template:
            context = self._build_template_context(form_data)
            content = self._render_template(template, context)
            logger.info("Using template file for Success Contract generation")
        else:
            # Fallback to basic content if template not found
            content = f"# Success Contract\n## {customer_name}\n\nTemplate not found. Please create templates/success_contract_template.md"
            logger.warning("Success Contract template not found")

        # Write to file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Generated Success Contract: {filepath}")
        return str(filepath)

    def generate_solution_design(self, form_data: Dict[str, Any], submission_id: int) -> str:
        """
        Generate Solution Design Document markdown

        Args:
            form_data: Form submission data
            submission_id: Submission ID

        Returns:
            Path to generated document
        """
        customer_name = form_data.get('customer_name', 'Customer')
        customer_acronym = self.generate_customer_acronym(customer_name)

        timestamp = datetime.now().strftime('%Y%m%d')
        filename = f"{timestamp}_{customer_acronym}_Solution_Design.md"
        filepath = self.output_dir / filename

        template = self._load_template('solution_design_invoice_processing_template.md')
        if template:
            context = self._build_template_context(form_data)
            content = self._render_template(template, context)
            logger.info("Using template file for Solution Design generation")
        else:
            content = f"# Solution Design Document\n## {customer_name}\n\nTemplate not found."
            logger.warning("Solution Design template not found")

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Generated Solution Design: {filepath}")
        return str(filepath)

    def generate_all_documents(self, form_data: Dict[str, Any], submission_id: int) -> Dict[str, Any]:
        """
        Generate all documents for a submission

        Args:
            form_data: Form submission data
            submission_id: Submission ID

        Returns:
            Dictionary mapping document type to file path and bytes
        """
        documents = {}

        try:
            # Generate SOW (Markdown)
            sow_path = self.generate_sow(form_data, submission_id)
            documents['sow'] = sow_path
            logger.info(f"Generated SOW (Markdown) for submission {submission_id}")

            # Generate SOW (Word)
            sow_docx_path, sow_docx_bytes = self.generate_sow_docx(form_data, submission_id)
            documents['sow_docx'] = sow_docx_path
            documents['sow_docx_bytes'] = sow_docx_bytes
            logger.info(f"Generated SOW (Word) for submission {submission_id}")

            # Generate Success Contract (Markdown)
            success_contract_path = self.generate_success_contract(form_data, submission_id)
            documents['success_contract'] = success_contract_path
            logger.info(f"Generated Success Contract for submission {submission_id}")

            # Generate Solution Design Document (Markdown)
            solution_design_path = self.generate_solution_design(form_data, submission_id)
            documents['solution_design'] = solution_design_path
            logger.info(f"Generated Solution Design for submission {submission_id}")

        except Exception as e:
            logger.error(f"Error generating documents: {e}")
            raise

        return documents
