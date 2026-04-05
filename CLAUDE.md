# Onboarding Automation

Streamlit web application for generating professional services onboarding documents for document automation projects.

## Supported Use Cases

- Invoice Processing Automation
- Order to Cash Automation
- Delivery Note Automation
- Order Confirmation Automation
- Travel Expense Automation

## Generated Documents

Currently generates:
- **Statement of Work (SOW)** - Scope, deliverables, timeline, stakeholders
- **Success Contract** - Measurable outcomes, acceptance criteria, success metrics
- **Solution Design Document (SDD)** - Technical architecture, application components, system integrations, requirements

Additional document types can be added via templates.

## Tech Stack

- **Framework:** Streamlit 1.38.0 (multi-page app)
- **Database:** SQLite with WAL mode
- **Document Generation:** python-docx for Word files, Mustache-like templating for Markdown
- **Python:** 3.9+

## Project Structure

```
├── app.py                      # Main entry point
├── pages/                      # Streamlit pages (numbered for sidebar order)
│   ├── 1_New_Submission.py     # Form for creating submissions
│   ├── 2_Submission_History.py # View/edit past submissions (with delete)
│   ├── 3_Feature_Management.py # Manage feature definitions (with use case defaults)
│   └── 4_Data_Management.py    # Data overview, stakeholder assignments, regenerate docs
├── config/
│   ├── settings.py             # App configuration, paths, validation rules
│   └── form_questions.py       # Form structure, success criteria, deliverables, use case objectives
├── components/
│   └── feature_selector.py     # Feature selection UI with use-case-based auto-selection
├── database/
│   ├── db_manager.py           # DatabaseManager class - all DB operations
│   └── schema.sql              # SQLite schema
├── modules/
│   ├── document_generator.py   # DocumentGenerator - generates all onboarding documents
│   ├── form_handler.py         # FormHandler - manages form state and submission
│   └── validation.py           # Input validation
├── templates/
│   ├── sow_template.md                                     # Statement of Work template
│   ├── success_contract_template.md                        # Success Contract template
│   └── solution_design_invoice_processing_template.md      # Solution Design Document template
├── generated_documents/        # Output directory for generated docs
└── data/                       # SQLite database (ap_onboarding.db)
```

## Key Patterns

### Session State
- `st.session_state.db_manager` - DatabaseManager instance, initialized in app.py
- `st.session_state.form_data` - Current form data being edited
- `st.session_state.editing_submission_id` - ID of submission being edited
- `st.session_state._last_project_type` - Tracks project type for dynamic success criteria updates
- `st.session_state._last_use_case` - Tracks use case for dynamic objectives and feature updates

### Form Flow (Outside-Form Selectors)
The New Submission page renders key selectors **outside** the Streamlit form to enable dynamic updates:

1. **Use Case selector** → Sets default objectives (multiselect) and auto-selects features
2. **Features & Capabilities** → Checkboxes across 8 categories (see Feature Categories below)
3. **Project Type selector** → Sets default success criteria

This order ensures the use case drives feature defaults before the user sees the feature checkboxes.

### Use Cases & Dynamic Content
Use case selection determines:
- Default objectives (`USE_CASE_OBJECTIVES` in form_questions.py) - auto-populates `main_objectives` multiselect
- Default features (`default_use_cases` column in `feature_definitions` table) - auto-selects features in the form

### Project Types & Dynamic Content
Project type (Custom Demo, PoC, Pilot) determines:
- Default success criteria (`PROJECT_TYPE_SUCCESS_CRITERIA` in form_questions.py)
- Deliverables table (`PROJECT_TYPE_DELIVERABLES` in form_questions.py)
- Success criteria definitions (`SUCCESS_CRITERIA_DEFINITIONS` in form_questions.py)
- Template sections visibility (e.g., Technical Integration only shown for Pilot projects via `is_pilot` flag)

### Feature Categories
The app uses 8 feature categories, managed in Feature Management and rendered in `feature_selector.py`:

| Category code | Display name | Session state key |
|---|---|---|
| `professional_services` | Professional Services | `selected_professional_services` |
| `hypatos_studio` | Hypatos Studio | `selected_hypatos_studio` |
| `hypatos_insights` | Hypatos Insights | `selected_hypatos_insights` |
| `document_processing` | Document Processing | `selected_document_processing` |
| `translation_ai` | Translation AI | `selected_translation_ai` |
| `data_enrichment` | Data Enrichment | `selected_data_enrichment` |
| `integration` | Integration | `selected_integration` |
| `archiving` | Archiving | `selected_archiving` |

All features (including integrations) are stored in `submission_core_features` with `{"_category": "<category_code>"}` in the `configuration` JSON field. The `integration` category is additionally written to `submission_integrations` for backward compat.

Template placeholders follow the pattern `{{#<category_code>}}` / `{{#<category_code>_list}}` / `{{/<category_code>}}`.

**Note:** Old category names (`core`, `document_types`, `validation`, `integrations`, `governance`) no longer exist. Old DB tables (`submission_document_types`, `submission_validation_features`, `submission_governance`) are read for backward compat only — no new data is written to them.

### Feature Management & Use Case Defaults
Features in `feature_definitions` table have a `default_use_cases` column (JSON array).
When a use case is selected in the form:
1. Feature session state keys are cleared
2. On re-initialization, `feature_selector.py` checks each feature's `default_use_cases`
3. Features matching the selected use case are auto-selected
4. Users can still manually add/remove features after auto-selection

Admin configures defaults in Feature Management page via "Default for Use Cases" multiselect.

### Stakeholder Roles
**Hypatos Team:** AE (Account Executive), SA (Solutions Architect), PM (Project Manager), CSM (Customer Success Manager)
**Customer Team:** Project Sponsor, Project Lead, Business Lead, Technical Lead, Process Owner

### Streamlit Form Constraints
- Callbacks (`on_change`) only allowed on `st.form_submit_button`, not on widgets inside forms
- For dynamic updates based on widget values, place the widget outside the form and use session state tracking with `st.rerun()`

### Document Generation
1. `DocumentGenerator.generate_all_documents()` creates all configured document types
2. Templates use Mustache-style placeholders: `{{variable}}`, `{{#section}}...{{/section}}`, `{{^section}}...{{/section}}` (inverted)
3. Both Markdown (.md) and Word (.docx) formats are generated
4. Files saved to `generated_documents/` with naming: `{date}_{customer_acronym}_{document_type}.{ext}`
5. New document types can be added by creating templates and extending DocumentGenerator
6. Conditional flags in template context: `is_pilot`, `is_german` control section visibility
7. `main_objectives` (list) is converted to bulleted markdown in template context

### Form Field Defaults
Form questions in `form_questions.py` support a `default` property for pre-filling fields:
```python
{
    "id": "project_background",
    "label": "Project Background and Goals",
    "type": "textarea",
    "default": "Default text here..."
}
```
Defaults are applied in `render_question()` in `1_New_Submission.py` when session state doesn't have a value.

## Database

SQLite database at `data/ap_onboarding.db`. Key tables:
- `submissions` - Main submission data (customer, project, stakeholders)
- `submission_core_features` - All selected features (all 8 categories), with `_category` in config JSON
- `submission_integrations` - Integration features (also written here for backward compat)
- `generated_documents` - Tracks generated document metadata
- `feature_definitions` - Master data for available features (includes `default_use_cases` JSON column)
- `feature_requirements` - Requirement-solution mappings per feature (used in Solution Design Document)

Legacy tables (read-only, no new data written):
- `submission_document_types`, `submission_validation_features`, `submission_governance`

### Schema Changes
When adding new columns to `submissions`:
1. Update `database/schema.sql`
2. Update INSERT statement in `db_manager.py` (column names AND values count)
3. For existing databases, run `ALTER TABLE submissions ADD COLUMN column_name TYPE;`

### Key Database Columns
- `project_type` - CHECK constraint: `('Custom Demo', 'PoC', 'Pilot')`
- `extended_data` - JSON column for additional form fields not in main schema
- `feature_definitions.default_use_cases` - JSON array of use case names for auto-selection

## Running the App

```bash
source venv/bin/activate
streamlit run app.py
```

App runs at http://localhost:8501

## Common Tasks

### Adding a New Use Case
1. Add to `use_cases` options in `config/form_questions.py` (project_setup section)
2. Add objectives to `USE_CASE_OBJECTIVES` in `config/form_questions.py`
3. Add objective strings to `main_objectives` multiselect options in `config/form_questions.py`
4. Update `use_case_options` list in `pages/1_New_Submission.py`
5. Update "Default for Use Cases" options in `pages/3_Feature_Management.py`
6. Assign existing features to the new use case via Feature Management UI

### Adding a New Stakeholder Role
1. Add fields to `config/form_questions.py` (stakeholders section)
2. Add columns to `database/schema.sql`
3. Update INSERT in `database/db_manager.py`
4. Add to template context in `modules/document_generator.py`
5. Update templates in `templates/`
6. For existing DB: `ALTER TABLE submissions ADD COLUMN name TEXT; ALTER TABLE submissions ADD COLUMN email TEXT;`

### Adding New Success Criteria
1. Add to `PROJECT_TYPE_SUCCESS_CRITERIA` in `config/form_questions.py`
2. Add definition to `SUCCESS_CRITERIA_DEFINITIONS`
3. Add to the multiselect options in form_questions.py under project_setup section

### Modifying Deliverables
Edit `PROJECT_TYPE_DELIVERABLES` in `config/form_questions.py`. Structure:
```python
{"deliverable": "Name", "description": "Description", "owner": "Hypatos" | "customer"}
```
"customer" owner is replaced with actual customer name in templates.

### Adding New Document Types
1. Create template in `templates/` (e.g., `solution_design_template.md`)
2. Add document type to `generated_documents` table schema if tracking is needed
3. Add generation method in `modules/document_generator.py`
4. Update `generate_all_documents()` to include the new document
5. Add UI controls in the relevant page (e.g., download buttons)

### Adding Conditional Template Sections
To show/hide sections based on project type:
1. Add a flag in `_build_template_context()` in `document_generator.py`:
   ```python
   is_pilot = project_type == 'Pilot'
   ```
2. Add the flag to the context dictionary
3. Wrap template section with `{{#is_pilot}}...{{/is_pilot}}` (shown if true) or `{{^is_pilot}}...{{/is_pilot}}` (shown if false)

### Configuring Feature Defaults per Use Case
1. Go to Feature Management page
2. Edit a feature
3. In "Default for Use Cases" multiselect, select which use cases should auto-select this feature
4. Save — when users select that use case in New Submission, the feature will be auto-checked

### Managing Feature Requirements & Solutions
Each feature can have 1-n requirement-solution rows, used in the Solution Design Document:
1. Go to Feature Management → "📋 Requirements & Solutions" tab
2. Select a feature from the dropdown
3. Add rows with: Requirement, Description, Solution, Display Order
4. Rows can be edited inline or deleted
5. In document generation, use `db_manager.get_requirements_by_feature(feature_code)` or `db_manager.get_all_requirements()` to fetch rows for the selected features

`feature_requirements` table columns:
- `feature_code` - links to `feature_definitions`
- `requirement` - the requirement name/title
- `description` - detailed description
- `solution` - how Hypatos addresses this requirement
- `display_order` - controls row order in the SDD

## Testing

No tests currently implemented. The `tests/` directory contains only `__init__.py`.

## Notes

- All form data stored in `extended_data` JSON column for flexible storage of additional fields
- Document generation supports both template-based (Markdown) and programmatic (Word) approaches
- The app uses WAL mode for SQLite to handle concurrent access from Streamlit
- Submissions can be deleted from Submission History page (with confirmation)
- `main_objectives` is a multiselect field (list), converted to bulleted text for document templates
- `top_three_objectives` was renamed to `main_objectives` — update any references in custom code
- Feature categories were migrated from 5 old categories to 8 new ones — do not use old category codes in new code
- Document types (previously a separate category with accuracy targets) are now regular features under `document_processing`
