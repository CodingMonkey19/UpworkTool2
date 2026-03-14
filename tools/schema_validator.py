"""Schema validation for all data flowing through the WAT pipeline.

Validates job objects, search profiles, freelancer profiles, and AI output
against expected schemas. Raises descriptive errors for missing/invalid fields.
"""

from jsonschema import validate, ValidationError

JOB_OBJECT_SCHEMA = {
    "type": "object",
    "required": ["id", "title"],
    "properties": {
        "id": {"type": "string"},
        "title": {"type": "string"},
        "description": {"type": "string"},
        "publishedDateTime": {"type": "string"},
        "budget": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": ["FIXED", "HOURLY"]},
                "amount": {"type": ["number", "null"]},
                "minHourly": {"type": ["number", "null"]},
                "maxHourly": {"type": ["number", "null"]},
            },
        },
        "experienceLevel": {"type": ["string", "null"]},
        "proposalCount": {"type": ["integer", "null"]},
        "skills": {"type": "array", "items": {"type": "string"}},
        "url": {"type": ["string", "null"]},
        "ciphertext": {"type": ["string", "null"]},
        "client": {
            "type": "object",
            "properties": {
                "totalSpent": {"type": ["number", "null"]},
                "totalFeedback": {"type": ["number", "null"]},
                "totalReviews": {"type": ["integer", "null"]},
                "totalHires": {"type": ["integer", "null"]},
                "paymentVerified": {"type": ["boolean", "null"]},
                "location": {
                    "type": "object",
                    "properties": {
                        "country": {"type": ["string", "null"]},
                        "city": {"type": ["string", "null"]},
                    },
                },
            },
        },
    },
}

AI_OUTPUT_SCHEMA = {
    "type": "object",
    "required": [
        "opportunity_summary",
        "likely_pain_points",
        "client_cares_most_about",
        "urgency_level",
        "ideal_freelancer_type",
        "proposal_hook",
        "suggested_talking_points",
        "likely_objections",
        "proposal_draft",
    ],
    "properties": {
        "opportunity_summary": {"type": "string"},
        "likely_pain_points": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 5,
        },
        "client_cares_most_about": {"type": "string"},
        "urgency_level": {
            "type": "string",
            "enum": ["Low", "Medium", "High", "Critical"],
        },
        "ideal_freelancer_type": {"type": "string"},
        "proposal_hook": {"type": "string"},
        "suggested_talking_points": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 5,
        },
        "likely_objections": {
            "type": "array",
            "items": {"type": "string"},
            "minItems": 1,
            "maxItems": 4,
        },
        "proposal_draft": {"type": "string"},
    },
}

SEARCH_PROFILE_SCHEMA = {
    "type": "object",
    "required": ["id", "name"],
    "properties": {
        "id": {"type": "string"},
        "name": {"type": "string"},
        "enabled": {"type": "boolean"},
        "keywords": {
            "type": "object",
            "properties": {
                "include": {"type": "array", "items": {"type": "string"}},
                "exclude": {"type": "array", "items": {"type": "string"}},
            },
        },
        "budget": {"type": "object"},
        "experience_levels": {"type": "array", "items": {"type": "string"}},
        "job_type": {"type": ["string", "null"]},
        "location": {
            "type": "object",
            "properties": {
                "whitelist": {"type": "array", "items": {"type": "string"}},
                "blacklist": {"type": "array", "items": {"type": "string"}},
            },
        },
        "max_proposals": {"type": ["integer", "null"]},
        "require_payment_verified": {"type": "boolean"},
    },
}


def validate_job_object(job):
    """Validate a job object from the extension."""
    validate(instance=job, schema=JOB_OBJECT_SCHEMA)


def validate_ai_output(output):
    """Validate structured AI analysis output."""
    validate(instance=output, schema=AI_OUTPUT_SCHEMA)


def validate_search_profile(profile):
    """Validate a search profile configuration."""
    validate(instance=profile, schema=SEARCH_PROFILE_SCHEMA)


def validate_job_batch(jobs):
    """Validate a batch of jobs from the extension POST."""
    if not isinstance(jobs, list):
        raise ValidationError("Expected a list of job objects")
    errors = []
    for i, job in enumerate(jobs):
        try:
            validate_job_object(job)
        except ValidationError as e:
            errors.append(f"Job [{i}] (id={job.get('id', '?')}): {e.message}")
    if errors:
        raise ValidationError(f"Batch validation failed:\n" + "\n".join(errors))
