# Active Inference Skills for FieldShifter

Use this portable bundle to choose a procedure and record what its result supports.

| Skill | Observable output | Role |
| --- | --- | --- |
| [Audit FieldShifter’s public aggregate evidence](aii-audit-field-transfer/SKILL.md) | Verified matrix binding and expected unique-pair counts | Task skill |
| [Reproduce a research artifact](aii-reproduce-artifact/SKILL.md) | Artifact comparison and source-bound run record | Task skill |
| [Trace a research claim to its evidence](aii-trace-research-claim/SKILL.md) | Versioned source-to-claim evidence trail | Task skill |

## Choose a workflow

- [fieldshifter-public-matrix](https://github.com/ActiveInferenceInstitute/FieldShifter/blob/8ec2501ba25c100b8163cd53c2376c3b4da65789/README.md) uses `local`. Catalogue status `pass`. Recorded run IDs `field-aggregate`.
- [repo-1485214840](https://github.com/ActiveInferenceInstitute/FieldShifter/blob/8ec2501ba25c100b8163cd53c2376c3b4da65789/README.md) uses `unspecified runtime`. Catalogue status `reference`. Documentary route.

The source links identify reviewed procedures. Check the runtime, input and revision listed by the route before using a retained check as evidence. Record a new observation separately.

## Install or refresh

Use the [pinned Active Inference Skills source](https://github.com/ActiveInferenceInstitute/aii-active-inference-skills/tree/a51b4323f4aab07011948cb223203b9410a256e5) with Python 3.14 or 3.15. Set the source and destination to your checkouts. Review the dry run before installing in a project.

```sh
skills_source=/path/to/aii-active-inference-skills
project=/path/to/agent-project
test "$(git -C "$skills_source" rev-parse HEAD)" = "a51b4323f4aab07011948cb223203b9410a256e5" && \
PYTHONPATH="$skills_source/src" python3.14 -m aii_skills export \
  --target codex --out "$project" --repository ActiveInferenceInstitute/FieldShifter --dry-run
```

For Claude Code use `--target claude`. For Markdown that can be read without agent discovery use `--target portable`. An existing managed installation can be upgraded after inspecting conflicts. A fresh export to an empty staging directory gives an independent copy for comparison.

The [selection receipt](repository-selection.json) records the host baseline, source revision, closure and route evidence. The [install manifest](.aii-skills-install.json) maps files to SHA-256 hashes. Each skill directory carries its own license and notices.
