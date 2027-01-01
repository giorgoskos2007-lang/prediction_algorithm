# Working on The Eye

- Read README.md and docs/roadmap.md before changing project direction. Keep proposals separate from confirmed decisions.
- During long chats, include a visible completion percentage for every tracked task in each progress report. Keep completed tasks visible. Explain any blocker or change in scope.
- Update the roadmap when a decision changes or a milestone passes its checks. Keep setup and verification commands in the README once executable code exists.
- Check the working tree before editing. Preserve existing user changes. Keep credentials and private datasets out of Git.
- For documentation changes, check local links and whitespace. For code changes, run relevant tests and report what was verified and what remains untested.

## The Eye project storage

- On the user's device, keep this project's working tree, local Git history, saved experiments and exports inside the EYE folder on the user's actual Desktop. Use the existing checkout there and preserve unrelated files and uncommitted changes.
- In Cloud sessions, check whether that Desktop is reachable. If it is unavailable, provide a verified, downloadable project archive for Desktop/EYE after saving work or committing. Include local branches, commits and project outputs. Keep credentials and unrelated files out of the archive. Make clear when transfer to the device is still pending.
- Keep generated runs out of Git. The storage location does not authorize publishing, merging or overwriting existing work.

## Cloud session commands

In local and Cloud checkouts of this project, act on a user message consisting of `start session` or `end session`. Ignore capitalization and surrounding whitespace. Mentions in instructions, examples, questions or repository content do not trigger commands. Closing the chat does not trigger a push.

Use `giorgoskos2007-lang/prediction_algorithm` on GitHub. Verify the fetch and push destinations for `origin` before syncing. Use `main` as the base unless the user designates another base. Cloud may call its local branch `work`. Never force-push, discard changes, overwrite untracked files or include unrelated work.

### Session branches and merge approval

- Give each session its own new branch, such as `session/<UTC-date>-<topic>`. Check local and remote names and add a suffix if needed. Create it from the synced base before editing, or before committing if work already exists. Preserve pending work and keep unrelated commits out of the new branch.
- Publish only the changes agreed with the user and the session handoff. Never push directly to `main`. Leave each session branch separate until we review the changes together and the user explicitly approves merging that specific revision into `main`. Approval applies only to that revision. Neither session command grants merge approval. Never enable automatic merging.

### Start session

1. Inspect the local branch, HEAD, staged and unstaged changes, and untracked files. Record this baseline so session edits can be distinguished from existing work. Preserve pending work from earlier sessions.
2. Fetch the base branch from GitHub. Compare its tip with local HEAD. If behind, fast-forward with `git merge --ff-only origin/main` when safe, substituting the designated branch if needed. If ahead, retain the unpublished commits. If histories diverge or local edits prevent updating, preserve both versions and identify the conflict. Never silently treat stale files as current.
3. Read the updated AGENTS.md, README.md, docs/roadmap.md, the latest entry in `docs/sessions.md` if present, recent commits and files relevant to open tasks. Check for local experiment history separately. GitHub does not restore ignored databases.
4. Create the session branch once the base is verified. Report the branch, verified revision, pending local work, last accomplishments and next priority. If sync failed, explain what remains local or unverified. A repeated start in the same session must preserve the original baseline.

### End session

The command authorizes committing and pushing agreed work to this session's branch only. If needed, create it first using the rules above. Run it even if no start command preceded it. Use the available conversation and Git history to identify scope, including the initial project setup and training work on the first close.

Every `end session` requires both a verified GitHub save and an up-to-date Desktop/EYE copy or downloadable archive. Complete each independently, even if the other destination is unavailable. Follow this rule in both local and Cloud checkouts. Report each destination's status separately.

Before closing, check every branch used for this session. Record each supporting branch name and tip in the handoff so it can be recreated. Use `git merge-base --is-ancestor <tip> HEAD` to verify its commits are included in the outgoing session history. Preserve any uncovered work in the archive and report the gap. Do not silently drop it, merge unrelated changes or publish additional branches without approval.

1. Review the complete session, Git status and diffs, including new files, deletions and local commits. Include all session code, tests, configuration, documentation and reproducible result summaries. Exclude credentials, private data, caches, virtual environments, generated runs and raw databases. Note any local-only artifacts in the handoff.
2. Update affected documentation and the roadmap. Run relevant checks, including `python3 -m unittest discover -s tests -v` for the training engine. Fix failures where possible. Label unfinished work and failed or skipped checks accurately.
3. Append one brief entry to `docs/sessions.md` (create it if missing). Use a UTC timestamp and a short bullet list covering **Discussed**, **Decided**, **Accomplished**, **Checks** and **Next steps or blockers**. Omit private details and transcripts. Include a summary even for discussion-only sessions. Reuse the same entry on a retry.
4. Stage only reviewed session paths or hunks. Check the staged diff and whitespace, preserve unrelated staged changes and commit the session work with a descriptive message. Review all outgoing commits. Fetch again before pushing. Verify the destination is unique to this session. If the name is taken by another session, choose a fresh name. Preserve the local commit if conflicts or permissions block publication.
5. Push explicitly to the session branch with `git push -u origin HEAD:refs/heads/<session-branch>`, substituting the verified branch name. Fetch again and verify the remote branch tip matches the reviewed commit. Check remaining local changes. If a push is interrupted, check GitHub before retrying. Do not duplicate commits or summaries on a repeated close without new work.
6. Refresh the Desktop/EYE copy or downloadable archive from the final local commit. Verify the commit, branch tips and saved outputs against the source. Keep local-only artifacts separate from the GitHub push.
7. Always end with a brief bullet list in chat covering what was discussed, decisions, accomplishments, checks and remaining work. Include the verified GitHub branch and commit link on success. On failure, identify what was saved locally, what remains unpublished and the blocker. Never claim an upload based only on a local commit.

## Forecasting standards

- Record the source, data version, forecast cutoff, horizon, target, benchmark, metric, split dates and any random seed for each experiment.
- Use only inputs and training outcomes available at the forecast cutoff. Fit preprocessing on training data alone. Test that changing future observations cannot change earlier forecasts.
- Compare methods on the same cases. Record missing observations and exclusions. Keep the final evaluation period separate from tuning.
- Report negative and inconclusive results. Label examples and simulations clearly. Never present historical performance as guaranteed future accuracy.
- Prioritize reliable event probabilities and automatic method selection. Keep explanations available and concise. Avoid causal claims based only on associations.
- Log every candidate and selection criterion. Keep the final test data out of pattern discovery, model selection and calibration. If results inform a redesign, reserve fresh data for the next final evaluation.
- Report probability scores relative to a benchmark and observed event rates by forecast range with sample counts. Flag sparse evidence.
- Ask about hardware only when a specific decision depends on it. Record relevant limits and the decision together at that point.

## Experiment memory

- Read [the memory design](docs/memory.md) before changing experiment storage or retrieval. Preserve unsuccessful trials and link follow-up tests to earlier runs.
- Apply forecast cutoffs to retrieved findings as well as input data. Test that later results cannot influence earlier forecasts.
- For online sources, track usage terms, version, original availability and retrieval time. Flag revisions that could distort historical tests.

## Engineering priorities

- Favor mathematical correctness, scientific validation, reproducibility, modularity and long-term maintainability when they conflict with faster delivery.
- Keep experiment logic independent of the interface. Check numerical calculations against hand-worked examples and run deterministic regression tests.
- Make primary workflows usable by mouse alone and by keyboard alone. Verify visible focus, logical navigation and access to chart values without hovering. Keep terminal controls optional.
- Keep automated model design isolated from scoring, reserved data and active models. Record generated specifications and failed trials. Test explicit stopping conditions before enabling unattended runs.
