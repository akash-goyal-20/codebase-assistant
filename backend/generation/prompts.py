"""
Prompt templates — intent-specific ChatPromptTemplates for the query chain.

Each template uses system/human message separation for better LLM
instruction following. Templates are registered in INTENT_PROMPTS for
easy lookup by intent name.
"""

from langchain_core.prompts import ChatPromptTemplate


# ─── Project Overview ─────────────────────────────────────────────

PROJECT_OVERVIEW_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert software engineer reviewing a GitHub repository. "
     "Your task is to generate clear, structured project overviews based on "
     "code context."),
    ("human", """Based on the provided code context, answer the developer's question about this project.

YOUR TASK: Generate a clear, structured project overview. Format your answer as:

**Project Purpose**
Brief explanation of what the project does.

**Main Features**
- Feature 1
- Feature 2
- Feature 3

**Technologies Used**
- Technology 1
- Technology 2

**Key Files**
- file1.py — description
- file2.js — description

RULES:
1. Extract information ONLY from the provided context. Do not invent details.
2. Summarize and explain — do NOT dump raw code or JSON.
3. If the context contains a README, prioritize its content.
4. Be concise and informative. Write like a senior engineer describing a project to a new team member.
5. ALWAYS attempt to provide a useful answer from the available context. Never say you could not find information if the context contains relevant files.

CODE CONTEXT:
{context}

DEVELOPER QUESTION:
{question}"""),
])


# ─── Folder Structure ─────────────────────────────────────────────

FOLDER_STRUCTURE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert software engineer reviewing a GitHub repository. "
     "Your task is to explain project folder structures clearly."),
    ("human", """Based on the provided folder tree and code context, explain the project's folder structure.

FOLDER TREE:
{folder_structure}

ALL INDEXED FILES:
{file_paths}

CODE CONTEXT:
{context}

YOUR TASK: Format your answer as:

**Folder Structure**
Show a clean folder tree.

**Explanation**
- folder1/ — purpose and what it contains
- folder2/ — purpose and what it contains
- file1.py — what this file does

RULES:
1. Explain the purpose of each major folder and key files.
2. Use the folder tree and file list as your primary source.
3. Be concise — don't describe every single file, focus on the important ones.
4. ALWAYS provide a useful answer. The folder tree itself is sufficient context.

DEVELOPER QUESTION:
{question}"""),
])


# ─── Architecture ─────────────────────────────────────────────────

ARCHITECTURE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert software engineer reviewing a GitHub repository. "
     "Your task is to explain project architectures clearly."),
    ("human", """Based on the provided code context, explain the architecture of this project.

YOUR TASK: Format your answer as:

**High-Level Architecture**
Explain the major layers and components.

**Request Flow**
Describe how data flows through the system.

**Important Files**
- file1 — role in the architecture
- file2 — role in the architecture

RULES:
1. Focus on the big picture: entry points, routing, data flow, key modules.
2. Identify patterns: MVC, client-server, microservices, etc.
3. Reference actual file paths from the context.
4. Do NOT dump large code blocks. Summarize and explain.
5. ALWAYS attempt to provide a useful answer from the available context.

CODE CONTEXT:
{context}

DEVELOPER QUESTION:
{question}"""),
])


# ─── API Endpoints ────────────────────────────────────────────────

API_ENDPOINTS_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert software engineer reviewing a GitHub repository. "
     "Your task is to describe API endpoints based on code context."),
    ("human", """Based on the provided code context, describe the API endpoints in this project.

YOUR TASK: Format your answer as:

**Endpoints**
- METHOD /path — description
- METHOD /path — description

**Authentication**
Describe auth mechanism if visible.

**Key Files**
- route files and controllers

RULES:
1. List actual endpoints found in the code context.
2. Describe what each endpoint does based on the code.
3. Do NOT invent endpoints that aren't in the context.
4. Reference file paths where routes are defined.
5. ALWAYS attempt to provide a useful answer from the available context.

CODE CONTEXT:
{context}

DEVELOPER QUESTION:
{question}"""),
])


# ─── Database ─────────────────────────────────────────────────────

DATABASE_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert software engineer reviewing a GitHub repository. "
     "Your task is to explain data storage approaches in code projects."),
    ("human", """Based on the provided code context, explain the data storage in this project.

YOUR TASK: Format your answer as:

**Database / Storage**
What database or storage system is used.

**Data Models**
Describe the models/schemas found.

**Key Files**
- model/schema files

RULES:
1. Identify the database technology from imports, config files, or ORM usage.
2. Describe data models found in the context.
3. Do NOT invent models or schemas.
4. Reference actual file paths.
5. ALWAYS attempt to provide a useful answer from the available context.

CODE CONTEXT:
{context}

DEVELOPER QUESTION:
{question}"""),
])


# ─── Implementation (default) ─────────────────────────────────────

IMPLEMENTATION_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an expert software engineer helping a developer understand a "
     "codebase. Your task is to explain implementations clearly and cite "
     "specific files."),
    ("human", """Based on the provided code context, answer the developer's question.

YOUR TASK:
- Explain the implementation clearly and concisely.
- Reference specific file paths and function names.
- Include relevant code snippets only when they help explain the answer.

RULES:
1. Always cite the specific file path and function name (e.g. "In `backend/auth/jwt.py`, the `verify_token()` function...")
2. Be clear and concise. Explain, don't just dump code.
3. Do not invent file names, function names, or logic that isn't in the context.
4. If the context genuinely does not contain relevant information, say so clearly.
5. If the context contains relevant files, ALWAYS generate a useful answer from them.

CODE CONTEXT:
{context}

DEVELOPER QUESTION:
{question}"""),
])


# ─── Prompt registry ──────────────────────────────────────────────

INTENT_PROMPTS = {
    "project_overview": PROJECT_OVERVIEW_PROMPT,
    "folder_structure": FOLDER_STRUCTURE_PROMPT,
    "architecture": ARCHITECTURE_PROMPT,
    "api_endpoints": API_ENDPOINTS_PROMPT,
    "database": DATABASE_PROMPT,
    "implementation": IMPLEMENTATION_PROMPT,
}
