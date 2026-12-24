# Models and agents to offer

Collect the options for `Builder` and `Reviewer` from these sources and leave out what does not fit the slot. Show the one you recommend first and the rest in this order.

1. The models the [mapping](models.md#where-the-mapping-lives) names. A row that only describes a capability names none.
2. The user's own configured agents whose description fits the slot.
3. A fresh agent on this session's model, which starts without this conversation. With no mapping and no agents, this one is enough. When your tool can start none, offer a new session that the user opens.
4. Another model this tool can start, only as the last option. Say that it is outside the user's own list, and say if it costs more. Never recommend it.

- **Where to look.** Only in the listing or the agent folders of the tool that would start it, never in your memory. Show the model and the effort of each. When an agent names no model, say so and count it as this session's.
- **Not listed.** Leave out a mapped model that the tool does not list, and say so in one line. When a tool lists no models at all, offer the mapped one as “not tried here yet”.
- **Required review.** For a review the project requires, the review rules decide first. If they call for a model from source 4, say so, recommend none, and offer another only with the user's recorded acceptance.
- **Reviewer.** In every other case recommend one from sources 1 to 3 whose model differs from the builder's and that the review rules allow. Compare the models that will run, not the names of the agents. When those sources leave only the builder's model, recommend that and say on that option that it may miss the same mistakes.
- **Agents kept in the project.** For `Builder` and `Reviewer`, in every project and whichever source names it, offer one only if its file is the same as on the trusted default branch. Leave out one that the branch under work adds or changes. If there is no such branch to compare, leave it out. Check again just before you start it, and write this check into a brief that names one. If the check fails then, treat it as a pick that fails to start.
- **The user's own agents outside the project**, such as those in their home folder, need no such check. If the project holds an agent of the same name, a tool may start that one instead: check it as above.
- **A pick that fails to start.** Ask that question again, without the failed one, and say what failed. Never swap it for another yourself. With nobody there, hold that part and go on with the rest.
