---
title: Add an agent role
type: how-to
status: active
summary: Decide if a new role is warranted, write its charter and skill list, and verify the generated roster and adapters.
related_code: [tools/_lib.py, tools/check.py, tools/sync_indexes.py, tools/sync_agents.py, tools/modules.json]
---
# Add an agent role

## Before you add a role

A new role needs at least one reason to exist:

- A different access level from its callers.
- The checker half of a maker and checker pair.
- Work output large enough to need its own context window.

For a missing procedure, [add a skill](add-a-skill.md) to an existing role. What a mistake could cost decides who checks the change ([who checks](../../../agents/components/review-tiers.md)).

## Steps

1. Create one charter at `agents/roles/<role>/ROLE.md`. Use an existing charter and the [role schema](../reference/front-matter.md#role-charters) as starting points. Set `role` to the folder name and `skills` to a list of existing skill names, or `[]` if the role needs none. Give the role a clear mission, read order, limits, completion criteria and escalation triggers. Keep procedures in skills under `agents/skills/`.
2. If another role calls it, set `use_when` to the condition that makes a caller reach for it. A role that takes over work items needs none.
3. If the role belongs to an optional module, group the role folder, any module-only skills or artifacts and any eval task whose `needs_role` names it in that module's paths in `tools/modules.json`, so a cut removes them together. For a role shipped by the template, mirror the exclusions in the template's Copier configuration. Preview the module cut before applying it to a disposable copy.
4. Run the check. It also writes the generated copies.

   ```bash
   python3 tools/check.py
   ```

   Confirm the [roster](../../../agents/ROSTER.md) lists the role and its skills. If the `evals` module is installed, add a golden task for the new role and verify its fixture. Include the charter and the check results when handing the change to review.

## Removing a role

To retire a role that belongs to an optional module, use the [module cut procedure](cut-a-module.md) to remove its coupled paths. To retire any other role, remove its charter folder, give its open work items to somebody else, and update any evals and docs that name it. Check its former skills against the roster. Reassign skills that are still useful and remove ones that no role uses. Run the check again.
