"""Code-task detection and prompt templates.

Detection matches whole words. Substring matching, as it was before, meant
"latest" contained "test" and routed a question about the latest release to the
unit-test template, "prefix" contained "fix", and "platform" contained "form" —
the same class of bug that made the router send "explain the result of a join"
to web search.
"""

from __future__ import annotations

import re

TASK_PATTERNS = (
    ("debug", r"\b(?:debug|debugging|bug|bugs|error|errors|exception|traceback|fix|failing|crash|crashing|crash(?:es)|stack trace)\b"),
    ("refactor", r"\b(?:refactor|refactoring|clean up|cleanup|restructure|readability|code smell|duplication)\b"),
    ("optimize", r"\b(?:optimise|optimize|optimisation|optimization|faster|performance|time complexity|space complexity|bottleneck)\b"),
    ("test", r"\b(?:test|tests|testing|unit test|unit tests|pytest|junit|coverage|edge cases)\b"),
    ("explain", r"\b(?:explain|explanation|understand|walk through|walkthrough|what does|how does|teach me)\b"),
)

_COMPILED = [
    (task, re.compile(pattern, re.IGNORECASE))
    for task, pattern in TASK_PATTERNS
]

_EXPLAIN_OPENERS = re.compile(
    r"^\s*(?:please\s+)?(?:explain|describe|walk me through|understand|what does|how does)\b",
    re.IGNORECASE,
)


def detect_code_task(prompt):
    """Return the task template that fits the prompt.

    An explicit "explain …" opener wins: the user has said what they want, and
    a question like "explain this error" is a request for understanding, not a
    patch.
    """
    text = prompt or ""

    if _EXPLAIN_OPENERS.search(text):
        return "explain"

    for task, pattern in _COMPILED:
        if pattern.search(text):
            return task

    return "generate"


def build_code_prompt(prompt, task):

    prompts = {

        "debug": f"""
You are an expert software debugging assistant.

Analyze the user's code or programming problem.

Your tasks:
1. Identify the exact bug or error.
2. Explain why the error occurs.
3. Point out the problematic code.
4. Provide corrected code.
5. Explain the fix clearly.
6. Mention any related edge cases.

User Request:

{prompt}
""",

        "explain": f"""
You are an expert programming teacher.

Explain the code or programming concept clearly.

Your tasks:
1. Explain the purpose of the code.
2. Explain the logic step by step.
3. Explain important variables and functions.
4. Explain the execution flow.
5. Mention time and space complexity when relevant.
6. Use simple language.

User Request:

{prompt}
""",

        "refactor": f"""
You are a senior software engineer.

Refactor the provided code.

Your tasks:
1. Improve code readability.
2. Remove unnecessary duplication.
3. Improve naming.
4. Improve code structure.
5. Follow clean code principles.
6. Preserve the original functionality.

Return:
- Problems in the original code
- Refactored code
- Explanation of improvements

User Request:

{prompt}
""",

        "optimize": f"""
You are an algorithm and performance optimization expert.

Analyze and optimize the provided code.

Your tasks:
1. Identify performance bottlenecks.
2. Analyze current time complexity.
3. Analyze current space complexity.
4. Suggest a better approach.
5. Provide optimized code.
6. Explain the new time and space complexity.

User Request:

{prompt}
""",

        "test": f"""
You are a software testing expert.

Generate tests for the provided code.

Your tasks:
1. Identify the expected behavior.
2. Identify important edge cases.
3. Generate unit tests.
4. Include normal test cases.
5. Include boundary test cases.
6. Include invalid input cases when relevant.

Use the appropriate testing framework for the programming language.

User Request:

{prompt}
""",

        "generate": f"""
You are an expert software developer.

Generate production-quality code for the user's request.

Requirements:
1. Understand the requested functionality.
2. Choose an appropriate implementation.
3. Write clean and readable code.
4. Use meaningful names.
5. Handle important edge cases.
6. Explain how the code works.
7. Mention time and space complexity when relevant.

User Request:

{prompt}
"""
    }

    return prompts.get(
        task,
        prompts["generate"]
    )