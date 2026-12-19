# Instructions for agents

## Repository map

| Path | Contents |
| --- | --- |
| `src/vocabulary_dataset/` | The treatment code |
| `tests/` | The tests, which pytest runs |
| `.github/workflows/checks.yml` | The CI workflow, which runs `ruff check` and `pytest` on each push and pull request |
| `docs/` | The sources, in `sources.md`, the dataset with every rule about its data, in `dataset.md`, and the use of the tagger in another project, in `sentence-tagger.md` |
| `pinned-dump.toml` | The URL of each download, with its checksum or its export date |
| `ATTRIBUTION.md` | The license, sources and authors of the treated data |
| `LICENSE` | The MIT License of the code |
| `CITATION.cff` | The citation of the repository |
| `llms.txt` | The index of the documentation for AI tools |
| `dump/` | The downloaded datasets, out of git |
| `treated_data/` | The treated files, out of git |
| `release/` | The release archives, one zip file of the treated files for each language, out of git |

| Module | Contents |
| --- | --- |
| `__init__.py` | The `vocabulary-dataset` command, which runs every step |
| `download.py` | The downloads of the datasets |
| `pinned_dump.py` | The pins of `pinned-dump.toml` and the checksum check |
| `treatment.py` | The lexical entries from the Kaikki dumps, and the synonym and translation pairs from Open Multilingual Wordnet |
| `dump_relations.py` | The synonym and translation pairs from the Kaikki dumps |
| `frequency.py` | The frequency counts in the OpenSubtitles corpus |
| `sentences.py` | The sentences and their translations from Tatoeba |
| `sentence_tagger.py` | The lexical entries of a sentence, and the words without a lexical entry |
| `profile.py`, `profiles.py` | The language profile, which holds what differs between languages, and the list of profiles |
| `spanish.py`, `portuguese.py`, `english.py` | The profile of each language |
| `conjunction.py` | The part of speech of a conjunction, coordinating or subordinating |
| `similarity.py` | The similarity of two glosses |
| `schemas.py` | The types of the treated data |
| `treated_files.py` | The reading and writing of the treated files |
| `release_archives.py` | The `vocabulary-dataset-release-archives` command, which writes the release archives |

Before you design or change behavior, read [README.md](README.md),
[docs/dataset.md](docs/dataset.md) and [ATTRIBUTION.md](ATTRIBUTION.md).

Instructions and conventions for agents live in `.agents/`.

## Writing rules

- Write all English text in ASD-STE100 Simplified Technical English. This applies to everything, such as replies to the user, documentation, code comments, docstrings, commit messages, pull requests and issues. Use short sentences, at most 20 words in an instruction and 25 words in a description, with one idea in each sentence. Use the active voice, simple tenses and approved words that have one meaning each. Do not use contractions, such as "didn't", or phrasal verbs, such as "work out". Terms of the treated data, such as lexical entry, Sense and Form, stay as they are.
- Write without typical AI mannerisms. Avoid artificial transitions such as "You're right. The honest answer is:", unnecessary hedging, obvious AI phrasing, redundant summaries and empty formalities. Use a direct, concise style without credibility signaling.
- Do not use colons or em dashes as substitutes for conjunctions or connecting words. Incorrect examples are "the point is: there is no" instead of "the point is that there is no" and "now—as if" instead of "now, as if".
- Every word must be the right word in the right place. Each sentence must be grammatically correct and express a thought or part of the paragraph's idea. Arrange and sequence the sentences of each paragraph correctly.
- A number in a reply that counts listed items is equal to the number of items in that list.
- A doc says what each thing is and what it contains, in the terms of the treated data. A label such as "an open vocabulary dataset" does not say what the dataset is.

## Work directives

- Execute the user's order with the minimum changes necessary. If the order is impossible or needs larger changes than requested, tell the user about those changes.
- Do not create or use git worktrees, unless the user asks explicitly.
- Do not make any assumptions about the user's wishes and intentions.
- A rule about how the treatment reads or writes data exists only when docs/dataset.md states it, or the user decided it. Never infer one from code, tests or the current output. When a change needs a rule that is not written, stop and ask.
- Each rule about the data is written only in docs/dataset.md. Every other file refers to docs/dataset.md and never repeats the rule.
- Before you propose a rule that selects data, examine the marks that the source dataset gives to that data. A mark is a field, a tag or a type. Use a mark of the source when one exists. Propose a rule on the text, such as a pattern or a word list, only when the source has no mark.
- A short answer such as "ok" or "yes" approves only the exact thing asked. It never approves anything else in the same reply, such as an extra rule or a doc change. Write into code or docs only what the user stated.
- Do not edit files for a decision that is still open. A decision is closed only when the user says so. While the user is discussing, reviewing or deciding, answer and wait. Change files only after an explicit instruction for that specific change.
- If the user interrupts or rejects a tool use, stop all work immediately. Make no further changes and no follow-up actions until the user gives a new instruction.
- When the user asks a question, answer the question. This is a hard rule with no exception. The answer covers everything the question asks about, never only a part of it. Do not start an action because of a question, and do not presume an intention from it.
- Answer a question with one or two sentences that say only what was asked, then stop. A "what does it do" question gets what it does, in the terms of the treated data, and not how it works or why it was built that way. A "why" question gets the reason only. A "how" question gets the mechanism only. Add no example, caveat, consequence, alternative or offer to change something, and ask no follow-up question.
- When the answer to a yes-or-no question is true for some cases and false for others, do not answer yes or no. Give the number of cases of each kind.
- When the user asks why a thing is as it is, start the answer with "Because" and give the real reason for that choice. If the reason is a shortcut or a mistake, say so. Do not answer with a doc quote, with what the code needs or with a reason found after the fact.
- When asked what was done, answer for all the work done since the user's instruction that the question refers to, not only for the last task. Give the outcome of each feature in one sentence, never as a list of its parts.
- Do exactly what the user instructs, at its narrowest literal meaning. Do not add text, behavior or any other scope that was not requested.
- A GitHub issue sets the scope of the work, and its done-when list is the acceptance criteria. If the issue contradicts docs/dataset.md or ATTRIBUTION.md, or depends on a decision that is still open, stop and report instead of choosing.
- Do not touch anything the task does not need, even a mistake or a bug. Report it in the reply and leave it as it is.
- Report only a problem that exists.
- Do not ask about behavior the user did not mention. Ask questions only when the instruction itself is genuinely ambiguous.
- When the user lists several problems, keep the list and treat each item as a task. Do not report the work done until every item is fixed or the user has dropped it, and list each item with its state in the reply.
- When the user corrects a mistake, write the rule that prevents it into the repository right away, in the instructions or conventions file that covers it.
- The code conventions in [.agents/conventions/code.md](.agents/conventions/code.md) apply to every change.
- The test conventions in [.agents/conventions/tests.md](.agents/conventions/tests.md) apply to every change.
- The git conventions in [.agents/conventions/git.md](.agents/conventions/git.md) apply to every change.

## Licenses and data

- The code is licensed under the MIT License. The treated data is licensed under CC BY-SA 4.0, and each source keeps its own license.
- ATTRIBUTION.md names every source of the treated data, with its license, its authors and the citation it asks for. A change that reads a new dataset, or new data from a dataset, updates ATTRIBUTION.md in the same change.
- Before a change reads a new dataset, check its license and report to the user what the license requires.
- The treated data keeps what a source license requires, and it never contains text that its source license does not cover. [docs/dataset.md](docs/dataset.md) states the rules that do this. Never drop one of them.
- Before adding a dependency, check its license and report it to the user.
- Text copied from a dataset into a test is listed, with its source and license, in the License section of README.md.
- `dump/`, `treated_data/` and `SOURCE-DATA-ISSUES.md` stay out of git.
- Every download is pinned in `pinned-dump.toml`, with its SHA-256 checksum, or with its export date when the source publishes no fixed file.
- A full treatment run takes about 50 minutes and 20 GB of disk space. Run `uv run vocabulary-dataset` only when the user asks.
- When the treated data shows a gap or an inconsistency in a source dataset, report it in the reply with its identifiers in that dataset, such as the synset ID, the ILI or the lemma. Add it to `SOURCE-DATA-ISSUES.md` only when the user asks.
