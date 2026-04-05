"""
Database Manager for AP Onboarding Automation
Handles all database operations using SQLite
"""

import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from config.settings import DATABASE_CONFIG


class DatabaseManager:
    """Manages all database operations"""

    def __init__(self, db_path: Optional[Path] = None):
        """Initialize database manager"""
        self.db_path = db_path or DATABASE_CONFIG["db_path"]
        self.schema_path = DATABASE_CONFIG["schema_path"]
        self.connection = None

    def connect(self):
        """Establish database connection"""
        self.connection = sqlite3.connect(
            str(self.db_path),
            check_same_thread=False,
            timeout=30.0  # Wait up to 30 seconds for locks to clear
        )
        self.connection.row_factory = sqlite3.Row  # Enable column access by name
        # Enable WAL mode for better concurrency
        self.connection.execute("PRAGMA journal_mode=WAL")
        return self.connection

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            self.connection = None

    def initialize_schema(self):
        """Create tables if they don't exist"""
        with open(self.schema_path, 'r') as f:
            schema_sql = f.read()

        cursor = self.connection.cursor()
        cursor.executescript(schema_sql)
        self.connection.commit()

    def save_submission(self, form_data: Dict[str, Any], status: str = 'draft') -> int:
        """
        Save submission with all related features

        Args:
            form_data: Dictionary containing all form data
            status: Submission status ('draft', 'completed', 'archived')

        Returns:
            Submission ID
        """
        cursor = self.connection.cursor()

        # Generate UUID for submission
        submission_uuid = str(uuid.uuid4())

        # Insert main submission
        cursor.execute('''
            INSERT INTO submissions (
                submission_uuid, customer_name, project_name, project_type,
                industry, go_live_date, project_duration_months,
                client_sponsor_name, client_sponsor_email,
                technical_lead_name, technical_lead_email,
                business_lead_name, business_lead_email,
                ae_name, ae_email, sa_name, sa_email, pm_name, pm_email,
                csm_name, csm_email,
                estimated_document_volume_monthly, primary_erp_system,
                compliance_requirements, users_work_in_studio, overall_accuracy_target,
                processing_speed_target, special_requirements, notes, extended_data, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            submission_uuid,
            form_data.get('customer_name'),
            form_data.get('project_name'),
            form_data.get('project_type'),
            form_data.get('industry'),
            form_data.get('go_live_date'),
            form_data.get('project_duration_months'),
            form_data.get('client_sponsor_name'),
            form_data.get('client_sponsor_email'),
            form_data.get('technical_lead_name'),
            form_data.get('technical_lead_email'),
            form_data.get('business_lead_name'),
            form_data.get('business_lead_email'),
            form_data.get('ae_name'),
            form_data.get('ae_email'),
            form_data.get('sa_name'),
            form_data.get('sa_email'),
            form_data.get('pm_name'),
            form_data.get('pm_email'),
            form_data.get('csm_name'),
            form_data.get('csm_email'),
            form_data.get('estimated_document_volume_monthly'),
            form_data.get('primary_erp_system'),
            json.dumps(form_data.get('compliance_requirements', [])),
            form_data.get('users_work_in_studio'),
            form_data.get('overall_accuracy_target'),
            form_data.get('processing_speed_target'),
            form_data.get('special_requirements'),
            form_data.get('notes'),
            json.dumps(form_data.get('extended_data', {})),
            status
        ))

        submission_id = cursor.lastrowid

        # Save all non-integration features to submission_core_features
        non_integration_keys = [
            'professional_services', 'hypatos_studio', 'hypatos_insights',
            'document_processing', 'translation_ai', 'data_enrichment', 'archiving'
        ]
        for category_key in non_integration_keys:
            for feature_data in form_data.get(category_key, []):
                config = feature_data.get('configuration', {})
                config['_category'] = category_key
                cursor.execute('''
                    INSERT INTO submission_core_features (
                        submission_id, feature_code, enabled, configuration
                    ) VALUES (?, ?, ?, ?)
                ''', (
                    submission_id,
                    feature_data['feature_code'],
                    feature_data.get('enabled', True),
                    json.dumps(config)
                ))

        # Save integration features
        for integration_data in form_data.get('integration', []):
            cursor.execute('''
                INSERT INTO submission_integrations (
                    submission_id, integration_type, integration_name, configuration
                ) VALUES (?, ?, ?, ?)
            ''', (
                submission_id,
                integration_data.get('feature_code') or integration_data.get('integration_type', ''),
                integration_data.get('feature_name') or integration_data.get('integration_name'),
                json.dumps(integration_data.get('configuration', {}))
            ))

        self.connection.commit()
        return submission_id

    def get_submission_by_id(self, submission_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve submission data by ID"""
        cursor = self.connection.cursor()

        cursor.execute('SELECT * FROM submissions WHERE id = ?', (submission_id,))
        row = cursor.fetchone()

        if not row:
            return None

        submission = dict(row)

        # Parse JSON fields
        if submission.get('compliance_requirements'):
            submission['compliance_requirements'] = json.loads(submission['compliance_requirements'])

        if submission.get('extended_data'):
            submission['extended_data'] = json.loads(submission['extended_data'])

        return submission

    def get_submission_features(self, submission_id: int) -> Dict[str, List[Dict[str, Any]]]:
        """Get all features for a submission"""
        cursor = self.connection.cursor()
        features = {}

        # Get core features (all non-integration categories stored here)
        # Join with feature_definitions to get feature_name and feature_category
        cursor.execute('''
            SELECT scf.*, fd.feature_name as fd_feature_name, fd.feature_category as fd_feature_category
            FROM submission_core_features scf
            LEFT JOIN feature_definitions fd ON scf.feature_code = fd.feature_code
            WHERE scf.submission_id = ?
        ''', (submission_id,))

        # Initialize all category keys
        category_keys = [
            'professional_services', 'hypatos_studio', 'hypatos_insights',
            'document_processing', 'translation_ai', 'data_enrichment', 'archiving',
            # Legacy keys for backward compatibility
            'core', 'validation', 'governance'
        ]
        for key in category_keys:
            features[key] = []

        for row in cursor.fetchall():
            feature = dict(row)
            if feature.get('configuration'):
                try:
                    feature['configuration'] = json.loads(feature['configuration'])
                except:
                    feature['configuration'] = {}

            # Get feature_name from feature_definitions join
            if feature.get('fd_feature_name') and not feature.get('feature_name'):
                feature['feature_name'] = feature['fd_feature_name']

            # Determine category: first from _category in config, then from feature_definitions
            config = feature.get('configuration', {})
            if isinstance(config, dict) and config.get('_category'):
                category = config['_category']
            elif feature.get('fd_feature_category'):
                category = feature['fd_feature_category']
            else:
                category = 'professional_services'  # default

            if category not in features:
                features[category] = []
            features[category].append(feature)

        # Get document types (legacy - backward compat)
        cursor.execute('SELECT * FROM submission_document_types WHERE submission_id = ?', (submission_id,))
        features['document_types'] = [dict(row) for row in cursor.fetchall()]

        # Get validation features (legacy - backward compat)
        cursor.execute('SELECT * FROM submission_validation_features WHERE submission_id = ?', (submission_id,))
        validation_features = []
        for row in cursor.fetchall():
            feature = dict(row)
            if feature.get('configuration'):
                try:
                    feature['configuration'] = json.loads(feature['configuration'])
                except:
                    feature['configuration'] = {}
            validation_features.append(feature)
        features['validation'] = validation_features

        # Get integrations
        cursor.execute('SELECT * FROM submission_integrations WHERE submission_id = ?', (submission_id,))
        integrations = []
        for row in cursor.fetchall():
            integration = dict(row)
            if integration.get('configuration'):
                try:
                    integration['configuration'] = json.loads(integration['configuration'])
                except:
                    integration['configuration'] = {}
            # Map integration_type → feature_code for consistency
            if not integration.get('feature_code') and integration.get('integration_type'):
                integration['feature_code'] = integration['integration_type']
            if not integration.get('feature_name') and integration.get('integration_name'):
                integration['feature_name'] = integration['integration_name']
            integrations.append(integration)
        features['integration'] = integrations
        features['integrations'] = integrations  # backward compat

        # Get governance features (legacy - backward compat)
        cursor.execute('SELECT * FROM submission_governance WHERE submission_id = ?', (submission_id,))
        governance_features = []
        for row in cursor.fetchall():
            feature = dict(row)
            if feature.get('configuration'):
                try:
                    feature['configuration'] = json.loads(feature['configuration'])
                except:
                    feature['configuration'] = {}
            governance_features.append(feature)
        features['governance'] = governance_features

        return features

    def get_submission_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent submissions for history view"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT id, submission_uuid, customer_name, project_name,
                   project_type, created_at, status
            FROM submissions
            ORDER BY created_at DESC
            LIMIT ?
        ''', (limit,))

        return [dict(row) for row in cursor.fetchall()]

    def save_generated_document(
        self,
        submission_id: int,
        document_type: str,
        file_path: str,
        file_size_bytes: Optional[int] = None,
        checksum: Optional[str] = None
    ) -> int:
        """Record generated document metadata"""
        cursor = self.connection.cursor()

        # Get current max version for this submission and document type
        cursor.execute('''
            SELECT MAX(version) FROM generated_documents
            WHERE submission_id = ? AND document_type = ?
        ''', (submission_id, document_type))

        result = cursor.fetchone()
        version = (result[0] or 0) + 1

        cursor.execute('''
            INSERT INTO generated_documents (
                submission_id, document_type, file_path, version,
                file_size_bytes, checksum
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            submission_id, document_type, file_path, version,
            file_size_bytes, checksum
        ))

        self.connection.commit()
        return cursor.lastrowid

    def update_submission_status(self, submission_id: int, status: str):
        """Update submission status"""
        cursor = self.connection.cursor()

        cursor.execute('''
            UPDATE submissions
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (status, submission_id))

        self.connection.commit()

    def get_generated_documents(self, submission_id: int) -> List[Dict[str, Any]]:
        """Get all generated documents for a submission"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM generated_documents
            WHERE submission_id = ?
            ORDER BY generated_at DESC
        ''', (submission_id,))

        return [dict(row) for row in cursor.fetchall()]

    # Feature Management Methods

    def get_all_features(self) -> List[Dict[str, Any]]:
        """Get all features from feature_definitions table"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM feature_definitions
            ORDER BY feature_category, display_order, feature_name
        ''')

        return [dict(row) for row in cursor.fetchall()]

    def get_features_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get features filtered by category"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM feature_definitions
            WHERE feature_category = ?
            ORDER BY display_order, feature_name
        ''', (category,))

        return [dict(row) for row in cursor.fetchall()]

    def get_active_features_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get only active features for a category"""
        cursor = self.connection.cursor()

        cursor.execute('''
            SELECT * FROM feature_definitions
            WHERE feature_category = ? AND active = 1
            ORDER BY display_order, feature_name
        ''', (category,))

        return [dict(row) for row in cursor.fetchall()]

    def add_feature(self, feature_data: Dict[str, Any]) -> int:
        """Add a new feature to feature_definitions"""
        cursor = self.connection.cursor()

        cursor.execute('''
            INSERT INTO feature_definitions (
                feature_code, feature_category, feature_name, description,
                default_enabled, default_use_cases, template_placeholder, affects_documents,
                display_order, active,
                internal_effort_days, internal_effort_multiplier,
                external_effort_days, external_effort_multiplier
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            feature_data['feature_code'],
            feature_data['feature_category'],
            feature_data['feature_name'],
            feature_data.get('description'),
            feature_data.get('default_enabled', False),
            feature_data.get('default_use_cases'),
            feature_data.get('template_placeholder'),
            feature_data.get('affects_documents'),
            feature_data.get('display_order', 0),
            feature_data.get('active', True),
            feature_data.get('internal_effort_days'),
            feature_data.get('internal_effort_multiplier'),
            feature_data.get('external_effort_days'),
            feature_data.get('external_effort_multiplier'),
        ))

        self.connection.commit()
        return cursor.lastrowid

    def update_feature(self, feature_id: int, feature_data: Dict[str, Any]):
        """Update an existing feature"""
        cursor = self.connection.cursor()

        cursor.execute('''
            UPDATE feature_definitions SET
                feature_category = ?,
                feature_name = ?,
                description = ?,
                default_enabled = ?,
                default_use_cases = ?,
                template_placeholder = ?,
                affects_documents = ?,
                display_order = ?,
                active = ?,
                internal_effort_days = ?,
                internal_effort_multiplier = ?,
                external_effort_days = ?,
                external_effort_multiplier = ?
            WHERE id = ?
        ''', (
            feature_data['feature_category'],
            feature_data['feature_name'],
            feature_data.get('description'),
            feature_data.get('default_enabled', False),
            feature_data.get('default_use_cases'),
            feature_data.get('template_placeholder'),
            feature_data.get('affects_documents'),
            feature_data.get('display_order', 0),
            feature_data.get('active', True),
            feature_data.get('internal_effort_days'),
            feature_data.get('internal_effort_multiplier'),
            feature_data.get('external_effort_days'),
            feature_data.get('external_effort_multiplier'),
            feature_id
        ))

        self.connection.commit()

    def toggle_feature_active(self, feature_id: int, active: bool):
        """Toggle feature active status"""
        cursor = self.connection.cursor()

        cursor.execute('''
            UPDATE feature_definitions
            SET active = ?
            WHERE id = ?
        ''', (active, feature_id))

        self.connection.commit()

    def delete_feature(self, feature_id: int):
        """Delete a feature (use toggle_feature_active instead for soft delete)"""
        cursor = self.connection.cursor()

        cursor.execute('''
            DELETE FROM feature_definitions
            WHERE id = ?
        ''', (feature_id,))

        self.connection.commit()

    def get_requirements_by_feature(self, feature_code: str) -> List[Dict[str, Any]]:
        """Get all requirement-solution rows for a feature"""
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT * FROM feature_requirements
            WHERE feature_code = ?
            ORDER BY display_order, id
        ''', (feature_code,))
        return [dict(row) for row in cursor.fetchall()]

    def get_all_requirements(self) -> List[Dict[str, Any]]:
        """Get all requirement-solution rows across all features"""
        cursor = self.connection.cursor()
        cursor.execute('''
            SELECT fr.*, fd.feature_name
            FROM feature_requirements fr
            LEFT JOIN feature_definitions fd ON fr.feature_code = fd.feature_code
            ORDER BY fr.feature_code, fr.display_order, fr.id
        ''')
        return [dict(row) for row in cursor.fetchall()]

    def add_requirement(self, data: Dict[str, Any]) -> int:
        """Add a requirement-solution row for a feature"""
        cursor = self.connection.cursor()
        cursor.execute('''
            INSERT INTO feature_requirements (feature_code, requirement, description, solution, display_order)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data['feature_code'],
            data['requirement'],
            data.get('description', ''),
            data.get('solution', ''),
            data.get('display_order', 0)
        ))
        self.connection.commit()
        return cursor.lastrowid

    def update_requirement(self, requirement_id: int, data: Dict[str, Any]):
        """Update a requirement-solution row"""
        cursor = self.connection.cursor()
        cursor.execute('''
            UPDATE feature_requirements SET
                requirement = ?,
                description = ?,
                solution = ?,
                display_order = ?
            WHERE id = ?
        ''', (
            data['requirement'],
            data.get('description', ''),
            data.get('solution', ''),
            data.get('display_order', 0),
            requirement_id
        ))
        self.connection.commit()

    def delete_requirement(self, requirement_id: int):
        """Delete a requirement-solution row"""
        cursor = self.connection.cursor()
        cursor.execute('DELETE FROM feature_requirements WHERE id = ?', (requirement_id,))
        self.connection.commit()

    def delete_submission(self, submission_id: int) -> bool:
        """
        Delete a submission and all related records

        Args:
            submission_id: ID of the submission to delete

        Returns:
            True if deletion was successful
        """
        cursor = self.connection.cursor()

        try:
            # Delete related records first (in case CASCADE doesn't work)
            cursor.execute('DELETE FROM submission_document_types WHERE submission_id = ?', (submission_id,))
            cursor.execute('DELETE FROM submission_core_features WHERE submission_id = ?', (submission_id,))
            cursor.execute('DELETE FROM submission_validation_features WHERE submission_id = ?', (submission_id,))
            cursor.execute('DELETE FROM submission_integrations WHERE submission_id = ?', (submission_id,))
            cursor.execute('DELETE FROM submission_governance WHERE submission_id = ?', (submission_id,))
            cursor.execute('DELETE FROM generated_documents WHERE submission_id = ?', (submission_id,))

            # Delete the main submission
            cursor.execute('DELETE FROM submissions WHERE id = ?', (submission_id,))

            self.connection.commit()
            return True
        except Exception as e:
            self.connection.rollback()
            raise e
