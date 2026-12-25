# Issue Finder

`issue_finder.py` lists open issues in a public GitHub repository that have no assignee. Pull requests are excluded. It uses only Python's standard library and GitHub's public API, so no token or extra package is required.

## Windows use

Open PowerShell in this folder and run:

```powershell
py .\issue_finder.py octocat/Hello-World
```

Optionally filter by one GitHub label (quote labels containing spaces):

```powershell
py .\issue_finder.py owner/repository "good first issue"
```

The output shows each issue's number, title, labels, and web link.

## Messages

- An invalid `owner/name` value is rejected before contacting GitHub.
- A missing or private repository is reported clearly.
- If there are no matching unassigned open issues, the tool says so.
- If GitHub's unauthenticated API rate limit is reached, the tool reports when it can be retried when GitHub provides that time.
