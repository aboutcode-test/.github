#
# Copyright (c) nexB Inc. and others. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
# See http://www.apache.org/licenses/LICENSE-2.0 for the license text.
# See https://aboutcode.org for more information about nexB OSS projects.
#

"""Warn and close stale pull requests across aboutcode-org.

A PR is warned (14 days before closure) and then closed only when:
- Open PR in a non-archived aboutcode-org repository
- Does not have the `keep-open` label
- Has a CHANGES_REQUESTED review past the warning/closure cutoff
- Has no commits pushed after that review (last_commit_date <= last_review_date)
"""

import os
from datetime import date, datetime, timedelta, timezone
from github import Auth, Github
from github.Issue import Issue
from github.PullRequest import PullRequest

ORG = "aboutcode-test"
CUTOFF_DAYS = -1
WARN_BEFORE_DAYS = 0
EXEMPT_LABEL = "keep-open"
WARNING_MARKER = "<!-- stale-pr-warning -->"
WARNING_MESSAGE = (
    f"{WARNING_MARKER}\n"
    f"This PR has had no new commits for {CUTOFF_DAYS - WARN_BEFORE_DAYS} days following requested changes. "
    f"It will be auto-closed in {WARN_BEFORE_DAYS} days unless updates are pushed. "
)
CLOSE_MESSAGE = (
    f"Auto-closing this PR after {CUTOFF_DAYS} days of inactivity following requested changes. "
    "Kindly feel free to push updates and reopen anytime."
)


def get_latest_review_date(pull_request: PullRequest) -> date | None:
    """Return the latest CHANGES_REQUESTED date if no commits were pushed after it."""
    last_commit = list(pull_request.get_commits())[-1]
    last_commit_date = last_commit.commit.committer.date.date()

    last_review_date = max(
        (
            review.submitted_at.date()
            for review in pull_request.get_reviews()
            if review.state == "CHANGES_REQUESTED"
        ),
        default=None,
    )
    if last_review_date and last_commit_date <= last_review_date:
        return last_review_date


def get_warning_date(issue: Issue, last_review_date: date) -> date | None:
    """Return the date the warning comment was posted on or after last_review_date."""
    for comment in issue.get_comments():
        if WARNING_MARKER in comment.body and comment.created_at.date() >= last_review_date:
            return comment.created_at.date()


def main():
    today: date = datetime.now(timezone.utc).date()
    warning_cutoff: date = today - timedelta(days=CUTOFF_DAYS - WARN_BEFORE_DAYS)
    close_cutoff: date = today - timedelta(days=CUTOFF_DAYS)
    query = (
        f"org:{ORG} archived:false is:pr is:open "
        f"review:changes-requested -label:{EXEMPT_LABEL} created:<{warning_cutoff}"
    )
    
    github_client = Github(auth=Auth.Token(os.environ["GITHUB_TOKEN"]))

    for issue in github_client.search_issues(query):
        pull_request = issue.as_pull_request() # Issue -> PullRequest
        review_date = get_latest_review_date(pull_request)
        if review_date is None or review_date >= warning_cutoff:
            continue

        warned_on = get_warning_date(issue, review_date)
        if warned_on is None:
            issue.create_comment(WARNING_MESSAGE)
            print(f"Warned: {issue.html_url}")
        elif review_date < close_cutoff and warned_on <= today - timedelta(days=WARN_BEFORE_DAYS):
            issue.create_comment(CLOSE_MESSAGE)
            issue.edit(state="closed")
            print(f"Closed: {issue.html_url}")


if __name__ == "__main__":
    main()
