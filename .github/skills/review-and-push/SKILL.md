---
name: review-and-push
description: Review the current branch and committed changes, then request explicit confirmation before pushing.
---

# Review and Push

Use this skill to review the current branch before pushing. Invoking the skill
starts a review; it does not by itself approve a push.

## Workflow

1. Inspect the current branch, working tree, configured remotes, and upstream.
   Report staged, unstaged, and untracked changes separately: a push transfers
   commits, not uncommitted changes. Never stage, commit, or alter those changes
   as part of this skill.
2. Identify the intended remote and target branch. If the choice is unclear,
   ask the user. Refresh that remote's tracking references with
   `git fetch --no-tags <remote>` and check whether the target branch exists and whether
   histories have diverged. If they have diverged, stop and explain; never force
   push or rewrite history as part of this skill.
3. Review all commits reachable from the current branch that are not known to
   be on the chosen remote, not just the latest commit or net file diff. Review
   their changed paths and relevant content, including files added and later
   deleted. For an existing target, also check commits ahead of its remote
   branch. Flag credentials, `.env` files, database files, private information,
   large or generated files, and unexpected changes without exposing values.
   If a possible secret or sensitive data is present, stop and explain; do not
   push it. Flag database files for explicit user approval before any push.
   Do not claim a scan guarantees that no sensitive data exists.
4. Present the branch, remote and target, commits to be transferred, key files,
   uncommitted changes that will remain local, risks, and any available test
   results. For a new branch, explain that it includes its ancestor commits
   not already on the remote. Do not infer the base branch of a future PR.
5. Ask for explicit confirmation **after presenting the review**, then wait for
   the response. If declined, cancelled, or unanswered, stop without pushing.
   If the branch, target, or commits change after approval, repeat the review
   and obtain new confirmation.
6. Only after approval, push the reviewed branch to the reviewed target. For a
   new branch, set upstream tracking; for an existing branch, use a normal
   non-force push. Report the result and any remaining local changes.
7. After a successful push, suggest a PR title and description based on the
   reviewed commits. Summarize the changes and include verified test results
   or note that tests were not run. Do not create a PR or infer its base branch.
