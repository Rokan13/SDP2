from database import (
    add_evidence as db_add_evidence,
    get_evidence_by_case as db_get_evidence_by_case,
    update_evidence as db_update_evidence,
    delete_evidence as db_delete_evidence
)


# Add a new evidence to a case
def add_evidence(case_id, evidence_data):
    """Add evidence to a specific case."""

    if not case_id:
        raise ValueError("Case ID is required.")

    if not isinstance(evidence_data, dict):
        raise ValueError("Evidence information must be a dictionary.")

    if not evidence_data.get("evidence_name"):
        raise ValueError("Evidence name is required.")

    clean_data = evidence_data.copy()

    # Remove unnecessary spaces from text fields
    clean_data["evidence_name"] = clean_data["evidence_name"].strip()

    if clean_data.get("evidence_type") is not None:
        clean_data["evidence_type"] = clean_data["evidence_type"].strip()

    if clean_data.get("description") is not None:
        clean_data["description"] = clean_data["description"].strip()

    if clean_data.get("collected_date") is not None:
        clean_data["collected_date"] = clean_data["collected_date"].strip()

    return db_add_evidence(case_id, clean_data)


# View all evidence of a specific case
def get_evidence_by_case(case_id):
    """Return all evidence belonging to a case."""

    if not case_id:
        raise ValueError("Case ID is required.")

    return db_get_evidence_by_case(case_id)


# Update existing evidence
def update_evidence(evidence_id, evidence_data):
    """Update evidence information."""

    if not evidence_id:
        raise ValueError("Evidence ID is required.")

    if not isinstance(evidence_data, dict):
        raise ValueError("Evidence information must be a dictionary.")

    if not evidence_data.get("evidence_name"):
        raise ValueError("Evidence name is required.")

    clean_data = evidence_data.copy()

    # Remove unnecessary spaces from text fields
    clean_data["evidence_name"] = clean_data["evidence_name"].strip()

    if clean_data.get("evidence_type") is not None:
        clean_data["evidence_type"] = clean_data["evidence_type"].strip()

    if clean_data.get("description") is not None:
        clean_data["description"] = clean_data["description"].strip()

    if clean_data.get("collected_date") is not None:
        clean_data["collected_date"] = clean_data["collected_date"].strip()

    result = db_update_evidence(evidence_id, clean_data)

    if not result:
        raise ValueError("Evidence does not exist or could not be updated.")

    return True


# Delete evidence
def delete_evidence(evidence_id):
    """Delete one evidence record."""

    if not evidence_id:
        raise ValueError("Evidence ID is required.")

    result = db_delete_evidence(evidence_id)

    if not result:
        raise ValueError("Evidence does not exist.")

    return True