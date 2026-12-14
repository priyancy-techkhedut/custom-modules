# Possible defects found while writing the user manual (2026-10-26)

Found by reading the code for the manual (Chapters 1–31), not yet verified unless marked. Verified: #51 (a Reader cannot open a nonconformity that has a root cause analysis or action: AccessError), #96 (an ISO Administrator who is not an Odoo Settings administrator cannot save Settings). Fixed: #94. The manual describes the current behaviour, with workarounds.

### Ch 8 Documents
1. Deleting a document cascades to signed/effective versions: no unlink guard on tk.iso.document, no trail entry.
2. Configuration menu Manager-only: Document Controller cannot reach Document Types, Approval Routes, Delegations, Import.
3. Delegates get no activity (activity goes to the named approver).
4. A Reader delegate cannot sign: "read the ones I approve" rule matches the approver, not the delegate.
5. Send for Review creates no activity for the reviewer.
6. Back to Draft leaves approval activities open; lines approved in the earlier round stay Approved.
7. Author editable in draft: four-eyes check (Reviewer vs Author) can be sidestepped.
8. Any User can Make Obsolete an effective version and Make Effective an external draft (no signature for the latter).
9. "Keep Obsolete Versions (Years)" on type/document is unused.
10. Retention rules count every record older than the period whatever its status (incl. effective versions).
11. Disposal request: action_back_to_draft has no button; error message points to an impossible step.
12. "New" in Versions in Progress skips the "already a version in progress" check and starts at revision 1.
13. Readers added after a version is effective get no read confirmation until the next revision.
### Ch 13/14 Complaints, concerns, suppliers
14. Supplier approval: "Disqualify" in evaluating cannot work: Reason field invisible there, guard needs a reason.
15. Portal-uploaded supplier certificates cannot be verified in the back end (no action_verify button; verified/submitted_on_portal not on views); excluded from expiry cron; "Being checked" forever on portal.
16. Approved with Conditions: no way to renew keeping conditions; approval has no lock, editing after signing breaks the signature silently.
17. Concern Resolved → Investigating allowed by transitions, no button.
18. No notification when a reporter replies on the follow-up page; named reporter not told about team replies.
19. Justified complaint: a User cannot close it alone (cost entries / No Costs to Record restricted to Top Mgmt/Manager).
20. Supplier evaluation lock reopen state draft but no Reopen button.
21. Speak-up menu URL has no company_id: multi-company always first company.
22. Changing "Acknowledge Complaints Within" recalculates ack_due_at on all complaints incl. closed (stored compute on company field); deadline_missed not recalculated.
### Ch 18/20 Audits, management review
23. Before an audit starts, a loaded line's question/clause cannot be edited (write guard checks score, question, clause_id against In Progress).
24. Reporting → In Progress allowed but no button: a wrong score found in Reporting cannot be fixed.
25. Rescoring a line does not update/remove its finding: NC by mistake then Compliant keeps a finding that blocks closing.
26. Proposed audit scope always says "(risk-based)" even with Fixed frequency.
27. Checklist questions without a clause are loaded again on each Load Checklist (duplicate check by clause only).
28. N/A cannot be set offline: the score status bar shows Not scored, Compliant, NC, Observation only (statusbar_visible).
29. Top Management alone cannot create MR follow-ups (CAPA/change/task need User).
30. MR KPI snapshot freezes KPIs at scheduling time over their current periods, not the review period.
31. Snapshot with no approved KPIs is still linked: empty KPIs tab, input says "No KPI snapshot."
32. Audit has no check that To >= From.
### Ch 19/21 KPIs, dashboard, evidence, portal
33. KPI "Records This Period" list differs from the value: no company filter; datetime Dated By compared with plain end date (misses last day). CMP_RECEIVED, CMP_ON_TIME, AUDIT_NC, CONCERNS.
34. Dashboard KPI table shows unapproved KPIs with no marker (server sends approved, template ignores it).
35. Portal certificate upload always goes to the supplier's first approval.
36. Share wizard: no To >= From check when Include an Evidence Pack is unticked.
37. Manager can edit share Expires to any date, no 90-day cap (audited).
38. Evidence pack/share scope ignores the period start (docstring says intended).
39. Auditor page Readiness by clause shows today's readiness, not at period end.
40. Dashboard "to approve" counts your approval activities, but opens all versions in approval.
41. Weekly digest "checks due" excludes implemented actions with no check date; dashboard counts them.
42. Snapshot Hash Verified checks content hash only (limitation).
### Ch 11/12 NCR, RCA, CAPA
43. Proposed disposition cannot be cancelled from the NCR list (only delete); Cancel only via Record Execution on Approved lines.
44. Plain Users cannot close an NCR: cost entry / No Costs to Record are Manager/Top-Mgmt only (same pattern as #19).
45. Disposition Approved By empty when the Approved meaning is not required in Settings (weakens 8.7.2 d).
46. Containment Verified stays after Back to Contained, while containment text becomes editable.
47. CAPA Ageing uses server CURRENT_DATE, not company time zone.
48. action_check_recurrence has no button.
49. RCA tabs ignore method; 5 Whys accepts a root cause marked on a fishbone line.
50. Nonconformity Analysis counts cancelled NCRs (no default filter).
51. [VERIFIED] a Reader opening the NCR form (no read on rca/capa/scar) — form may fail.
### Ch 7/9 Risks, objectives, changes, competence
52. Qualification expiry notices: notified_days never reset; moving Expires On later → no new 60/30/7 notices.
53. Shrinking risk matrix scale does not check existing risks; they cannot be saved until rescored.
54. Locked records cannot be archived (lock blocks writing active); closed risks/rejected changes stay forever.
55. Rejected changes: reopen state "verifying", Reopen hidden → can never be reopened.
56. No buttons for change moves Waiting Approval → Assessing Impact, Verifying → Implementing.
57. A change's owner can approve it (no separation from requester).
58. Competence requirement "Mandatory" has no effect on gap_count / Gaps filter.
59. Top Management has no read access to Competence Matrix (role says reads everything).
60. Communication lines have clause_ids no screen shows.
61. Change: signed fields editable after approval until closing → signature broken silently.
62. Risk matrix band error shows selection code ("high"), not label.
### Ch 5/6/10 Standards, context, equipment
63. Interested party need "We Adopt It" creates no compliance obligation despite its help text.
64. Clause picker empty message says "Configuration › Standards"; menu is "Standards We Run".
65. OOT assessment "Raise Nonconformity" stays visible after Decided; each click creates another NCR.
66. Calibration: found within tolerance but left outside → "Within tolerance, adjusted"; no assessment.
67. Never-calibrated equipment gets no Calibration Due reminder (no next due date).
68. Withdrawn company standard stays active: cannot add the same standard again until archived.
69. Edition in Force editable by hand → breaks Complete Transition.
70. Transition assessments cannot be reopened (confirm intended).
71. Approving a policy supersedes every approved policy of the same Kind (confirm intended).
72. Locked policy message says "Reopen it to change", but policies have no reopen (New Revision).
### Ch 15-17 EHS
73. Top Management cannot see incidents (only Reader rights: own); has read-all for NCR/RCA/CAPA.
74. tk.iso.env.aspect.action_print_register unused; bound report prints any selected aspects.
75. Incident Actions → Investigating: no button.
76. Obligation/drill reminders stop for good if any unrelated open To-Do exists; closing doesn't mark the To-Do done.
77. Evaluations, drills, consultations cannot be reopened; cancelled incident and retired plan have no Reopen.
78. "Plan a Drill" hidden while plan Under Revision (code allows).
79. "Plan a Drill" dates drill on Next Drill (future) → cannot be closed until then.
80. Drills can be recorded against draft/retired plans from the Drills menu.
81. Drill "Create Action" makes a new CAPA on every click.
82. Planned control satisfies hierarchy check; residual rating never required; Level falls back to before-controls.
83. Evaluated aspects never locked; threshold change alters significance without new checks.
84. Reopen opens signature dialog before checks; failure only after password (rolled back).
85. Consultation form has no Clauses tab (demo links 5.4).
### Ch 23-25 Connections, AI
86. Evidence Finder notes cannot be accepted: message_post on tk.iso.readiness (SQL view, no chatter) → crash; view ids unstable.
87. AI Agents menu is base.group_system but budget message says "An ISO manager can raise the budget".
88. Top Management cannot use the MR Drafter (agent buttons/accept need group_iso_user).
89. Transition Analyst suggestions sit on transition.line; the assessment's suggestion bar never counts them.
90. Readers can read all AI suggestion text in the company regardless of target record access.
91. HR "Update from Employee Skills" has no groups and runs as superuser: a Reader can create qualifications.
92. Cancelled helpdesk complaint keeps Escalate to Complaint hidden.
93. Culture survey described as anonymous but Odoo records logged-in respondents.
94. [FIXED] Duplicate setting id tk_iso_quality in Settings view.
95. Spreadsheet manifest description doesn't match the chart names.
### Ch 2/4/22 Roles, settings, integrity
96. [VERIFIED] ISO Administrators who aren't Odoo Settings admins can't save Settings (ISO block hidden w/o ISO Admin; save needs base.group_system).
97. Document Controllers can't reach Document Types / Approval Routes / Import (Configuration menu Manager-only) (dup of #2).
98. After "Approved" is removed from Signature Required For, later weakening setting changes apply unsigned.
99. Changing the anchor email is not "weakening" (only clearing is): anchors can be redirected unsigned.
100. Pending settings change applies values chosen when saved, even if settings changed since.
101. "Group change" trail event is never written: role changes are not in the ISO trail.
102. Signature meaning "Authored" unused.
103. No way to lift a signature lockout early, though the message says "ask an administrator".
104. Field history level follows the user's current company, not the record's company.
105. Anchors and signature attempts not protected at database level (trail, seals, signatures are).
106. Some settings changes leave no trail entry (repeat window, deadlines, weights, threshold, switches, connections); weights not checked to sum 100 % in Settings.
### Ch 26-31 Reference
107. Moves with no button: audit programme active→draft, closed→active; MR held→scheduled; change approval→assessing.
108. Concerns and worker consultations share sequence prefix CON/%(year)s/.
109. Incident message "cannot be reported before it happened" raised when the date is in the future (wording).
110. Settings menu visible but ISO block hidden for an Odoo Settings admin who is only ISO Manager.
