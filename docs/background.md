# Where each part comes from

I have tested software for more than nine years, the last four in Riyadh, in food delivery, payments and e-commerce. Each part of this repository is a small public version of something I built or ran, at work or as my own project.

The code here was written for this repository and the shop is invented. The code, data, screens and findings of the companies I worked for belong to them, and none of it is here.

| What I did | The public version |
| --- | --- |
| Built one automation kit for all suites, with one configuration, one result format and one report generator | [`qa_kit/`](../qa_kit) |
| Merged several plans into one of 1,485 test cases, with a matrix that links each case to its requirement | [`rules/`](../rules), [`qa_kit/plan.py`](../qa_kit/plan.py), [traceability.md](traceability.md) |
| Tested orders from the customer to the seller, the order system and the warehouse | [`suites/end_to_end/`](../suites/end_to_end) |
| Compared the same data across several databases to find the system that owns a defect | [`suites/support/ledger.py`](../suites/support/ledger.py), [`defect-tracer`](../skills/defect-tracer/SKILL.md) |
| Tested that a repeated debit or credit never creates a second charge | [`suites/api/test_checkout.py`](../suites/api/test_checkout.py) |
| Wrote fault-injection tests that check cart, checkout and coupons when a dependency breaks | [`suites/outages/`](../suites/outages) |
| Ran load tests at five levels to find the breaking point before customers do | [`suites/load/`](../suites/load) |
| Built a one-command tool for test data, so no run starts on stale data | [`suites/support/data.py`](../suites/support/data.py) |
| Tested AI answers for made-up numbers, false quotes, leaks and changes from run to run | [`suites/ai_answers/`](../suites/ai_answers) |
| Ran test cycles through the multi-agent system I built as a personal project, and planted faults to see if it could be trusted | [`skills/`](../skills), [`agents/`](../agents), [the workspace](ai-quality-workspace.md) |
