"""Package initializer for the security_access package.

This exposes the submodule `security_access` so imports like

    from security_access import security_access

work correctly both during development and when the project is bundled
by PyInstaller (which may place the module at the top level during run).
"""
from . import security_access

__all__ = ["security_access"]
