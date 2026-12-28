"""Query classification for Maharashtra & Central civic domains."""

from app.modules.rag.ingestion import detect_language
from app.schemas.scheme import SchemeDomain

_SCHOLARSHIP_KW = {
    "scholarship", "mahadbt", "nsp", "tuition", "stipend", "post-matric", "pre-matric",
    "student", "merit", "शिष्यवृत्ती", "विद्यार्थी",
}
_AGRI_KW = {
    "farmer", "agriculture", "subsidy", "irrigation", "drip", "sprinkler", "crop",
    "pm-kisan", "pmkisan", "pmfby", "krishi", "namo shetkari", "7/12",
    "शेतकरी", "कृषी", "अनुदान", "ठिबक", "सिंचन", "पीक",
}
_NOTIFICATION_KW = {"notification", "circular", "gr", "deadline", "last date", "जीआर", "अंतिम तारीख"}
_CENTRAL_KW = {
    "central",
    "india",
    "national",
    "nsp",
    "pm-kisan",
    "pmkisan",
    "pmfby",
    "pmay",
    "pmjay",
}


def classify_search_query(
    query: str,
    explicit_domain: SchemeDomain | None = None,
) -> tuple[SchemeDomain, str, str]:
    """Return (domain, intent, detected_language)."""
    lower = query.lower()
    lang = detect_language(query)

    if explicit_domain:
        domain: SchemeDomain = explicit_domain
    elif any(k in lower for k in _SCHOLARSHIP_KW):
        domain = "scholarship"
    elif any(k in lower for k in _AGRI_KW):
        domain = "agriculture"
    else:
        domain = "welfare"

    if any(k in lower for k in _NOTIFICATION_KW):
        intent = "official_notification"
    elif domain == "scholarship":
        intent = "scholarship_central" if any(k in lower for k in _CENTRAL_KW) else "scholarship_mh"
    elif domain == "agriculture":
        intent = (
            "farmer_subsidy"
            if ("subsidy" in lower or "अनुदान" in lower)
            else "agriculture_scheme"
        )
    else:
        intent = "citizen_welfare"

    return domain, intent, lang
