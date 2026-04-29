"""Code Archaeologist — Automated Code Archaeology & Documentation Generation Agent."""

__version__ = "1.0.0"
__author__ = "Code Archaeologist Team"

from archaeologist.git_analyzer import GitAnalyzer
from archaeologist.code_analyzer import CodeAnalyzer
from archaeologist.doc_generator import DocGenerator
from archaeologist.config import Config

__all__ = ["GitAnalyzer", "CodeAnalyzer", "DocGenerator", "Config"]
