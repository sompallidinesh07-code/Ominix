def detect_code_task(prompt):

    prompt = prompt.lower()

    if any(word in prompt for word in [
        "debug",
        "bug",
        "error",
        "fix",
        "exception"
    ]):
        return "debug"

    if any(word in prompt for word in [
        "explain",
        "understand",
        "what does"
    ]):
        return "explain"

    if any(word in prompt for word in [
        "refactor",
        "clean code",
        "improve code"
    ]):
        return "refactor"

    if any(word in prompt for word in [
        "optimize",
        "faster",
        "time complexity",
        "performance"
    ]):
        return "optimize"

    if any(word in prompt for word in [
        "test",
        "unit test",
        "pytest",
        "junit"
    ]):
        return "test"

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