#
# Copyright (c) nexB Inc. and others. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://aboutcode.org for more information about nexB OSS projects.
#

"""Greet first-time contributors on their first issue or pull request in a repository."""

import json
import os
from github import Auth, Github


def build_message(server_url: str, repo_name: str, is_issue: bool) -> str:
    """Build the welcome comment linking to contributing, community, and security pages."""
    links = (
        f"- Contributing: {server_url}/{repo_name}/contribute\n"
        f"- Community & Code of Conduct: {server_url}/{repo_name}/community\n"
        f"- Security Policy: {server_url}/{repo_name}/security/policy"
    )
    if is_issue:
        return (
            "Welcome to AboutCode! Thanks for opening your first issue.\n"
            f"Please review our guidelines before getting started:\n{links}"
        )
    return (
        "Welcome to AboutCode! Thanks for your first pull request.\n"
        f"Please make sure your PR follows our guidelines:\n{links}"
    )


def main() -> None:
    """Post a welcome comment if the sender has no prior issues or PRs in the repository."""
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as file:
        event = json.load(file)

    sender = event["sender"]["login"]
    item = event.get("issue") or event["pull_request"]
    repo_name = os.environ["GITHUB_REPOSITORY"]

    github_client = Github(auth=Auth.Token(os.environ["GITHUB_TOKEN"]))
    repo = github_client.get_repo(repo_name)

    # get_issues returns both issues and PRs; >1 means the user already contributed here before
    prior_items = list(repo.get_issues(creator=sender, state="all")[:2])
    if len(prior_items) > 1:
        return

    is_issue = os.environ["GITHUB_EVENT_NAME"] == "issues"
    message = build_message(os.environ["GITHUB_SERVER_URL"], repo_name, is_issue)
    repo.get_issue(item["number"]).create_comment(message)


if __name__ == "__main__":
    main()
