from setuptools import setup, find_packages

setup(
    name="code-archaeologist",
    version="1.0.0",
    description="Automated Code Archaeology & Documentation Generation Agent",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="Code Archaeologist Team",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "gitpython>=3.1.0",
        "click>=8.0.0",
        "jinja2>=3.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
        ],
        "graph": [
            "graphviz>=0.20.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "archaeologist=archaeologist.cli:main",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Documentation",
        "Topic :: Software Development :: Version Control :: Git",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
    ],
)
