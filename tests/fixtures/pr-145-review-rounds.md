# PR #145 replay

[Review record](https://github.com/nguyenquocduyloc/workcharter/pull/145). The tags below retain the targeted T2 batches and fix-introduced blocking findings that determine the replay. The extra lens row is a synthetic parallel pass with a distinct reviewer. The final review's unresolved documentation finding is replayed as the result after changing method.

| Head | Entry | Reviewer | Targeted threads (replay subset) | Blocking tags (replay subset) |
| --- | --- | --- | --- | --- |
| 43c61cf | verdict | landing | none | new T2 |
| 2ebe930 | verdict | landing | T2 | recurrence of T2 and introduced by fix round 1; new T11 introduced by fix round 1 |
| 2ebe930 | lens | parallel | none | recurrence of T2 |
| af66f83 | verdict | landing | T2 | recurrence of T2 |
| 99f9c66 | verdict | landing | T2 | recurrence of T2 and introduced by fix round 3 |
| ddcf372 | verdict | landing | T2 | recurrence of T11 (first reported after fix round 1) |
