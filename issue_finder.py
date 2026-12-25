#!/usr/bin/env python3
"""List unassigned open GitHub issues in a public repository."""

import argparse
import datetime as dt
import json
import sys
import urllib.error
import urllib.parse
import urllib.request


API_ROOT = "https://api.github.com"
USER_AGENT = "issue-finder/1.0"


class GitHubAPIError(Exception):
    """A GitHub API request could not be completed."""


def parse_repo(value):
    """Validate and return an owner/name repository value."""
    parts = value.split("/")
    if len(parts) != 2 or not all(parts):
        raise argparse.ArgumentTypeError("repository must be in owner/name format")
    return value


def rate_limit_message(headers):
    """Produce a helpful message using GitHub's rate-limit headers when present."""
    reset = headers.get("X-RateLimit-Reset")
    if reset:
        try:
            when = dt.datetime.fromtimestamp(int(reset), tz=dt.timezone.utc)
            return "GitHub API rate limit reached. Try again after {}.".format(
                when.strftime("%Y-%m-%d %H:%M UTC")
            )
        except (TypeError, ValueError, OverflowError):
            pass
    return "GitHub API rate limit reached. Try again later."


def fetch_issues(repo, label=None):
    """Fetch all open issues, filtering out pull requests and assigned issues."""
    issues = []
    page = 1
    while True:
        params = {"state": "open", "per_page": "100", "page": str(page)}
        if label:
            params["labels"] = label
        url = "{}/repos/{}/issues?{}".format(
            API_ROOT, urllib.parse.quote(repo, safe="/"), urllib.parse.urlencode(params)
        )
        request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                batch = json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                raise GitHubAPIError("Repository '{}' was not found. Check owner/name and that it is public.".format(repo))
            if error.code == 429 or error.headers.get("X-RateLimit-Remaining") == "0":
                raise GitHubAPIError(rate_limit_message(error.headers))
            try:
                detail = json.load(error).get("message", "")
            except (json.JSONDecodeError, UnicodeDecodeError):
                detail = ""
            suffix = ": " + detail if detail else ""
            raise GitHubAPIError("GitHub API returned HTTP {}{}".format(error.code, suffix))
        except urllib.error.URLError as error:
            raise GitHubAPIError("Could not reach GitHub: {}".format(error.reason))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise GitHubAPIError("GitHub returned an unreadable response: {}".format(error))

        # The issues endpoint includes pull requests, distinguished by this key.
        issues.extend(item for item in batch if "pull_request" not in item and not item.get("assignees"))
        if len(batch) < 100:
            return issues
        page += 1


def print_issues(issues, repo, label):
    if not issues:
        qualifier = " with label '{}'".format(label) if label else ""
        print("No unassigned open issues found in {}{}.".format(repo, qualifier))
        return

    print("Unassigned open issues in {}:".format(repo))
    for issue in issues:
        labels = ", ".join(item["name"] for item in issue.get("labels", []) if "name" in item) or "none"
        print("#{}: {}\n  Labels: {}\n  {}".format(issue["number"], issue["title"], labels, issue["html_url"]))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="List open GitHub issues that have no assignees (pull requests are excluded)."
    )
    parser.add_argument("repo", type=parse_repo, help="public GitHub repository in owner/name format")
    parser.add_argument("label", nargs="?", help="optional label to filter by")
    args = parser.parse_args(argv)

    try:
        issues = fetch_issues(args.repo, args.label)
    except GitHubAPIError as error:
        print("Error: {}".format(error), file=sys.stderr)
        return 1
    print_issues(issues, args.repo, args.label)
    return 0


if __name__ == "__main__":
    sys.exit(main())
