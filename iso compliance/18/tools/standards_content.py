# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Clause tables of the standards data add-ons (source for build_standards_data.py).

Each clause: (number, title, documented information, guidance). Titles are the short clause titles;
untitled sub-clauses carry our own short label. Guidance is in our own words: what an auditor looks
for. The standards' requirement text is never reproduced (copyright). The 2026 editions were built
from the published scope of the revisions and must be confirmed by a lead auditor (Gate 2): every
edition ships with content_reviewed = False until then.

documented information: "-" none, "M" maintain (procedure, policy, plan), "R" retain (records).
"""

# --------------------------------------------------------------------------------------------
# ISO 9001:2015 (incl. Amd 1:2024)
# --------------------------------------------------------------------------------------------
ISO_9001_2015 = [
    ("4", "Context of the organization", "-", ""),
    ("4.1", "Understanding the organization and its context", "-",
     "Internal and external issues that affect the quality management system are known, monitored and reviewed, "
     "and you have decided whether climate change is a relevant issue."),
    ("4.2", "Understanding the needs and expectations of interested parties", "-",
     "The relevant interested parties and their relevant requirements are listed and kept up to date; "
     "climate-related requirements are considered."),
    ("4.3", "Determining the scope of the quality management system", "M",
     "A written scope names the products, services and sites covered, and justifies any requirement you do not apply."),
    ("4.4", "Quality management system and its processes", "-", ""),
    ("4.4.1", "Processes needed and their interaction", "-",
     "Processes have inputs, outputs, owners, criteria, resources, risks and measures, and their sequence and "
     "interaction are clear (process map, turtles)."),
    ("4.4.2", "Documented information for processes", "M",
     "Enough documented information exists to run the processes as planned, and records show they were."),
    ("5", "Leadership", "-", ""),
    ("5.1", "Leadership and commitment", "-", ""),
    ("5.1.1", "General", "-",
     "Top management is visibly accountable: policy and objectives fit the strategy, resources are given, "
     "results are reviewed and improvement is driven."),
    ("5.1.2", "Customer focus", "-",
     "Customer and legal requirements are met consistently, risks to conformity are addressed, and customer "
     "satisfaction is a priority."),
    ("5.2", "Policy", "-", ""),
    ("5.2.1", "Establishing the quality policy", "-",
     "The quality policy fits the purpose and context, frames the objectives and commits to meeting requirements "
     "and to continual improvement."),
    ("5.2.2", "Communicating the quality policy", "M",
     "The policy is available as documented information, communicated, understood and available to interested parties."),
    ("5.3", "Organizational roles, responsibilities and authorities", "-",
     "Responsibilities and authorities for the management system, its processes and reporting on performance are "
     "assigned and known."),
    ("6", "Planning", "-", ""),
    ("6.1", "Actions to address risks and opportunities", "-", ""),
    ("6.1.1", "Determining risks and opportunities", "-",
     "Risks and opportunities arising from context and interested parties are identified so the system achieves "
     "its results and improves."),
    ("6.1.2", "Planning actions", "-",
     "Actions proportionate to the potential impact are planned, built into the processes, and their "
     "effectiveness is evaluated."),
    ("6.2", "Quality objectives and planning to achieve them", "-", ""),
    ("6.2.1", "Establishing quality objectives", "M",
     "Measurable objectives exist at relevant functions and levels, consistent with the policy, monitored, "
     "communicated and updated."),
    ("6.2.2", "Planning to achieve objectives", "-",
     "For each objective: what will be done, resources, who is responsible, when it is done and how results are evaluated."),
    ("6.3", "Planning of changes", "-",
     "Changes to the management system are planned: purpose and consequences, integrity of the system, "
     "resources and responsibilities."),
    ("7", "Support", "-", ""),
    ("7.1", "Resources", "-", ""),
    ("7.1.1", "General", "-", "The resources needed are determined and provided, internal and from external providers."),
    ("7.1.2", "People", "-", "Enough people are available to run the system and its processes."),
    ("7.1.3", "Infrastructure", "-", "Buildings, equipment, software and transport needed for conformity are provided and maintained."),
    ("7.1.4", "Environment for the operation of processes", "-",
     "Social, psychological and physical conditions needed for conforming output are provided and maintained."),
    ("7.1.5", "Monitoring and measuring resources", "-", ""),
    ("7.1.5.1", "General", "R",
     "Monitoring and measuring resources are suitable and maintained, with records showing fitness for purpose."),
    ("7.1.5.2", "Measurement traceability", "R",
     "Measuring equipment is calibrated against traceable standards, identified, protected, and when found out of "
     "tolerance the validity of earlier results is assessed."),
    ("7.1.6", "Organizational knowledge", "-",
     "Knowledge needed for the processes is identified, kept, shared, and new knowledge obtained when needs change."),
    ("7.2", "Competence", "R",
     "Required competence is defined, people are competent through education, training or experience, actions are "
     "evaluated for effectiveness and records kept."),
    ("7.3", "Awareness", "-",
     "People know the policy, relevant objectives, their contribution and the consequences of not conforming."),
    ("7.4", "Communication", "-", "What, when, with whom, how and by whom internal and external communication happens is decided."),
    ("7.5", "Documented information", "-", ""),
    ("7.5.1", "General", "-", "The documented information required by the standard and needed for effectiveness exists."),
    ("7.5.2", "Creating and updating", "-",
     "Documents are identified, in a suitable format and reviewed and approved before use."),
    ("7.5.3", "Control of documented information", "-", ""),
    ("7.5.3.1", "Availability and protection", "-",
     "Documents are available where needed and protected from loss of confidentiality, misuse or loss of integrity."),
    ("7.5.3.2", "Distribution, storage and retention", "-",
     "Distribution, access, storage, version control, retention and disposal are controlled, including external documents."),
    ("8", "Operation", "-", ""),
    ("8.1", "Operational planning and control", "R",
     "Processes for products and services are planned with criteria, resources and controls; planned changes are "
     "controlled and outsourced processes are controlled."),
    ("8.2", "Requirements for products and services", "-", ""),
    ("8.2.1", "Customer communication", "-",
     "Customers get product information, enquiries and orders are handled, feedback and complaints are obtained, "
     "customer property and contingency actions are covered."),
    ("8.2.2", "Determining the requirements for products and services", "-",
     "Requirements, including legal ones and those you consider necessary, are defined before offering products and services."),
    ("8.2.3", "Review of the requirements for products and services", "-", ""),
    ("8.2.3.1", "Review before commitment", "-",
     "Before accepting an order, you confirm you can meet the stated, implied, legal and your own requirements; "
     "differences are resolved."),
    ("8.2.3.2", "Retaining review results", "R", "Records of the review and of new requirements are kept."),
    ("8.2.4", "Changes to requirements for products and services", "R",
     "When requirements change, documents are amended and the people concerned are told."),
    ("8.3", "Design and development of products and services", "-", ""),
    ("8.3.1", "General", "-", "A design and development process exists when you design products or services."),
    ("8.3.2", "Design and development planning", "R",
     "Stages, reviews, verification, validation, responsibilities, resources and customer involvement are planned."),
    ("8.3.3", "Design and development inputs", "R",
     "Functional, performance, legal and standards requirements and lessons from earlier designs are defined and complete."),
    ("8.3.4", "Design and development controls", "R",
     "Reviews, verification and validation are carried out and actions taken on problems found."),
    ("8.3.5", "Design and development outputs", "R",
     "Outputs meet the inputs, cover monitoring and acceptance criteria and the characteristics essential for safe use."),
    ("8.3.6", "Design and development changes", "R",
     "Design changes are identified, reviewed, controlled, authorised and their impact assessed."),
    ("8.4", "Control of externally provided processes, products and services", "-", ""),
    ("8.4.1", "General", "R",
     "Criteria to evaluate, select, monitor and re-evaluate external providers are applied and results kept."),
    ("8.4.2", "Type and extent of control", "-",
     "Controls on providers and their outputs are defined according to their effect on your conformity, including verification."),
    ("8.4.3", "Information for external providers", "-",
     "Providers receive clear requirements: products, approval, competence, interactions, controls and verification at their premises."),
    ("8.5", "Production and service provision", "-", ""),
    ("8.5.1", "Control of production and service provision", "-",
     "Work is done under controlled conditions: documented characteristics, measuring resources, competent people, "
     "validated special processes and release activities."),
    ("8.5.2", "Identification and traceability", "R",
     "Outputs are identified, their status is known and traceability is recorded where required."),
    ("8.5.3", "Property belonging to customers or external providers", "R",
     "Customer and provider property is identified, verified and protected; loss or damage is reported."),
    ("8.5.4", "Preservation", "-", "Outputs are preserved through handling, packaging, storage and transport."),
    ("8.5.5", "Post-delivery activities", "-",
     "Warranty, maintenance and other post-delivery activities meet legal requirements, risks and customer feedback."),
    ("8.5.6", "Control of changes", "R",
     "Changes to production or service provision are reviewed and controlled, with results, authorisation and actions recorded."),
    ("8.6", "Release of products and services", "R",
     "Planned checks are completed before release; records show conformity and who authorised the release."),
    ("8.7", "Control of nonconforming outputs", "-", ""),
    ("8.7.1", "Identifying and handling nonconforming outputs", "-",
     "Nonconforming outputs are identified and controlled: correction, segregation, return, suspension, customer "
     "information or concession."),
    ("8.7.2", "Records of nonconforming outputs", "R",
     "Records describe the nonconformity, actions taken, concessions obtained and who decided."),
    ("9", "Performance evaluation", "-", ""),
    ("9.1", "Monitoring, measurement, analysis and evaluation", "-", ""),
    ("9.1.1", "General", "R",
     "What is monitored and measured, methods, timing and evaluation are decided, and results are recorded."),
    ("9.1.2", "Customer satisfaction", "-", "Customers' perception of how well their needs are met is monitored and reviewed."),
    ("9.1.3", "Analysis and evaluation", "-",
     "Data is analysed to evaluate conformity, satisfaction, system performance, planning, actions on risks, "
     "providers and improvement needs."),
    ("9.2", "Internal audit", "-", ""),
    ("9.2.1", "Purpose of internal audits", "-",
     "Internal audits at planned intervals show whether the system conforms and is effectively implemented."),
    ("9.2.2", "Audit programme", "R",
     "An audit programme with frequency, methods, criteria and scope is run by objective auditors; results reach "
     "management and corrections follow."),
    ("9.3", "Management review", "-", ""),
    ("9.3.1", "General", "-", "Top management reviews the system at planned intervals for suitability, adequacy, effectiveness and alignment."),
    ("9.3.2", "Management review inputs", "-",
     "The review covers earlier actions, changes in context, performance trends, resources, risk actions and "
     "improvement opportunities."),
    ("9.3.3", "Management review outputs", "R",
     "Decisions on improvement, changes to the system and resource needs are recorded."),
    ("10", "Improvement", "-", ""),
    ("10.1", "General", "-", "Opportunities for improvement are identified and acted upon to meet requirements and enhance satisfaction."),
    ("10.2", "Nonconformity and corrective action", "-", ""),
    ("10.2.1", "Reacting and correcting", "-",
     "Nonconformities are corrected, causes found, similar cases checked, actions taken and their effectiveness reviewed."),
    ("10.2.2", "Records of nonconformities and actions", "R",
     "Records show the nature of nonconformities, actions taken and the results of corrective actions."),
    ("10.3", "Continual improvement", "-",
     "The suitability, adequacy and effectiveness of the system are continually improved, using analysis and management review."),
]

# ISO 9001:2026: same structure as 2015 except the clauses below. (number, title, doc, guidance) replaces or adds.
ISO_9001_2026_CHANGES = {
    "5.1.1": ("General", "-",
              "Top management is accountable and also promotes a quality culture and ethical behaviour, and can show "
              "how it does so."),
    "6.1.1": ("General", "-",
              "Risks and opportunities arising from context and interested parties are determined, now as two "
              "separate considerations."),
    "6.1.2": ("Actions to address risks", "-",
              "Actions on risks are planned, proportionate to their potential impact, integrated into processes and "
              "evaluated for effectiveness."),
    "6.1.3": ("Actions to address opportunities", "-",
              "Opportunities are evaluated and those pursued are planned and followed up, separately from risk treatment."),
    "6.3": ("Planning of changes", "-",
            "Changes are planned and controlled with their purpose, consequences, resources and responsibilities, "
            "and their results are reviewed."),
    "7.3": ("Awareness", "-",
            "People are aware of the policy, objectives, their contribution, the consequences of nonconformity, "
            "and the quality culture and ethical behaviour expected."),
    "9.3.2": ("Management review inputs", "-",
              "The review covers earlier actions, changes in context including climate-related issues, performance "
              "trends, resources, risk and opportunity actions and improvement."),
}
# crosswalk 2015 -> 2026: (from, to, relation, note); unlisted clauses map to the same number as "same"
ISO_9001_CROSSWALK = [
    ("5.1.1", "5.1.1", "strengthened", "Promoting quality culture and ethical behaviour is now explicit."),
    ("6.1.1", "6.1.1", "reworded", "General determination of risks and opportunities."),
    ("6.1.2", "6.1.2", "split", "Actions on risks now have their own sub-clause."),
    ("6.1.2", "6.1.3", "split", "Actions on opportunities now have their own sub-clause."),
    ("6.3", "6.3", "strengthened", "Planning of changes is expanded."),
    ("7.3", "7.3", "strengthened", "Awareness of quality culture and ethical behaviour added."),
    ("9.3.2", "9.3.2", "strengthened", "Inputs updated, including changes in climate-related issues."),
]

# --------------------------------------------------------------------------------------------
# ISO 14001:2015 (incl. Amd 1:2024)
# --------------------------------------------------------------------------------------------
ISO_14001_2015 = [
    ("4", "Context of the organization", "-", ""),
    ("4.1", "Understanding the organization and its context", "-",
     "Issues, including environmental conditions that affect or are affected by the organisation and climate change, "
     "are known and reviewed."),
    ("4.2", "Understanding the needs and expectations of interested parties", "-",
     "Relevant interested parties, their needs and which of them become compliance obligations are determined."),
    ("4.3", "Determining the scope of the environmental management system", "M",
     "The scope covers boundaries, activities, products and services, and the organisation's authority and ability to control and influence."),
    ("4.4", "Environmental management system", "-",
     "The system and its processes are established, implemented, maintained and continually improved."),
    ("5", "Leadership", "-", ""),
    ("5.1", "Leadership and commitment", "-",
     "Top management takes accountability, aligns policy and objectives with strategy, provides resources and drives improvement."),
    ("5.2", "Environmental policy", "M",
     "The policy commits to protecting the environment and preventing pollution, fulfilling compliance obligations and continual improvement."),
    ("5.3", "Organizational roles, responsibilities and authorities", "-",
     "Responsibilities for the system and for reporting environmental performance are assigned and communicated."),
    ("6", "Planning", "-", ""),
    ("6.1", "Actions to address risks and opportunities", "-", ""),
    ("6.1.1", "General", "M",
     "Risks and opportunities related to aspects, compliance obligations and context are determined, including "
     "potential emergencies."),
    ("6.1.2", "Environmental aspects", "M",
     "Aspects and impacts of activities, products and services are identified from a life-cycle perspective, "
     "and significant ones determined with criteria."),
    ("6.1.3", "Compliance obligations", "M",
     "Legal and other requirements related to the aspects are identified, accessible and applied."),
    ("6.1.4", "Planning action", "-",
     "Actions on significant aspects, compliance obligations and risks are planned, integrated and evaluated."),
    ("6.2", "Environmental objectives and planning to achieve them", "-", ""),
    ("6.2.1", "Environmental objectives", "M",
     "Measurable environmental objectives consistent with the policy are set, monitored and communicated."),
    ("6.2.2", "Planning actions to achieve environmental objectives", "-",
     "For each objective: what, resources, who, when, how results are evaluated, including indicators."),
    ("7", "Support", "-", ""),
    ("7.1", "Resources", "-", "Resources for the environmental management system are determined and provided."),
    ("7.2", "Competence", "R",
     "People whose work affects environmental performance are competent, training needs related to aspects are met, records kept."),
    ("7.3", "Awareness", "-",
     "People know the policy, significant aspects related to their work, their contribution and the consequences of not conforming."),
    ("7.4", "Communication", "-", ""),
    ("7.4.1", "General", "R", "Internal and external communication processes are set, with reliable information, considering compliance obligations."),
    ("7.4.2", "Internal communication", "-", "Relevant information is communicated internally, and people can contribute to improvement."),
    ("7.4.3", "External communication", "-", "Relevant environmental information is communicated externally as planned and as required."),
    ("7.5", "Documented information", "-", ""),
    ("7.5.1", "General", "-", "Documented information required by the standard and needed for effectiveness exists."),
    ("7.5.2", "Creating and updating", "-", "Documents are identified, in a suitable format, reviewed and approved."),
    ("7.5.3", "Control of documented information", "-",
     "Documents are available, protected, distributed, version-controlled, retained and disposed of under control."),
    ("8", "Operation", "-", ""),
    ("8.1", "Operational planning and control", "M",
     "Operating criteria control significant aspects, changes and outsourced processes, considering the life cycle "
     "(design, procurement, transport, end of life)."),
    ("8.2", "Emergency preparedness and response", "M",
     "Potential emergencies are planned for, responses tested periodically and reviewed after tests or incidents."),
    ("9", "Performance evaluation", "-", ""),
    ("9.1", "Monitoring, measurement, analysis and evaluation", "-", ""),
    ("9.1.1", "General", "R",
     "Environmental performance is monitored with calibrated equipment and indicators, evaluated and communicated."),
    ("9.1.2", "Evaluation of compliance", "R",
     "Fulfilment of compliance obligations is evaluated at set intervals and the compliance status is known."),
    ("9.2", "Internal audit", "-", ""),
    ("9.2.1", "General", "-", "Internal audits show whether the system conforms and is effectively implemented."),
    ("9.2.2", "Internal audit programme", "R", "An audit programme considering environmental importance and earlier results is run and recorded."),
    ("9.3", "Management review", "R",
     "Top management reviews the system, including compliance, significant aspects, risks, objectives and resources, and records decisions."),
    ("10", "Improvement", "-", ""),
    ("10.1", "General", "-", "Opportunities for improvement are determined to achieve the intended outcomes."),
    ("10.2", "Nonconformity and corrective action", "R",
     "Nonconformities are controlled and corrected, adverse impacts mitigated, causes removed and effectiveness reviewed."),
    ("10.3", "Continual improvement", "-", "The system is continually improved to enhance environmental performance."),
]
ISO_14001_2026_CHANGES = {
    "4.1": ("Understanding the organization and its context", "-",
            "Issues and environmental conditions such as climate change, biodiversity, pollution and resource "
            "availability are determined and reviewed."),
    "6.1.1": ("General", "M",
              "The planning of actions on aspects, compliance obligations and risks and opportunities is set out."),
    "6.1.4": ("Risks and opportunities", "M",
              "Risks and opportunities related to aspects, compliance obligations and context are determined as a "
              "separate step."),
    "6.1.5": ("Planning action", "-",
              "Actions on significant aspects, compliance obligations and risks and opportunities are planned, integrated and evaluated."),
    "6.3": ("Planning of changes", "-",
            "Changes to the environmental management system are planned and carried out in a controlled way."),
    "8.1": ("Operational planning and control", "M",
            "Operating criteria control significant aspects, planned changes and outsourced processes, with life-cycle "
            "considerations made explicit."),
}
ISO_14001_CROSSWALK = [
    ("4.1", "4.1", "strengthened", "Environmental conditions such as climate change and biodiversity are made explicit."),
    ("6.1.1", "6.1.1", "reworded", "General planning clause restructured."),
    ("6.1.1", "6.1.4", "split", "Determining risks and opportunities becomes its own sub-clause."),
    ("6.1.4", "6.1.5", "moved", "Planning action moves to 6.1.5."),
    (None, "6.3", "new", "New clause: planning of changes."),
    ("8.1", "8.1", "strengthened", "Life-cycle and change control clarified."),
]

# --------------------------------------------------------------------------------------------
# ISO 45001:2018 (incl. Amd 1:2024)
# --------------------------------------------------------------------------------------------
ISO_45001_2018 = [
    ("4", "Context of the organization", "-", ""),
    ("4.1", "Understanding the organization and its context", "-",
     "Issues that affect OH&S outcomes, including whether climate change is relevant, are determined and reviewed."),
    ("4.2", "Understanding the needs and expectations of workers and other interested parties", "-",
     "Workers' and other interested parties' needs are known, and which become legal or other requirements."),
    ("4.3", "Determining the scope of the OH&S management system", "M",
     "The scope considers work-related activities under the organisation's control or influence."),
    ("4.4", "OH&S management system", "-", "The OH&S system and its processes are established, maintained and improved."),
    ("5", "Leadership and worker participation", "-", ""),
    ("5.1", "Leadership and commitment", "-",
     "Top management takes responsibility for preventing injury and ill health, provides safe workplaces and "
     "protects workers who report incidents and hazards."),
    ("5.2", "OH&S policy", "M",
     "The policy commits to safe and healthy conditions, legal compliance, eliminating hazards, reducing risks, "
     "consultation and participation of workers."),
    ("5.3", "Organizational roles, responsibilities and authorities", "-",
     "Roles for the OH&S system are assigned and communicated at all levels; workers take responsibility for their part."),
    ("5.4", "Consultation and participation of workers", "-",
     "Non-managerial workers are consulted and participate in planning, hazard identification, actions and evaluation, "
     "and barriers to participation are removed."),
    ("6", "Planning", "-", ""),
    ("6.1", "Actions to address risks and opportunities", "-", ""),
    ("6.1.1", "General", "M",
     "Hazards, OH&S risks and opportunities, and legal requirements are considered when planning, including for changes."),
    ("6.1.2", "Hazard identification and assessment of risks and opportunities", "-", ""),
    ("6.1.2.1", "Hazard identification", "-",
     "Hazards are identified proactively from work organisation, routine and non-routine activities, past incidents, "
     "people, situations and changes."),
    ("6.1.2.2", "Assessment of OH&S risks and other risks to the OH&S management system", "M",
     "OH&S risks from identified hazards and other risks to the system are assessed with defined methods and criteria."),
    ("6.1.2.3", "Assessment of OH&S opportunities and other opportunities", "-",
     "Opportunities to improve OH&S performance and the system are assessed, including adapting work to workers."),
    ("6.1.3", "Determination of legal requirements and other requirements", "M",
     "Applicable legal and other requirements are determined, kept up to date and applied."),
    ("6.1.4", "Planning action", "-",
     "Actions on risks, opportunities, legal requirements and emergencies are planned using the hierarchy of controls."),
    ("6.2", "OH&S objectives and planning to achieve them", "-", ""),
    ("6.2.1", "OH&S objectives", "-",
     "Measurable OH&S objectives consistent with the policy are set, considering consultation with workers."),
    ("6.2.2", "Planning to achieve OH&S objectives", "M",
     "For each objective: what, resources, who, when, how results are evaluated, including indicators."),
    ("7", "Support", "-", ""),
    ("7.1", "Resources", "-", "Resources for the OH&S management system are determined and provided."),
    ("7.2", "Competence", "R",
     "Workers are competent, including in hazard identification; training effectiveness is evaluated and records kept."),
    ("7.3", "Awareness", "-",
     "Workers know the policy, their contribution, hazards and risks of their work, and that they can remove "
     "themselves from serious danger."),
    ("7.4", "Communication", "-", ""),
    ("7.4.1", "General", "R", "Communication processes consider diversity (language, literacy, disability) and contractors and visitors."),
    ("7.4.2", "Internal communication", "-", "OH&S information reaches all levels and workers can contribute to improvement."),
    ("7.4.3", "External communication", "-", "Relevant OH&S information is communicated to external parties as planned and required."),
    ("7.5", "Documented information", "-", ""),
    ("7.5.1", "General", "-", "Documented information required by the standard and needed for effectiveness exists."),
    ("7.5.2", "Creating and updating", "-", "Documents are identified, in a suitable format, reviewed and approved."),
    ("7.5.3", "Control of documented information", "-",
     "Documents are available, protected, distributed, version-controlled, retained and disposed of under control."),
    ("8", "Operation", "-", ""),
    ("8.1", "Operational planning and control", "-", ""),
    ("8.1.1", "General", "M",
     "Processes are planned and controlled with criteria, and work is adapted to workers; in multi-employer "
     "workplaces OH&S is coordinated."),
    ("8.1.2", "Eliminating hazards and reducing OH&S risks", "-",
     "The hierarchy of controls is applied: eliminate, substitute, engineering, administrative controls, then PPE."),
    ("8.1.3", "Management of change", "-",
     "Temporary and permanent changes that affect OH&S are controlled and their consequences reviewed."),
    ("8.1.4", "Procurement", "-", ""),
    ("8.1.4.1", "General", "-", "Purchased products and services meet OH&S requirements."),
    ("8.1.4.2", "Contractors", "-",
     "Hazards and risks from contractors' activities are identified and controlled, with OH&S criteria for selecting contractors."),
    ("8.1.4.3", "Outsourcing", "-", "Outsourced functions and processes are controlled and consistent with legal requirements."),
    ("8.2", "Emergency preparedness and response", "M",
     "Responses to potential emergencies are planned, trained, tested, evaluated and communicated, including first aid."),
    ("9", "Performance evaluation", "-", ""),
    ("9.1", "Monitoring, measurement, analysis and performance evaluation", "-", ""),
    ("9.1.1", "General", "R",
     "OH&S performance, legal compliance, hazards, objectives and controls are monitored with calibrated equipment and evaluated."),
    ("9.1.2", "Evaluation of compliance", "R",
     "Fulfilment of legal and other requirements is evaluated at set intervals and the compliance status is known."),
    ("9.2", "Internal audit", "-", ""),
    ("9.2.1", "General", "-", "Internal audits show whether the system conforms and is effectively implemented."),
    ("9.2.2", "Internal audit programme", "R",
     "An audit programme is run objectively, results reach workers and their representatives, and nonconformities are acted on."),
    ("9.3", "Management review", "R",
     "Top management reviews the system, including incidents, consultation results and risks, and records decisions."),
    ("10", "Improvement", "-", ""),
    ("10.1", "General", "-", "Opportunities for improvement are determined to achieve the intended outcomes."),
    ("10.2", "Incident, nonconformity and corrective action", "R",
     "Incidents and nonconformities are reported, investigated with workers' participation, causes removed and "
     "actions reviewed."),
    ("10.3", "Continual improvement", "-", "OH&S performance and the system are continually improved, with worker participation."),
]

# Harmonized Structure references: clauses whose number is a common HS clause (4.1 ... 10.3) get it as hs_ref;
# their sub-clauses inherit the parent's. Discipline-specific clauses (9001 8.2-8.7) get none.
HS_CLAUSES = {
    "4.1", "4.2", "4.3", "4.4", "5.1", "5.2", "5.3", "6.1", "6.2", "6.3", "7.1", "7.2", "7.3", "7.4", "7.5",
    "8.1", "9.1", "9.2", "9.3", "10.1", "10.2", "10.3",
}

STANDARDS = {
    "9001": {
        "title": "Quality management systems",
        "family": "quality",
        "sequence": 10,
        "editions": [
            {"year": 2015, "status": "superseded", "published": "2015-09-15", "amendment": "incl. Amd 1:2024 (climate change)",
             "clauses": ISO_9001_2015},
            {"year": 2026, "status": "current", "published": "2026-09-16", "transition_ends": "2029-09-16",
             "base": ISO_9001_2015, "changes": ISO_9001_2026_CHANGES, "add": ["6.1.3"],
             "crosswalk_from": 2015, "crosswalk": ISO_9001_CROSSWALK,
             "note": "Transition period expected to be three years; confirm with your certification body."},
        ],
    },
    "14001": {
        "title": "Environmental management systems",
        "family": "environment",
        "sequence": 20,
        "editions": [
            {"year": 2015, "status": "superseded", "published": "2015-09-15", "amendment": "incl. Amd 1:2024 (climate change)",
             "clauses": ISO_14001_2015},
            {"year": 2026, "status": "current", "published": "2026-04-15", "transition_ends": "2029-04-15",
             "base": ISO_14001_2015, "changes": ISO_14001_2026_CHANGES, "add": ["6.1.5", "6.3"],
             "crosswalk_from": 2015, "crosswalk": ISO_14001_CROSSWALK,
             "note": "Transition period expected to be three years; confirm with your certification body."},
        ],
    },
    "45001": {
        "title": "Occupational health and safety management systems",
        "family": "ohs",
        "sequence": 30,
        "editions": [
            {"year": 2018, "status": "current", "published": "2018-03-12", "amendment": "incl. Amd 1:2024 (climate change)",
             "clauses": ISO_45001_2018},
            {"year": 2027, "status": "draft", "clauses": [],
             "note": "Under revision. Clauses and crosswalk are loaded when the new edition is published."},
        ],
    },
}
