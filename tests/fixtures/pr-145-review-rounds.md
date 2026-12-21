# PR #145 replay

[Review record](https://github.com/nguyenquocduyloc/workcharter/pull/145). The tags retain the targeted T2 batches and the fix-introduced findings in the historical review comments. The final column records first reports of fix-introduced findings separately from the original attribution. The extra lens row is a synthetic parallel pass, and the final review's unresolved documentation finding is replayed as the result after changing method.

| Head | Entry | Reviewer | Targeted threads (replay subset) | Blocking tags (replay subset) | First reports of fix regressions |
| --- | --- | --- | --- | --- | --- |
| 43c61cf | verdict | landing | none | new T2 | none |
| 2ebe930 | verdict | landing | T2 | T2: recurrence of thread T2, introduced round 1; T11: blocker, introduced by fix round 1, first reported round 2; T10: major, introduced by fix round 1, first reported round 2 | T11@1,T10@1 |
| 2ebe930 | lens | parallel | none | recurrence of thread T2 | none |
| af66f83 | verdict | landing | T2 | recurrence of thread T2 | none |
| 99f9c66 | verdict | landing | T2 | T2: recurrence of thread T2, introduced round 1, regression introduced by fix round 3 | T2@3 |
| ddcf372 | verdict | landing | T2 | T11: recurrence of thread T11, introduced by fix round 1, first reported in review round 2 | none |
