# Origin story

This is the account of why workcharter exists, in plain language.

For about a month, the author orchestrated builder and reviewer agents by hand. They were the orchestrator: planning the work, passing it to one agent to build and another to review, and deciding what to do with what came back. Most of the pull requests in that earlier project went to workflow, review, fixes and folder structure, not to the idea itself. By the author's account, of about 67 pull requests only 3 implemented the actual idea.

That was the frustration: so much effort went into building the same foundation again and again. The author decided to build that foundation once, as a template. That is what workcharter is: the structure, roles and records in place from the first commit, so a project can get on with the idea.

Later the author wanted real advice, not just execution. They wanted an agent that understands what they mean and stops to ask when a request is unclear, instead of guessing. That is why the advisor is part of the template.

## Where the questions come from

The advisor's questions grew from [Matt Pocock's skills](https://github.com/mattpocock/skills): `grilling` and its neighbours `grill-me`, `grill-with-docs` and `domain-modeling`. From those skills come rounds of questions, finding the frontier of a question (where its edges are), a recommended answer placed on an option, and the rule that gathering facts is the agent's job while decisions belong to the user. [ACKNOWLEDGEMENTS.md](../ACKNOWLEDGEMENTS.md) records the credit in the same terms.

## What this project adds

workcharter adds one explicit rule to that approach: when intent is ambiguous or contradictory, the agent stops and asks instead of inferring what the user meant. That is the one difference this project claims for itself; the skills are credited above and are not changed here.
