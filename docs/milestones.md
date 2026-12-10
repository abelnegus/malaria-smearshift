# Milestones

## Milestone 1: dataset audit and compatibility check

Goal: decide, one dataset at a time, whether it can be used in the thesis (use, use with limitation, or exclude),
with a decision-log entry for each.

Gates: access and license, task match (thick smear, *P. falciparum*), annotation validity, group and ID structure,
leakage and near-duplicates, source confounds, meaning of empty labels, role fit.

| Dataset | Status | Decision |
|---|---|---|
| NIH/NLM Thick_Smears_150 | Done | Use |
| NIH/NLM thick uninfected | Audit done; orphan-annotation exclusion to verify | Use with limitation (provisional) |
| Lacuna Ghana (thick) | Audit done; expert label review, license and species pending | Use with limitations (provisional) |
| Sudan (test-only count set) | Not started | |
| Lacuna Uganda (thick) | Not started | |
| FASTMAL | Not started (fallback) | |

## After Milestone 1 (needs GPU access)

Patient- or cluster-level splits per dataset, the month-1 timing pilot (tiling or crop decision), then training arms A0, A1, A2 and C1.
