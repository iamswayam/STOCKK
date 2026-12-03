# Product Changelog

This is the plain-English record of what STOCKK can do and how the product has improved.
Read [CHANGELOG.md](./CHANGELOG.md) newest first, then open a linked feature page for details.

## Versions

Versions use `vMAJOR.MINOR.PATCH`. The initial S0–S5 history follows its original stage-based
numbering. From F1 onward, the minor number advances by one for each product release; small fixes
between releases increment the patch number. Release headlines name their stage. The first complete
v1 release is v1.0.0. The Python package version is deliberately not bumped until v1.0.0.

## Writing and update protocol

Use plain English, present tense, and the "you can..." voice. Keep sentences short; explain honest
limits and do not claim planned behavior. Do not include tests, tools, commits, code paths, or AI
tools in product descriptions. Link every release bullet to an active feature page.

For an improvement, update its page and `Last changed`, add one History row, add an Improved bullet,
and refresh the index. For a replacement, keep the old page with Status Replaced and a replacement
link, add the new page, and list both under Changed. For a removal, keep the page, explain why, add a
History row, and move it to Retired in the index. Never delete feature pages.

Keep the newest release in `CHANGELOG.md`. When it approaches 800 lines or reaches v1.0.0, move
older releases to `archive/CHANGELOG-v0.md` and leave a link.

## Glossary

- **Evidence:** A note showing where a fact came from.
- **Fundamentals:** Key financial figures about a company.
- **Headline-only:** A news title and link, without the article text.
- **Market-wide:** Information that is not tied to one company.
- **Snapshot:** A set of figures captured at one point in time.
- **Stale:** Older information shown when a source is temporarily unavailable.
- **Stage:** One planned step in building the first release.
- **v1.0.0:** The first complete version of the planned v1 product.
