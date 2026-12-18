"""Framework-neutral tool implementations, looked up by the tool names used in specs."""
from .search import (
    list_registry_problems,
    search_github_issues,
    search_hacker_news,
    search_stack_exchange,
)

TOOLS = {
    f.__name__: f
    for f in (search_hacker_news, search_github_issues, search_stack_exchange, list_registry_problems)
}
