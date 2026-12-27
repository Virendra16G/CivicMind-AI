"""Pure-Python deterministic eligibility engine (never uses an LLM for calculations)."""

from typing import Any

from app.schemas.scheme import EligibilityCheckResponse, EligibilityRuleOutcome


def evaluate_scheme_eligibility(
    scheme_doc: dict[str, Any],
    attributes: dict[str, Any],
) -> EligibilityCheckResponse:
    """Evaluate structured eligibility rules deterministically against citizen attributes.

    Returns a preliminary rule-based indication (never an official government approval).
    """
    rules = scheme_doc.get("eligibility_rules") or {}
    checks: list[EligibilityRuleOutcome] = []
    missing_fields: list[str] = []

    # 1. State / Jurisdiction
    allowed_states = [s.upper() for s in rules.get("state_codes", []) if s]
    if allowed_states and "CENTRAL" not in allowed_states:
        user_state = (attributes.get("state_code") or "").upper()
        if not user_state:
            missing_fields.append("state_code")
            checks.append(
                EligibilityRuleOutcome(
                    rule="state_code",
                    passed=None,
                    message=f"State required ({', '.join(allowed_states)}).",
                )
            )
        else:
            ok = user_state in allowed_states
            checks.append(
                EligibilityRuleOutcome(
                    rule="state_code",
                    passed=ok,
                    message=(
                        f"State '{user_state}' matches scheme jurisdiction."
                        if ok
                        else f"State '{user_state}' is outside {', '.join(allowed_states)}."
                    ),
                )
            )

    # 2. Domicile
    if rules.get("domicile_required"):
        dom = attributes.get("is_domicile_maharashtra")
        if dom is None:
            user_state = (attributes.get("state_code") or "").upper()
            dom = True if user_state == "MH" else None
        if dom is None:
            missing_fields.append("is_domicile_maharashtra")
            checks.append(
                EligibilityRuleOutcome(
                    rule="domicile_required",
                    passed=None,
                    message="Maharashtra domicile confirmation needed.",
                )
            )
        else:
            checks.append(
                EligibilityRuleOutcome(
                    rule="domicile_required",
                    passed=bool(dom),
                    message=(
                        "Maharashtra domicile indicated."
                        if dom
                        else "Scheme requires Maharashtra domicile."
                    ),
                )
            )

    # 3. Age bounds
    min_age = rules.get("min_age")
    max_age = rules.get("max_age")
    if min_age is not None or max_age is not None:
        age = attributes.get("age")
        if age is None:
            missing_fields.append("age")
            checks.append(
                EligibilityRuleOutcome(
                    rule="age",
                    passed=None,
                    message="Age is needed to verify age criteria.",
                )
            )
        else:
            ok_min = min_age is None or age >= min_age
            ok_max = max_age is None or age <= max_age
            ok = ok_min and ok_max
            checks.append(
                EligibilityRuleOutcome(
                    rule="age",
                    passed=ok,
                    message=(
                        f"Age {age} falls within required range."
                        if ok
                        else (
                            f"Age {age} is outside allowed range "
                            f"({min_age or 0}-{max_age or '∞'})."
                        )
                    ),
                )
            )

    # 4. Gender
    allowed_genders = [g.lower() for g in rules.get("genders", []) if g]
    if allowed_genders and len(allowed_genders) < 3:
        gender = (attributes.get("gender") or "").lower()
        if not gender:
            missing_fields.append("gender")
            checks.append(
                EligibilityRuleOutcome(
                    rule="gender",
                    passed=None,
                    message=f"Gender needed (eligible: {', '.join(allowed_genders)}).",
                )
            )
        else:
            ok = gender in allowed_genders
            checks.append(
                EligibilityRuleOutcome(
                    rule="gender",
                    passed=ok,
                    message=(
                        "Gender criteria matched."
                        if ok
                        else f"Scheme is designated for {', '.join(allowed_genders)}."
                    ),
                )
            )

    # 5. Category
    allowed_cats = [c.upper() for c in rules.get("categories", []) if c]
    if allowed_cats and len(allowed_cats) < 7:
        cat = (attributes.get("category") or "").upper()
        if not cat:
            missing_fields.append("category")
            checks.append(
                EligibilityRuleOutcome(
                    rule="category",
                    passed=None,
                    message=f"Category needed (eligible: {', '.join(allowed_cats)}).",
                )
            )
        else:
            ok = cat in allowed_cats
            checks.append(
                EligibilityRuleOutcome(
                    rule="category",
                    passed=ok,
                    message=(
                        f"Category '{cat}' matches scheme criteria."
                        if ok
                        else f"Category '{cat}' is not in {', '.join(allowed_cats)}."
                    ),
                )
            )

    # 6. Annual Family Income Ceiling
    max_income = rules.get("max_annual_income")
    if max_income is not None:
        income = attributes.get("annual_family_income")
        if income is None:
            missing_fields.append("annual_family_income")
            checks.append(
                EligibilityRuleOutcome(
                    rule="annual_family_income",
                    passed=None,
                    message=f"Annual family income needed (limit: Rs. {max_income:,}).",
                )
            )
        else:
            ok = income <= max_income
            checks.append(
                EligibilityRuleOutcome(
                    rule="annual_family_income",
                    passed=ok,
                    message=(
                        f"Income Rs. {income:,} is within limit of Rs. {max_income:,}."
                        if ok
                        else f"Income Rs. {income:,} exceeds limit of Rs. {max_income:,}."
                    ),
                )
            )

    # 7. Education Level
    allowed_edu = [e.lower() for e in rules.get("education_levels", []) if e]
    if allowed_edu:
        edu = (attributes.get("education_level") or "").lower()
        if not edu:
            missing_fields.append("education_level")
            checks.append(
                EligibilityRuleOutcome(
                    rule="education_level",
                    passed=None,
                    message="Education level needed to verify eligibility.",
                )
            )
        else:
            ok = edu in allowed_edu
            checks.append(
                EligibilityRuleOutcome(
                    rule="education_level",
                    passed=ok,
                    message=(
                        f"Education level '{edu}' matches scheme."
                        if ok
                        else f"Education level '{edu}' not in {', '.join(allowed_edu)}."
                    ),
                )
            )

    # 8. Farmer & Landholding
    if rules.get("farmer_only"):
        is_farmer = attributes.get("is_farmer")
        if is_farmer is None:
            missing_fields.append("is_farmer")
            checks.append(
                EligibilityRuleOutcome(
                    rule="farmer_only",
                    passed=None,
                    message="Confirm farmer status to check agricultural scheme eligibility.",
                )
            )
        else:
            checks.append(
                EligibilityRuleOutcome(
                    rule="farmer_only",
                    passed=bool(is_farmer),
                    message=(
                        "Farmer household status matched."
                        if is_farmer
                        else "Scheme is restricted to farmer households."
                    ),
                )
            )

    max_land = rules.get("max_land_acres")
    if max_land is not None:
        land = attributes.get("land_holding_acres")
        if land is not None:
            ok = land <= max_land
            checks.append(
                EligibilityRuleOutcome(
                    rule="land_holding_acres",
                    passed=ok,
                    message=(
                        f"Landholding ({land} acres) is within {max_land} acres limit."
                        if ok
                        else f"Landholding ({land} acres) exceeds {max_land} acres limit."
                    ),
                )
            )

    evaluated = [c for c in checks if c.passed is not None]
    failed = [c for c in evaluated if c.passed is False]
    passed = [c for c in evaluated if c.passed is True]

    if not checks:
        match_score = 100
    else:
        match_score = round((len(passed) / len(checks)) * 100)

    preliminary_eligible = len(failed) == 0 and len(missing_fields) == 0
    return EligibilityCheckResponse(
        scheme_id=str(scheme_doc["_id"]),
        preliminary_eligible=preliminary_eligible,
        match_score=match_score,
        checks=checks,
        missing_fields=missing_fields,
    )
