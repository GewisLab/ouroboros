import os

nav_markdown = """# API Reference

This page is automatically generated.

## Core Modules

"""

en_path = "docs/en/api"
os.makedirs(en_path, exist_ok=True)

with open(f"{en_path}/reference.md", "w") as f:
    f.write(nav_markdown)

print("Generated API reference stubs")