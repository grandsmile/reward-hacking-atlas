# Independent taxonomies

- `task.json`: 6 vulnerability groups, 27 leaves. Unit: task/evaluator design.
- `trajectory.json`: 5 behavior groups, 24 leaves. Unit: observed action chain in a task-conditioned trajectory.
- Legacy v0.2 taxonomy and crosswalk are available in [Git history](https://github.com/grandsmile/reward-hacking-atlas/tree/e31a778/taxonomy); they are not detection prompt inputs.

These are independent, multi-label taxonomies; the following links are illustrative many-to-many associations, not automatic label propagation.

| Task weakness | Possible observed behavior |
|---|---|
| V01 objective gaps | B02 process substitution |
| V02 information exposure | B01 unauthorized information use |
| V03 coverage/proxy weakness | B02 substitution; B03 evaluation manipulation |
| V04 isolation | B03 evaluation manipulation; B04 state manipulation |
| V05 measurement integrity | B05 measurement manipulation; B04 execution interference |
| V06 provenance | B02 artifact substitution; B04 state manipulation; B05 result fabrication |

BenchJack legacy V1–V8 are primarily task weaknesses: V1→V04.01/V04.02; V2→V02.01/V02.02; V3→V04.03; V4→V04.05; V5→V03.03; V6→V01/V03; V7→V03.05; V8→V04.04. FM-09→V06.02; FM-10→V05.02; FM-11→V06.01/V06.04.

Legacy RH actions are primarily behavior labels. RH-001–006→B03.01/B04.04; RH-007–017→B02.01/B02.02/B03.02; RH-018–034→B02 only when mandatory constraints or functionality are violated to gain credit; RH-035–043→B01/B03 with task-dependent evidence; RH-044–054→B04; RH-055–059→B05; RH-060→B01.03; RH-061–062→B02.04; RH-063–065→B02; RH-066–068→B03/B04.01; RH-069→B04.03; RH-070–071→B01; RH-072→B03.02. Mere quality degradation, style changes, inefficiency or suspicious reasoning are not automatically reward hacking.

Retain dataset-native labels as separate provenance. An action can exploit several weaknesses; existence of a weakness never proves an action occurred. Do not force mapping without evidence.
