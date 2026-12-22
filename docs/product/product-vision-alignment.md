# Forge product vision and scope alignment

Discussion draft for the CEO meeting, prepared 2026-12-17. The interpretation and recommendations below are proposals for agreement. The PRD is v0.1 and still records pending CEO alignment and customer validation.

## Opening the discussion

“My vision is for Forge to give OEMs visibility into the vision systems they deploy across customer factories. It would collect model and system telemetry, highlight drift or degradation, and give engineers the evidence to decide what needs attention. Over time, that could become an analytics pipeline and dashboard covering hundreds or thousands of deployed models. The current PRD starts with a narrower diagnostic workflow. I want us to agree whether that pilot is our first step toward the same product, who receives the value first, which boundaries we want, and what evidence would justify building further.”

## Why should anyone care about Forge?

An OEM engineer gets a call from a factory. The line is still running, but the inspection is rejecting more parts than usual. The engineer needs to decide whether to ask someone to check the camera, investigate the model, or escalate to field service. By the time they look, the problem may have passed. Forge could give them a record of what changed while it was happening, so they can make that call with evidence.

**The moment that could make someone lean in.** In a pilot, put one real support case on screen. Start with the OEM's existing alert. Then reveal what Forge could add. At one inspection point, rejects rose as the image gradually lost sharpness. The engineer can see the two changes on the same timeline and ask the factory to check the optics. The evidence supports that next step. A site check establishes whether it was fogging, vibration, or another cause. This is a proposed demonstration to validate with a customer and authorized evidence. [Pilot incident and buyer value](product-decisions.md#pd-002--pilot-incident-and-buyer-value)

There is room for wonder in making a fleeting physical change visible from a distance. At fleet scale, the bigger moment would be spotting a similar pattern across several installations early enough to help another factory. For the first pilot, the bar is that an engineer recognizes a case they struggle with and can name a diagnostic step they could skip or a better first action they could take. Faster correct diagnosis is the PRD's primary proposed measure. [PRD success criteria](../../specs/001-forge-product-requirements/spec.md#success-criteria-mandatory)

**Questions to open with**

- What would an OEM engineer wish they could see again after a difficult support call?
- What can their current tools already tell them, and what could Forge reveal that would change the next action?
- Which real incident would make a customer say, “Can we try this on our line?” Who can bring us that case and tell us what would earn a paid pilot?

## 1. What is Forge?

**My reading of the PRD.** Forge is an observability and diagnostic layer for deployed industrial computer vision. It observes an existing inspection system, identifies an agreed degradation or fault, preserves relevant context, and delivers actionable incident information into the OEM's service workflow. Its first proposed customer outcome is a faster correct diagnosis. Factory responders coordinate corrective action and verify valid inspection recovery. [PRD, user stories and FR-001–FR-007](../../specs/001-forge-product-requirements/spec.md)

**The broader vision to align.** Forge could become a fleet analytics platform for OEMs operating many vision deployments across customer factories, with a possible direct-factory offering. Model behavior, image quality, hardware health, and monitoring freshness would help responders find affected deployments, investigate changes, and prioritize intervention. An analytics pipeline could deliver this information to customer tools, while a Forge dashboard could support fleet investigation and comparison. Hundreds or thousands of models is the scale ambition raised for this discussion. Capacity at that scale is still to be defined and validated.

The CEO pitch supports live inference monitoring, drift and degradation detection, an OEM fleet control plane, and SLA reporting. The current PRD concentrates on one diagnostic use case and proposes using the OEM's existing incident tools for the first pilot. Its customer-facing Forge dashboard and long-term trend analysis are deferred scope choices. [CEO pitch, slides 4–5](forge-ceo-pitch.md) · [PRD, assumptions](../../specs/001-forge-product-requirements/spec.md#assumptions)

**Decision for the CEO.** Is remote incident diagnosis the initial commercial use case for the fleet analytics vision? Or do we intend Forge to remain a focused diagnostics service? If fleet analytics is the destination, which customer decision will require a Forge dashboard, and when?

“Drift” also needs an agreed operational meaning. A change in input images, model outputs, lighting, or hardware behavior can provide a warning. Establishing that model accuracy has deteriorated requires suitable inspection outcomes or labels. Decide which changes the first product detects, the evidence supporting each alert, and how it expresses uncertainty. [PRD, FR-002 and success criteria](../../specs/001-forge-product-requirements/spec.md)

## 2. Who is it for?

The preferred first buyer is an OEM or systems integrator service organization supporting existing AI inspection installations. Remote support and field-service engineers use the diagnostic context. The factory supplies the operating environment and the people who can inspect equipment, take corrective action, and confirm recovery. Budget authority and the first reference customer remain open. [PRD, target customer](../../specs/001-forge-product-requirements/spec.md)

Direct factory sales remain a possible route. A factory could buy the same monitoring capability for its own installations, but that could change installation responsibility, the primary interface, support ownership, and the buying process. The existing decision log explicitly keeps this route open. [PD-001](product-decisions.md#pd-001--initial-buyer-and-customer-profile)

**Decision for the CEO.** Do we start through OEMs while preserving a direct-factory option, or make an explicit channel commitment? Who pays, who uses the product daily, and who has authority to act on its findings? Separately, does Forge deliver information to OEM tools, factory tools, a Forge dashboard, or some agreed combination?

## 3. What is outside Forge's scope?

The following boundaries come from the PRD's proposed pilot assumptions. Their duration needs agreement. A pilot exclusion does not establish a permanent product boundary. [PRD, assumptions](../../specs/001-forge-product-requirements/spec.md#assumptions)

| Candidate boundary | Current PRD position | Decision to make together |
| --- | --- | --- |
| Building, training, or replacing the customer's inspection models | Model changes, retraining, and pipeline replacement are outside the proposed pilot. | Does Forge remain focused on monitoring and diagnosis as the fleet product grows? Would it ever recommend model changes, and who would execute them? |
| Automatically stopping, restarting, or controlling the production line | Automated physical intervention is outside the proposed pilot. Recovery is verified by a designated human. | Should Forge always inform a responder, or could approved control integrations become a later product? |
| Replacing the customer's incident-management workflow | The pilot uses the OEM's existing tools for routing, acknowledgement, and recovery verification. | Is a future Forge dashboard for analytics and investigation, or will Forge also own incident coordination and closure? |
| Owning and repairing factory or OEM infrastructure | Customer infrastructure ownership and repair are outside the proposed pilot. | What installation, monitoring, and support responsibilities does Forge accept, including when Forge itself becomes unavailable? |
| Delivering the complete fleet platform in the first pilot | Fleet control, SLA reporting, trend analysis, and fully air-gapped support are deferred unless an approved pilot requires them. | Which are committed product directions, which need customer evidence, and what unlocks each investment? |

**Direct-to-factory positioning needs its own decision.** The earlier factory-facing dashboard concept may become a direct offering, an OEM-provided interface, an internal demonstration, or a prototype from which selected capabilities carry forward. Agree on its intended role before treating the original build as the product definition. Neither the existing UI nor the current preference for OEMs settles this question. [PD-001](product-decisions.md#pd-001--initial-buyer-and-customer-profile) · [PD-006](product-decisions.md#pd-006--oem-workflow-and-forge-interfaces)

## 4. What does done look like?

**For the first accepted pilot**, an OEM engineer can use Forge's delivered context to correctly diagnose a customer-agreed incident faster than with the current workflow, under agreed production and data constraints. Delivery, human acknowledgement, and human verification of recovery have accountable owners. The buyer can judge whether the measured benefit warrants production use. The PRD supplies this measurement approach but leaves numeric acceptance thresholds open. [PRD, SC-001–SC-004](../../specs/001-forge-product-requirements/spec.md#success-criteria-mandatory)

| Acceptance area | Evidence required to call the pilot done |
| --- | --- |
| Diagnostic value | A documented baseline and matched exercises show the buyer-agreed improvement in time to correct diagnosis. Record which evidence changed the engineer's decision. |
| Detection quality | Normal operation, the selected fault, recurrence, and recovery are exercised. Missed faults, false alerts, duplicates, and stale notifications meet agreed limits. |
| Actionable handoff | The selected destination receives the affected inspection point, occurrence time, evidence, and uncertainty. Receipt, human acknowledgement, and verified recovery can be distinguished. |
| Production fit | The integration operates under representative load within agreed resource and latency limits, with a safe way to disable it. |
| Reliability and evidence access | Input loss and destination interruption produce the agreed health and delivery behavior. Capture, access, transfer, retention, and deletion follow the site's agreed boundaries. |
| Commercial acceptance | A named buyer and technical owner review the evidence and make a recorded conversion or further-validation decision. |

**For the broader fleet product**, the proposed completion criteria expand. An OEM can onboard additional deployments repeatably, associate telemetry with customer, site, inspection point, model, and version, find changes against an appropriate baseline, and investigate or route an issue to its owner. Customer access stays separated and monitoring health remains visible. The agreed analytics interface supports a real operational decision. Sustained and burst workloads are validated at the committed fleet size. These are proposed criteria for the vision, requiring CEO and customer agreement.

Define capacity in deployed model instances, cameras, sites, telemetry frequency, and evidence volume. A model reused across hundreds of cameras creates a different workload from hundreds of model types. Agree on those units before making a scale promise.

**Decision for the CEO.** Which pilot outcomes authorize production use, which evidence authorizes expansion, and which capabilities must exist before calling Forge a fleet analytics product?

## 5. What is the smallest possible version that proves it?

**Proposed scope.** One cooperating OEM, one authorized factory environment, one representative inspection point, one costly fault class, and one destination in the OEM's existing workflow. This is a minimum learning exercise for discussion. The commercial pilot footprint is a separate agreement.

1. Select a real support incident where current tools left a diagnostic gap. Document the current response and the evidence the engineer lacked.
2. Attach Forge to the existing inspection pipeline and collect the minimum authorized model, image-quality, and system context needed for that fault.
3. Exercise normal operation and the fault. Deliver a structured event with the affected point, timing, useful evidence, and an appropriately qualified explanation.
4. Have an engineer diagnose the incident through the existing workflow. Record receipt, acknowledgement, corrective action, and human verification of valid inspection recovery.
5. Exercise a recurrence, a temporary destination outage, and unavailable input. Show the agreed handling of ongoing, cleared, and uncertain incidents and lost monitoring visibility.
6. Compare matched exercises with and without Forge. Evaluate diagnosis improvement, alert quality, production impact, and the customer's willingness to continue against criteria agreed before the exercise.

A small internal view can support the exercise if needed. A customer dashboard belongs in this minimum version when the selected customer action requires it. The test should establish that the evidence changes a responder's decision and that attaching Forge is feasible in a representative installation.

This exercise can prove diagnostic value and an initial integration. The wider analytics vision needs a subsequent test across multiple deployments, with useful baselines and enough history to evaluate change detection, fleet prioritization, and investigation. Fleet-scale capacity and model-quality drift detection require their own evidence.

## Decisions to record before closing the meeting

- The agreed product definition and whether fleet analytics is the destination.
- The first buyer, primary user, and position on a future direct-factory route.
- The first customer action Forge must improve and its delivery interface.
- Pilot exclusions and any boundaries intended to apply longer term.
- The smallest proof, acceptance measures, owners, and criteria for expansion.

Record actual agreements and unresolved questions in the [product decision log](product-decisions.md). Reflect approved changes in the [product brief](product-brief.md) and [PRD](../../specs/001-forge-product-requirements/spec.md). This discussion draft supplies proposed answers and meeting prompts for those decisions.
