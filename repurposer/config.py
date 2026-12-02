import os

OPENTARGETS_URL = os.getenv("OPENTARGETS_URL", "https://api.platform.opentargets.org/api/v4/graphql")
NCBI_EUTILS_URL = os.getenv("NCBI_EUTILS_URL", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils")
NCBI_API_KEY = os.getenv("NCBI_API_KEY", "")
NCBI_EMAIL = os.getenv("NCBI_EMAIL", "")
TARGETS_TO_SCAN = int(os.getenv("TARGETS_TO_SCAN", "40"))
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "3600"))
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "30"))
