"""
Form Validation
"""

import re
from typing import Dict, List, Any

from config.settings import VALIDATION_CONFIG
from config.constants import FEATURE_CATEGORIES


class FormValidator:
    """Validates form data"""

    def __init__(self):
        self.email_pattern = re.compile(VALIDATION_CONFIG["email_pattern"])
        self.min_accuracy = VALIDATION_CONFIG["min_accuracy"]
        self.max_accuracy = VALIDATION_CONFIG["max_accuracy"]

    def validate_form_data(self, form_data: Dict[str, Any], strict: bool = False) -> List[str]:
        """
        Validate complete form data

        Args:
            form_data: Dictionary containing all form data
            strict: If True, require all optional fields for generation

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        # Validate required fields
        errors.extend(self.validate_required_fields(form_data))

        # Validate emails
        errors.extend(self.validate_emails(form_data))

        # Validate accuracy targets
        errors.extend(self.validate_accuracy_targets(form_data))

        # Validate features
        errors.extend(self.validate_features(form_data))

        # Strict validation for generation
        if strict:
            errors.extend(self.validate_for_generation(form_data))

        return errors

    def validate_required_fields(self, form_data: Dict[str, Any]) -> List[str]:
        """Validate required fields are present and not empty"""
        errors = []

        required_fields = {
            'customer_name': 'Customer Name',
            'project_name': 'Project Name',
            'project_type': 'Project Type',
            'ae_name': 'Account Executive Name',
            'ae_email': 'Account Executive Email',
            'sa_name': 'Solutions Architect Name',
            'sa_email': 'Solutions Architect Email'
        }

        for field, label in required_fields.items():
            if not form_data.get(field) or not str(form_data.get(field)).strip():
                errors.append(f"{label} is required")

        return errors

    def validate_emails(self, form_data: Dict[str, Any]) -> List[str]:
        """Validate email format for all email fields"""
        errors = []

        email_fields = {
            'client_sponsor_email': 'Client Sponsor Email',
            'technical_lead_email': 'Technical Lead Email',
            'business_lead_email': 'Business Lead Email',
            'ae_email': 'Account Executive Email',
            'sa_email': 'Solutions Architect Email',
            'pm_email': 'Project Manager Email'
        }

        for field, label in email_fields.items():
            email = form_data.get(field)
            if email and not self.validate_email(email):
                errors.append(f"{label} has invalid format")

        return errors

    def validate_email(self, email: str) -> bool:
        """Validate single email address"""
        if not email:
            return True  # Empty is valid (for optional fields)
        return bool(self.email_pattern.match(email))

    def validate_accuracy_targets(self, form_data: Dict[str, Any]) -> List[str]:
        """Validate accuracy target ranges"""
        errors = []

        # Overall accuracy target
        overall_accuracy = form_data.get('overall_accuracy_target')
        if overall_accuracy is not None:
            if not (self.min_accuracy <= overall_accuracy <= self.max_accuracy):
                errors.append(
                    f"Overall accuracy target must be between {self.min_accuracy}% and {self.max_accuracy}%"
                )

        # Document type accuracy targets
        document_types = form_data.get('document_types', [])
        for doc_type in document_types:
            accuracy = doc_type.get('accuracy_target')
            if accuracy is not None:
                if not (self.min_accuracy <= accuracy <= self.max_accuracy):
                    errors.append(
                        f"Accuracy target for {doc_type.get('document_type')} must be between "
                        f"{self.min_accuracy}% and {self.max_accuracy}%"
                    )

        return errors

    def validate_features(self, form_data: Dict[str, Any]) -> List[str]:
        """Validate feature selections"""
        errors = []

        # Feature validation removed - capabilities are determined by use cases
        # and answers to technical questions, not explicit feature checkboxes

        return errors

    def validate_for_generation(self, form_data: Dict[str, Any]) -> List[str]:
        """Additional strict validation for document generation"""
        errors = []

        # Must have use cases defined
        use_cases = form_data.get('use_cases', '')
        if not use_cases or not str(use_cases).strip():
            errors.append("At least one use case must be selected")

        # Must have go-live date for generation
        if not form_data.get('go_live_date'):
            errors.append("Go-Live Date is required for document generation")

        # Must have document volume estimate
        if not form_data.get('annual_document_volume'):
            errors.append("Annual document volume is required for document generation")

        return errors

    def validate_stakeholder_completeness(self, form_data: Dict[str, Any]) -> List[str]:
        """Validate stakeholder information is complete"""
        errors = []
        warnings = []

        # If name is provided, email should be too (and vice versa)
        stakeholder_pairs = [
            ('client_sponsor_name', 'client_sponsor_email', 'Client Sponsor'),
            ('technical_lead_name', 'technical_lead_email', 'Technical Lead'),
            ('business_lead_name', 'business_lead_email', 'Business Lead'),
            ('pm_name', 'pm_email', 'Project Manager')
        ]

        for name_field, email_field, label in stakeholder_pairs:
            name = form_data.get(name_field)
            email = form_data.get(email_field)

            if name and not email:
                warnings.append(f"{label} name provided but email is missing")
            elif email and not name:
                warnings.append(f"{label} email provided but name is missing")

        return warnings
