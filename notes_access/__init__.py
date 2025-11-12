"""
Package initializer for the notes_access package.

This exposes the NotesAccess class so imports like
    
    from notes_access import NotesAccess

work correctly both during development and when the project is bundled
by Pyinstaller (which may place the module at the top level during run).
"""

from .notes_access import NotesAccess

__all__ = ["NotesAccess"]