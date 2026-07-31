import os
import zipfile
import tempfile


def extract_project(uploaded_zip):

    temp_dir = tempfile.mkdtemp()

    uploaded_zip.seek(0)

    zip_path = os.path.join(
        temp_dir,
        uploaded_zip.name
    )

    with open(zip_path, "wb") as f:

        f.write(uploaded_zip.read())

    extract_path = os.path.join(
        temp_dir,
        "project"
    )

    with zipfile.ZipFile(
        zip_path,
        "r"
    ) as zip_ref:

        zip_ref.extractall(
            extract_path
        )

    return extract_path
IGNORE_FOLDERS = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    ".idea",
    ".vscode"
}
SOURCE_EXTENSIONS = {
    ".py",
    ".java",
    ".js",
    ".ts",
    ".c",
    ".cpp",
    ".h",
    ".hpp",
    ".html",
    ".css",
    ".sql",
    ".json",
    ".md",
    ".txt"
}
def build_project_tree(project_path):

    tree = []

    for root, dirs, files in os.walk(project_path):

        dirs[:] = [
            d
            for d in dirs
            if d not in IGNORE_FOLDERS
        ]

        level = root.replace(
            project_path,
            ""
        ).count(os.sep)

        indent = "    " * level

        folder = os.path.basename(root)

        tree.append(
            f"{indent}{folder}/"
        )

        sub_indent = "    " * (level + 1)

        for file in sorted(files):

            tree.append(
                f"{sub_indent}{file}"
            )

    return "\n".join(tree)
def read_project_files(project_path):

    project_content = []

    for root, dirs, files in os.walk(project_path):

        dirs[:] = [
            d
            for d in dirs
            if d not in IGNORE_FOLDERS
        ]

        for file in sorted(files):

            extension = os.path.splitext(file)[1].lower()

            if extension not in SOURCE_EXTENSIONS:
                continue

            file_path = os.path.join(
                root,
                file
            )

            try:

                with open(
                    file_path,
                    "r",
                    encoding="utf-8"
                ) as f:

                    content = f.read()

            except UnicodeDecodeError:

                try:

                    with open(
                        file_path,
                        "r",
                        encoding="latin-1"
                    ) as f:

                        content = f.read()

                except:

                    continue

            except:

                continue

            relative_path = os.path.relpath(
                file_path,
                project_path
            )

            project_content.append(
                f"""
==========================
FILE:
{relative_path}
==========================

{content}

"""
            )

    return "\n".join(project_content)
def build_project_review_prompt(
    project_tree,
    project_files,
    user_prompt
):

    return f"""
You are a Senior Software Engineer performing a professional code review.

PROJECT STRUCTURE

{project_tree}


PROJECT FILES

{project_files}


USER REQUEST

{user_prompt}


Review the project and provide:

1. Overall project summary.

2. Strengths.

3. Code smells.

4. Bugs.

5. Possible runtime errors.

6. Security issues.

7. Performance improvements.

8. Folder organization improvements.

9. Missing best practices.

10. Overall project score out of 10.

Be specific.
"""