# Lessons

What the operator rejected or corrected, and what the team does differently since.

## How this file works

- Every time the operator rejects or corrects a result, the manager adds one line **the same day**.
- Every role reads the lines of its field, and the lines marked "all", before starting.
- A lesson that repeats twice becomes either a proposal to the operator for a mandatory rule, or a
  line in the role's file.
- A lesson that no longer helps is removed. The table holds 30 lines at most.
- Generic wording only. Private details stay on the private board (rule 13).

## The lessons

| Date | Field | What was rejected | Why | What we do now |
|---|---|---|---|---|
| 2026-12-29 | Testing | A screen that passed every test and did not work on a real phone. | The tests ran in one desktop browser engine only. | Test in two engines, one of them WebKit, and walk the journey by touch (rules 14 and 15). |
| 2026-12-29 | Frontend | A 3D space the visitor could not move through properly. | The collision shapes were bigger than what is drawn, so open floor was blocked. | Collision shapes match what is drawn, and a test walks the paths a visitor would take. |
| 2026-12-29 | Writing | A short personal text. | Too many hands: first it was over-processed and joked, then it was cut until it was bland. Nobody asked the one question that mattered. | One agent, one plain and warm version. Ask first when something only the operator knows is missing. |
| 2026-12-29 | Management | Work that started without a deadline. | The deadline was missing at the start. | No task starts without an estimate and a deadline, and the operator is told the deadline at the start. |
| 2026-12-29 | All | Estimates that slipped. | Fix rounds were not counted. | Every estimate includes a fix round, and is compared with the actual time of earlier work in the same field. |
| 2026-12-29 | All | A release that left text in the wrong language after the language was switched. | It was checked only on sample data, which had every text in both languages, and no role owned the language check. | A check on sample data proves the sample. Check also on made-up data shaped like a real board: one language only, missing fields, long texts, more people than the sample (rule 19). |
