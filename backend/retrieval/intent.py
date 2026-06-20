"""
Intent detection — classifies user questions into intents and detects
out-of-scope questions that aren't related to the indexed repository.
"""

import re
import logging
from typing import Tuple

logger = logging.getLogger(__name__)


# ─── Intent definitions ───────────────────────────────────────────

INTENTS = {
    "project_overview": [
        r"what does this (project|repo|repository|app|application) do",
        r"explain (this|the) (project|repo|repository)",
        r"what is (this|the) (project|repo|repository)",
        r"purpose of (this|the) (project|repo|repository)",
        r"describe (this|the) (project|repo|repository)",
        r"what('s| is) this (about|for)",
        r"project (overview|summary|description)",
        r"overview",
        r"what technologies",
        r"what (tech )?stack",
        r"what frameworks",
        r"what libraries",
        r"technologies used",
        r"tech stack",
    ],
    "folder_structure": [
        r"folder structure",
        r"directory structure",
        r"project (structure|organization|layout)",
        r"file (structure|organization|layout|hierarchy)",
        r"how is (this|the) (project|repo|code) (organized|structured)",
        r"describe the (folders|directories)",
        r"explain the (folders|directories|structure)",
    ],
    "architecture": [
        r"architecture",
        r"system design",
        r"how does the system work",
        r"how is (it|this) (designed|architected|built)",
        r"high[- ]level (design|overview)",
        r"design pattern",
        r"(explain|describe) the (flow|pipeline|workflow)",
        r"request flow",
        r"data flow",
        r"how does the (app|application) work",
        r"entry point",
        r"main file",
    ],
    "api_endpoints": [
        r"(api|rest) (endpoint|route|url)",
        r"what (endpoints|routes|apis) (exist|are there|does)",
        r"(explain|describe|list) (the )?(endpoint|route|api)",
        r"http (method|request)",
        r"(get|post|put|delete|patch) (route|endpoint|request)",
    ],
    "database": [
        r"database",
        r"data (storage|store|model|schema)",
        r"(db|sql|mongo|postgres|mysql|sqlite|redis)",
        r"(orm|schema|migration|model) (definition|config)",
        r"how is data (stored|persisted|saved)",
        r"(explain|describe) (the )?(data|storage) (layer|model)",
    ],
    "implementation": [],  # default fallback — specific code questions
}

# Files to prioritize per intent
INTENT_PRIORITY_FILES = {
    "project_overview": [
        "readme.md", "readme", "package.json", "requirements.txt",
        "setup.py", "pyproject.toml", "cargo.toml", "go.mod",
        ".env.example", "dockerfile", "docker-compose.yml",
        "index.html", "app.jsx", "app.tsx", "app.js", "app.py",
        "main.py", "main.js", "main.ts", "index.js", "index.ts",
    ],
    "folder_structure": [
        "readme.md", "readme",
    ],
    "architecture": [
        "readme.md", "main.py", "app.py", "index.js", "index.ts",
        "app.js", "app.ts", "app.jsx", "app.tsx", "server.js",
        "server.ts", "main.js", "main.ts", "routes.py", "urls.py",
        "router.js", "router.ts", "package.json", "requirements.txt",
    ],
    "api_endpoints": [
        "routes.py", "urls.py", "router.js", "router.ts", "router.jsx",
        "app.py", "main.py", "server.js", "server.ts", "index.js",
        "api.py", "api.js", "api.ts", "controller.py", "controllers.py",
    ],
    "database": [
        "models.py", "model.py", "schema.py", "schemas.py",
        "database.py", "db.py", "migration", "prisma.schema",
        "models.js", "models.ts", "schema.js", "schema.ts",
    ],
    "implementation": [],
}

# Noise files to deprioritize for high-level questions
NOISE_PATTERNS = [
    "sample", "dummy", "mock", "seed", "fixture", "test_data",
    "example_data", "assets.js", "assets.ts",
]

# ─── Out-of-scope detection ───────────────────────────────────────

OUT_OF_SCOPE_PATTERNS = [
    r"weather",
    r"(who|what|when|where) (won|is|was|are|were) .*(world cup|olympics|president|capital|country)",
    r"capital of",
    r"newton'?s law",
    r"(explain|what is) (gravity|relativity|photosynthesis|evolution|democracy)",
    r"(recipe|cook|bake|ingredients)",
    r"(movie|film|song|music|album) (recommend|suggest)",
    r"(translate|translation)",
    r"(stock|crypto|bitcoin|share) (price|market)",
    r"tell me a joke",
    r"write (me )?(a |an )?(poem|story|essay|letter|email)",
    r"(math|calculus|algebra|geometry) (problem|equation)",
    r"(who|what) (invented|discovered|created) ",
    r"(history|geography|science|physics|chemistry|biology) (of|about)",
]

OUT_OF_SCOPE_RESPONSE = {
    "answer": "This question is not related to the indexed repository. "
              "Please ask a question about the repository's code, architecture, "
              "files, APIs, or implementation.",
    "code_snippet": None,
    "sources": [],
    "confidence": 0.0,
}


def detect_intent(question: str) -> str:
    """
    Classify a question into one of the supported intents.
    Returns the intent string.
    """
    q_lower = question.lower().strip()

    for intent, patterns in INTENTS.items():
        if intent == "implementation":
            continue  # fallback, checked last
        for pattern in patterns:
            if re.search(pattern, q_lower):
                logger.info(f"[Intent] Detected intent: {intent}")
                return intent

    logger.info("[Intent] Detected intent: implementation (default)")
    return "implementation"


def is_out_of_scope(question: str) -> bool:
    """
    Check if a question is clearly unrelated to any codebase.
    Returns True if the question should be rejected.
    """
    q_lower = question.lower().strip()

    for pattern in OUT_OF_SCOPE_PATTERNS:
        if re.search(pattern, q_lower):
            logger.info(f"[Intent] Out-of-scope question detected: '{question}'")
            return True

    return False


def get_priority_files(intent: str) -> list:
    """Return the list of priority file basenames for an intent."""
    return INTENT_PRIORITY_FILES.get(intent, [])


def is_noise_file(file_path: str) -> bool:
    """Check if a file path matches common noise patterns."""
    path_lower = file_path.lower()
    return any(noise in path_lower for noise in NOISE_PATTERNS)


def should_include_code_snippet(intent: str) -> bool:
    """Determine if code_snippet should be included based on intent."""
    return intent in ("implementation", "api_endpoints", "database")
