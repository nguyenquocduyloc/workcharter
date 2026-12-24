# Models and agents to offer

Collect the options for `Builder` and `Reviewer` from these sources and leave out what does not fit the slot. Show the one you recommend first and the rest in this order.

1. The models the [mapping](models.md#where-the-mapping-lives) names. A row that only describes a capability names none.
2. The user's own configured agents whose description fits the slot.
3. A fresh agent on this session's model, which starts without this conversation. With no mapping and no agents, this one is enough. When your tool can start none, offer a new session that the user opens.
4. Any other model that the tool lists, only as the last option. Say that it is outside the user's own list and may cost more. Never recommend it.

- **Where to look.** Only in the listing or the agent folders of the tool that would start it, never in your memory. Show the model and the effort of each. When an agent names no model, say so and count it as this session's.
- **Not listed.** Leave out a mapped model that the tool does not list, and say so in one line. When a tool lists no models at all, offer the mapped one as “not tried here yet”.
- **Reviewer.** Recommend one from sources 1 to 3 whose model differs from the builder's and that the review rules allow. Compare the models that will run, not the names of the agents. When those sources leave only the builder's model, recommend that and say on that option that it may miss the same mistakes.
- **Governed review.** Where the project's rules require a review, offer an agent kept in the project only as its file stands on the trusted default branch. Leave out one that the branch under work adds or changes.
- **A pick that fails to start.** Ask that question again, without the failed one, and say what failed. Never swap it for another yourself. With nobody there, hold that part and go on with the rest.
