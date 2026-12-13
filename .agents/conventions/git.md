# Git conventions

- Commit only when the user says to commit. Commit on the branch that is checked out.
- Do not create or switch branches, push, or open a pull request unless the user asks.
- A branch for a GitHub issue has a name that starts with the issue number, such as `12-tatoeba-authors`.
- A pull request names the issue it resolves, such as `Closes #12`. Never merge a pull request.
- A commit message contains no quotation marks and no backticks around names, such as field names or tags.- A commit message has a summary line `type(scope): summary`, such as `feat(sentences): writes the author of each Tatoeba sentence`. The type is `feat`, `fix`, `refactor`, `test`, `docs` or `chore`. Its body explains what changed and why, and ends with the issue number, such as `#12`, when there is an issue.
