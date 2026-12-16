# AI-made slide outline - project demo

**Prompt used:** "Create a 6-slide outline for a 5-minute demo of my Online Course Recommender mini-project, for a trainer audience."

1. **Problem** - learners don't know which courses to take, in what order, or if they fit their time.
2. **Solution workflow** - upload CSV -> AI extracts goal/level/hours (JSON) -> pandas filters candidates -> AI orders the path -> Python validates prerequisites + hours -> timeline.
3. **Live demo** - input: "beginner, data analyst, 3 months, 10 hours a week"; show the path, reasons, weekly schedule and the hours check.
4. **Testing** - 22 offline tests passed; 12 live tests: 11 passed, 1 failed (goal not in catalogue); two edge cases (not enough hours, circular prerequisite) handled.
5. **Improvement** - one prompt change, re-tested: 5/12 vs baseline 11/12, so it did not help; baseline kept.
6. **Responsible AI** - no invented courses (validated against the catalogue), synthetic data only, keys kept out of the code, "suggestion not a guarantee" notice.

## What I verified
- [yes ] Every number matches `test-log.md`
- [ yes] Demo input really produces the output shown
