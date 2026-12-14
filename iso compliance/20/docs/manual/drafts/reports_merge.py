"""Merge the printed-reports draft (manual 1.4.0): edits E1-E21 and the new Chapter 25. Run once from docs/manual."""
import sys

P = "ISO_Compliance_User_Manual.md"
s = open(P, encoding="utf-8").read()


def rep(old, new):
    global s
    assert s.count(old) == 1, f"{s.count(old)}x: {old[:100]!r}"
    s = s.replace(old, new)


SIGN = "the sign-off block (Chapter 25)"

# E1
rep("""**Result.** A PDF named *Readiness - ISO 9001:2015 · YourCompany* with the status and certificate number, the four counts
and the percentage, the scope, the climate determination and one row per clause of the edition in force: number, title,
owner, evidence count, readiness, and the justification of an exclusion or the notes.""",
    f"""**Result.** A PDF named *Readiness - ISO 9001:2015 · YourCompany* downloads. It holds the status; the percentage and the
four counts (**Ready**, **Partial**, **Gaps**, **Not applicable**); the company, owner, certificate number, certification
body, certificate expiry and next surveillance audit; a warning when the clause titles of the edition are not yet
confirmed by a lead auditor; **1 Scope and context**, with the climate change determination when one is recorded;
**2 Clause by clause**, one row per clause of the edition in force: number, title, owner, evidence count, readiness, and
the justification of an exclusion or the notes; and {SIGN}.""")
# E2
rep("""**Result.** A PDF named *Transition gap - TRA/…* with the editions, deadline and progress, and one row per line: new
clause, old clause, change, what changed, our finding, owner, due date and status.""",
    f"""**Result.** A PDF named *Transition gap - TRA/…* downloads. It holds the progress, the number of clauses changed and still
open, and the deadline; the company, owner and both editions; a warning when the crosswalk of the new edition is not yet
confirmed by a lead auditor; one row per line: new clause, old clause, change, what changed, our finding, owner, due date
and status; and {SIGN}.""")
# E3, E4
rep("""**Result.** A PDF named *Risk register - company* downloads. It holds two heatmaps, **Inherent** and **Residual**, with""",
    """**Result.** A PDF named *Risk register - company* downloads, in landscape. It starts with the number of open risks, of
critical, high, and medium / low risks, and of open opportunities. It then holds two heatmaps, **Inherent** and
**Residual**, with""")
rep("opportunities, are left out.", "opportunities, are left out. The register has no sign-off block.")
# E5, E6
rep("""| **Controlled Print** | **Print** on the version, or **Print** menu of the version | *number Rev N* | A header with number, title, revision, effective date and status; the content (or the file name and checksum); a **Review and approval** table of every signature: **Meaning**, **Signed by**, **When (UTC)**, **Reason**, **Valid** (*Yes* or *BROKEN*) |""",
    """| **Controlled Print** | **Print** on the version, or **Print** menu of the version | *number Rev N* | The title, document type and status; **Number**, **Revision**, **Effective from**, **Owner**, **Author** and **Reviewer**; what changed in this revision; the content (or the attached file name and checksum); a **Sign-off** table of every signature: **Meaning**, **Signed by**, **When (UTC)**, **Reason**, **Method**, **Valid** (*Yes* or *BROKEN*), or, before anyone signs, empty **Prepared by**, **Reviewed by** and **Approved by** boxes |""")
rep("""| **Document Change History** | **Change History** on the document, or **Print** menu of the document | *History - number* | Type, owner, next review; per revision: **Rev.**, **What changed**, **Author**, **Reviewer**, **Effective**, **Status**, **Read** (confirmed / total) |""",
    """| **Document Change History** | **Change History** on the document, or **Print** menu of the document | *History - number* | The number of revisions, current revision, effective date and **Read** (%); type, owner, process, next review; per revision: **Rev.**, **What changed**, **Author**, **Reviewer**, **Effective**, **Status**, **Read** (confirmed / total). No sign-off block |""")
# E7, E8
rep("""The controlled print of an effective version says *Controlled when viewed in the system. Uncontrolled when printed: check
the revision before use.* Any other status prints in red *UNCONTROLLED COPY: this version is not in force.*""",
    """The controlled print of an effective version says *Controlled when viewed in the system. Check the revision before use.*,
and its footer says *CONTROLLED COPY · valid only while this revision is effective.* A version in any other status prints a
**Not in force** box with *UNCONTROLLED COPY: this version is not in force.*, and its footer says *Uncontrolled when
printed: check the current version in ISO Compliance.*""")
rep("capture: Header table, the controlled-copy notice, the content and the Review and approval table",
    "capture: The page header, the facts table, the controlled-copy notice, the content and the Sign-off table")
# E9
rep("""**Result.** A PDF named *Competence matrix* downloads, with one table per role: **Person**, **Competence**, **Needed**,
**Held**, **Expires** and **Status**.""",
    """**Result.** A PDF downloads, in landscape, named *Competence matrix* for one role and *Competence Matrix* for several. It
starts with the number of roles, people, requirements met, expiring and gaps. Then each role has a numbered section with
its description and a table: **Person**, **Competence** (*Optional* under a competence that is not mandatory), **Needed**,
**Held**, **Expires** and **Status**. It has no sign-off block.""")
# E10, E11
rep("list) prints a PDF named *Calibration log - CAL-001* with:", "list) prints a PDF named *Calibration log - WG-001* with:")
rep("""- the equipment, tolerance, interval, next due date and status;
- every confirmed calibration in date order: reference, date, laboratory or person, certificate, error as found and as left,
  result;
- if any, the out-of-tolerance assessments: reference, window, measurements affected, decision and reasoning.""",
    f"""- the tolerance, interval, last calibration, next due date and the number of out-of-tolerance assessments;
- the equipment ID, status, serial number, location, range, uncertainty, responsible and process;
- every confirmed calibration in date order: reference, date, laboratory or person, certificate (with what it is traceable
  to), error as found and as left, result; or *No calibration yet*;
- if any, the out-of-tolerance assessments: reference, period of use, measurements affected, decision and reasoning, status;
- {SIGN}.""")
# E12
rep("""**Result.** A PDF named *NCR - Reference* downloads. It holds: status, severity (with "(raised: repeat)" when raised),
source, type, detection, responsible, process, customer or supplier, item and quantity, **Repeat of**; what was found;
the containment and who verified it; the dispositions with who approved them; the root cause analysis in full (or the
reason why none was made); the actions with their result; the cost of quality (only for Top Management and Managers);
and the signatures with their validity.""",
    """**Result.** A PDF named *NCR - Reference* downloads. It holds: status; severity (with *Raised: it came back* when raised),
quantity affected, containment (*Verified* or *Open*), actions effective and cost of quality; source, type, detection,
responsible, process, customer or supplier, item, **Repeat of**; then numbered sections: **What was found**;
**Containment** and who verified it; **Disposition of the product** with who approved it (only when there are
dispositions); **Root cause**, the root cause analysis in full (or the reason why none was made); **Actions** with their
result; then the cost of quality total; and the sign-off block with the signatures and their validity. The cost of quality
prints only for Top Management, Managers and Administrators.""")
# E13
rep("""**Result.** A PDF named *RCA - Reference* downloads: what it is for, the method, lead, team, problem, the 5 Whys and
fishbone lines with category, verified, root cause and evidence, the Is / Is not table when used, and the root cause
with its category. The same block is printed inside the Nonconformity Report.""",
    """**Result.** A PDF named *RCA - Reference* downloads. It starts with the method, the number of causes examined, the root
causes verified and whether the root cause is stated; then what it is for and the status. **1 Analysis** holds the
method, lead, team, problem, the 5 Whys and fishbone lines with category, verified, root cause and evidence, the
Is / Is not table when used, and the root cause with its category. The same block is printed inside the Nonconformity
Report. An 8D analysis adds **2 Actions and closure**: permanent actions, implementation and validation, prevent
recurrence, team recognition. The PDF ends with the sign-off block.""")
# E14
rep("""**Result.** A PDF named *Action - Reference*, titled with the type and reference, downloads. When the root cause
analysis of the linked nonconformity, complaint or supplier action uses 8D, it starts with a D1 to D8 table (team,
problem, containment, root cause, permanent actions, implementation and validation, prevention, recognition). It then
shows status and iteration, owner, what it is for, due, implemented and check dates, what is done, the effectiveness
criterion, target and measured value, the result, the earlier checks that failed and the signatures.""",
    """**Result.** A PDF named *Action - Reference*, titled *Corrective Action Report* with the reference and title, downloads.
It starts with the type of action, the due date (*Overdue* when late), the iteration, the measured value against the
target (when the action has a target) and the effectiveness; then owner, what it is for, process, due, implemented and
check dates. Numbered sections follow: **Team and problem** and **Containment** (from the linked nonconformity and its
root cause analysis, when there are any), **Root cause**, **What is done**, **Effectiveness check** with the criterion,
target, measured value and result, and the earlier checks that failed. When the root cause analysis of the linked
nonconformity, complaint or supplier action uses 8D, **What is done** adds the permanent actions and their validation,
and a last section **Prevent recurrence and closure** holds the prevention and team recognition. The PDF ends with the
sign-off block.""")
# E15
rep("""- the status (and *critical supplier*), **Re-evaluate By**, **Approved For** and **Conditions**;
- the last score and grade, and the number of nonconformities and SCARs;
- the finished evaluations, the certificates and the corrective action requests (a section with nothing to list is left
  out, title included);
- the signatures.""",
    """- the last score and grade, the number of finished evaluations, valid certificates out of all, nonconformities and SCARs;
- the status (and *critical supplier*), **Re-evaluate By**, responsible, last evaluated, **Approved For**, **Conditions**
  and **Reason**;
- **Latest scores**: quality, delivery and responsiveness with score, weight and points, the total with its grade, and
  the comments of the last evaluation;
- **Evaluation history**, **Certificates**, the supplier's **Nonconformities** and **Corrective action requests** (a
  section with nothing to list is left out, title included);
- the sign-off block with the signatures.""")
# E16
rep("""**Result.** A PDF *Environmental aspects register* downloads. It explains the significance rule with the company's threshold,
then lists the aspects, significant ones first and then by score, with the columns **Ref.**, **Activity**, **Aspect**,
**Impact** (category and description), **Condition**, **Stage**, **S**, **F**, **Score**, **Significant** (*Yes* with the
reasons, or *No*) and **Controls** (text and control documents).""",
    """**Result.** A PDF downloads, in landscape, named *Environmental Aspects Register* (*Environmental aspects register* for a
single aspect). It starts with the number of aspects, significant aspects, abnormal or emergency aspects, and the
significance threshold (of 25). It explains the significance rule with the company's threshold, then lists the aspects,
significant ones first and then by score, with the columns **Ref.**, **Activity**, **Aspect**, **Impact** (category and
description), **Condition**, **Stage**, **Severity**, **Frequency**, **Score**, **Significant** (*Yes* with the reasons,
or *No*) and **Controls** (text and control documents). It has no sign-off block.""")
# E17, E18
rep("""| **Audit Plan** (*Audit plan - AUD/…*) | **Audit Plan**, any status | Type and party, dates, standard, lead auditor, scope, processes, criteria (the criteria clauses, else the checklist); the team with role, **Independent** (*Yes* or *NO*) and **Qualified**; the timetable from the **Plan** tab; the checklist with clause, question, process and auditee |""",
    """| **Audit Plan** (*Audit plan - AUD/…*) | **Audit Plan**, any status | The number of checklist questions, processes audited, team members and independent auditors; type and party, dates, standard, lead auditor, processes, criteria (the criteria clauses, else the checklist); **1 Scope**; **2 Audit team** with role, **Independent** (*Yes* or *NO*) and **Qualified**; **3 Timetable** from the **Plan** tab; **4 Checklist** with clause, question, process and auditee; the sign-off block (empty boxes until the audit report is signed) |""")
rep("""| **Audit Report** (*Audit report - AUD/…*) | **Audit Report**, in **Reporting** or **Closed** | Status, compliance (% of the number of questions), opening and closing meetings, team, scope; the conclusion; the findings, majors first, with their NCR; the checklist results with score and evidence seen; the signatures |""",
    """| **Audit Report** (*Audit report - AUD/…*) | **Audit Report**, in **Reporting** or **Closed** | Status; compliance (% of the number of questions), questions scored, compliant, observations, nonconformities and findings raised; type and party, standard, opening and closing meetings, team; **1 Scope**; **2 Conclusion**; **3 Findings**, majors first, with clause, evidence and their NCR; **4 Checklist results** with score and evidence seen; the sign-off block with the signatures |""")
# E19
rep("""**Result.** The PDF *Management review - MR/…* opens. It holds the period, meeting, chair, attendees, status and KPI
snapshot; the inputs with **From the System** and **Discussion**; the KPI table; the decisions with kind, owner, due date
and follow-up; the conclusion; and the signatures.""",
    """**Result.** The PDF *Management review - MR/…* opens. It holds the status and the number of inputs discussed, decisions,
decisions done and attendees; the period, meeting, chair, KPI snapshot, attendees and standards; **1 Inputs** with
**From the System** and **Discussion**; when the review has a KPI snapshot, **2 KPIs at the review**, a table with
**KPI**, **Period**, **Value**, **Target** and *On target* or *Off target*; **Decisions** with kind, owner, due date,
follow-up and *Done* or *Open*; **Conclusion**; and the sign-off block with the signatures.""")

# E20: the trail extract, before 22.10
E20 = """### Procedure: print a trail extract

**Purpose.** Give an auditor a printed, readable extract of the trail, for example the history of one record.

**Navigation.** `ISO Compliance ▸ Reporting ▸ Audit Trail`

**Before you begin.** You need the **Auditor**, **Manager** or **Administrator** role.

**Steps**

1. Search and filter the entries you want, as in the previous procedure.
2. Tick the entries to print. To take every entry shown, tick the box in the list header.
3. Click **Print ▸ Audit Trail Extract**.

**Result.** A PDF in landscape downloads, named *Audit Trail Extract* (*Audit trail extract* for a single entry). The page
header shows the range of entry numbers as the reference, and *Verified* or *Not verified* as the status. The first page
names the company, the number of entries and their first and last time (UTC), and shows *Integrity check passed* or
*Integrity check not passed*. It shows the number of entries, of sealed entries and of users, the result and date of the
last integrity check, the last seal of the chain and its fingerprint. Then comes one row per entry, oldest first:
**#**, **When (UTC)**, **User**, **Record** (its name and kind), **Event**, **Details and entry fingerprint** and **Seal**.
The details print in plain words, field label and value, for example *Status: Open → Closed* and *Reason: …*; after six
lines the rest is counted as *and N more*.

> [!NOTE] The integrity result on the extract is the company's last check (section 22.10), not a new check of the printed
> entries. Run **Verify Now** first when the auditor needs a fresh result.

![FIG-22-12] caption: A printed trail extract | shoot: Screenshot the first page of the Audit Trail Extract PDF | nav: ISO Compliance ▸ Reporting ▸ Audit Trail ▸ search Model tk.iso.complaint and its Record ID ▸ select all ▸ Print ▸ Audit Trail Extract | capture: The header with the entry range and Verified, the counts, the seal fingerprint and the entries with their plain-word details | data: Demo complaint "Paint damage on 6 frames", after Verify Now in Settings

"""
rep("## 22.10 Seals and the nightly check", E20 + "## 22.10 Seals and the nightly check")

# E21: Appendix B
i = s.index("| Disposal requests | The form has no button")
j = s.index("\n", i) + 1
s = s[:j] + "| Arabic reports | The PDF reports print in Arabic, but they are not fully laid out for reading right to left: some text stays aligned to the left | None at present; the screens are right to left |\n" + s[j:]

# Chapter 25
CH25 = open("drafts/chapter25.md", encoding="utf-8").read().strip() + "\n\n"
k = s.index("{{PART|X|Reference|")
k = s.index("\n", k) + 1
s = s[:k] + "\n" + CH25 + s[k:].lstrip("\n")
open(P, "w", encoding="utf-8").write(s)
print("merged")
