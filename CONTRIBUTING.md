# Development Workflow

This documents the actual process for making changes to this project - the
same shape most companies use, scaled down for a solo dev+reviewer.

## One-time setup: connect Jira to GitHub

1. Go to the [GitHub for Jira app](https://github.com/marketplace/jira-software-github)
   in the GitHub Marketplace, or from your Jira site: **Settings → Apps →
   Find new apps → search "GitHub"**.
2. Install it and authorize it against this repository
   (`daveyous07/saas-platform-poc`).
3. In Jira, go to **Project Settings → Features** and confirm the
   "Development" panel is enabled - this is what shows linked branches/PRs/
   commits directly on a ticket.

Once connected, nothing else needs configuring - the app watches for Jira
issue keys (e.g. `SCRUM-12`) in branch names, commit messages, and PR titles,
and links them automatically. No API tokens, no webhooks to manage by hand.

## Making a change

1. **Pick or create a Jira ticket** at
   `daveyous07-1784235246159.atlassian.net`, project **SCRUM**. Note its key
   (e.g. `SCRUM-12`).

2. **Branch off `master`**, named after the ticket:

   ```bash
   git checkout master
   git pull
   git checkout -b SCRUM-12-add-order-routes
   ```

3. **Make the change, commit normally.** Including the ticket key in at
   least one commit message or the branch name is enough for Jira to link
   it - you don't need to prefix every commit.

4. **Push and open a PR into `master`.** Use the PR template - it'll ask you
   to link the ticket (`Closes SCRUM-12`) and describe what changed and how
   you tested it.

   ```bash
   git push -u origin SCRUM-12-add-order-routes
   gh pr create --fill
   ```

5. **CI runs the `Validate` job automatically** (Terraform fmt/validate,
   pytest). This is a **required check** - the PR cannot merge until it's
   green. This never touches AWS; it's pure validation.

6. **Review and approve the PR.** Since it's just you right now, that means
   actually reading your own diff with fresh eyes before clicking Approve -
   not a rubber stamp. `master` is protected: it physically cannot be merged
   without at least one approval and a passing `Validate` check, direct
   pushes are blocked entirely.

7. **Merge.** This triggers the `Deploy` job - but it **pauses**, waiting for
   manual approval on the `production` environment (Actions tab → the
   pending run → Review deployments → Approve). Merging means "ready to
   ship," not "shipped." You click Approve when you actually want it live.

8. **Deploy runs**: builds the Docker image, pushes to ECR tagged with the
   commit SHA, `terraform apply`, smoke test. If the smoke test fails, the
   run is marked failed - go look at the CloudWatch logs the same way we
   debugged issues earlier in this project.

9. Jira ticket status can be transitioned automatically via a smart commit
   if you want (`git commit -m "SCRUM-12 #done Add order routes"`), or just
   move it on the board yourself - either is fine solo.

## Branch naming

`<TICKET-KEY>-short-kebab-case-description`, e.g. `SCRUM-12-add-order-routes`.
This is what makes Jira's auto-linking work, and makes `git branch` and the
PR list readable at a glance.

## Why the two separate gates (PR review vs. deploy approval)

They answer different questions:

- **PR review** = "is this code correct?"
- **Deploy approval** = "is *right now* a good time to put this in front of
  real traffic?"

A PR can be perfectly correct and still be a bad idea to deploy at 4:58pm on
a Friday. Splitting them is standard practice specifically so those two
decisions can be made at different times by different judgment calls, even
when - like here - it's the same person making both calls.
