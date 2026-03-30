#!/usr/bin/env python3
"""setup.py for plane-cli"""

from setuptools import setup, find_namespace_packages

setup(
    name="plane-cli",
    version="1.0.0",
    author="MareAnalytica",
    description="CLI for Plane project management via MCP server. Manage projects, work items, cycles, modules, labels, and states from the terminal.",
    long_description="plane-cli: Project management CLI via Plane MCP server.",
    long_description_content_type="text/plain",
    url="https://github.com/MareAnalytica/plane-cli",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    python_requires=">=3.10",
    install_requires=[
        "click>=8.0.0",
        "prompt-toolkit>=3.0.0",
        "mcp>=0.1.0",
    ],
    entry_points={
        "console_scripts": [
            "plane-cli=cli_anything.plane.plane_cli:main",
        ],
    },
    package_data={
        "cli_anything.plane": ["skills/*.md"],
    },
    include_package_data=True,
    zip_safe=False,
)
