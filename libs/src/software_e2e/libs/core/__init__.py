# The top-level namespace package every workspace member ships a subpackage of.
# Derived from this module's name, so the project name is never hard-coded.
NAMESPACE = __name__.partition(".")[0]
