# Feature Specification: Forge Product Requirements Document v0.1

**Feature Branch**: Current branch (Spec Kit is tracking the feature by directory)  
**Created**: 2026-12-13  
**Status**: v0.1, based on the user-approved product brief. CEO alignment and customer validation are pending.  
**Input**: [Approved product brief](../../docs/product/product-brief.md) · [CEO pitch](../../docs/product/forge-ceo-pitch.md) · [Product decision log](../../docs/product/product-decisions.md)

**Product direction.** Forge’s long-term goal is to prevent vision-driven downtime in manufacturing. The CEO’s proposed entry point is remote diagnostics and incident forensics for deployed AI inspection systems supported under service-level agreements. The proposed path is a paid pilot, conversion to production, then fleet expansion. Earlier detection, fleet monitoring, SLA reporting, and restricted deployment are strategic directions in the pitch. [CEO pitch, slides 1, 4–6, and 8](../../docs/product/forge-ceo-pitch.md)

**Target customer.** The preferred first buyer is an original equipment manufacturer (OEM) or systems integrator’s service organization, with a factory that already uses AI quality inspection as the pilot site. The service lead is the proposed sponsor, remote support and field service are the primary OEM users, and factory responders own physical intervention. The Netherlands is the CEO’s proposed first market. The launch geography, reference customer, budget owner, and specific site remain open. [PD-001](../../docs/product/product-decisions.md#pd-001--initial-buyer-and-customer-profile)

**Customer problem and differentiation.** A worthwhile pilot should establish where the existing workflow leaves an OEM engineer unable to explain an inspection failure quickly and what evidence from Forge changes the engineer’s next action. Local incident evidence and hardware or environmental context are pitched differentiators. Straightforward obstruction may already be detectable in the customer’s pipeline. A controlled obstruction can demonstrate the workflow. Fogging, blur, color shifts, and faulty feeds are discovery examples. The primary paid-pilot incident and the incremental value over incumbent tools still need validation. [PD-002](../../docs/product/product-decisions.md#pd-002--pilot-incident-and-buyer-value)

## User Scenarios & Testing *(mandatory)*

The scenarios describe the proposed pilot for v0.1 review. Priorities reflect the discovery sequence and carry no commercial commitment.

### User Story 1 - Diagnose an inspection incident (Priority: P1)

As an OEM support engineer, I need diagnostic context in my existing tools so I can identify the cause of an unreliable inspection and decide what to do next.

**Why this priority**: Faster correct diagnosis is the outcome agreed in discovery for evaluating the pilot.

**Independent Test**: Run an agreed controlled incident through a representative existing inspection setup and ask an OEM engineer to identify the cause using the delivered diagnostic context.

**Acceptance Scenarios**:

1. **Given** a monitored inspection point and an agreed fault, **when** that fault occurs, **then** the OEM workflow receives a structured event identifying the affected point, when it occurred, and the agreed diagnostic context. (FR-001 to FR-003)
2. **Given** evidence of degradation with an uncertain cause, **when** the event reaches the OEM, **then** its context distinguishes the observed degradation from any inferred cause. (FR-002)
3. **Given** the site and OEM have agreed which incident evidence may be shared, **when** the event is handed off, **then** only evidence authorized for that recipient and destination is available through the handoff. (FR-006)

### User Story 2 - Coordinate response and verify inspection recovery (Priority: P2)

As a factory responder, I need the incident through the established workflow so I can acknowledge it, coordinate corrective action, and verify that valid inspection has resumed.

**Why this priority**: Restoring a camera signal alone does not establish that affected units are being inspected correctly.

**Independent Test**: Use a sample OEM event to exercise receipt, routing, factory acknowledgement, corrective action, and human recovery verification in the existing workflow.

**Acceptance Scenarios**:

1. **Given** the OEM receives an event, **when** it acknowledges delivery and routes the event, **then** the parties can distinguish system receipt from human acknowledgement. (FR-003, FR-004)
2. **Given** a corrective action is taken and the monitored signal looks normal, **when** recovery is assessed, **then** valid inspection is treated as verified only after the designated human confirms it through the agreed workflow. (FR-004)

### User Story 3 - Recognize interruptions and recover event delivery (Priority: P3)

As an OEM responder or Forge support specialist, I need to tell whether incident delivery or monitoring is impaired so I can respond using current information.

**Why this priority**: Missing or stale information can leave an ongoing inspection fault unaddressed.

**Independent Test**: Interrupt the OEM destination or monitoring input during a controlled incident, then restore access and observe the handoff and health status.

**Acceptance Scenarios**:

1. **Given** the OEM destination was unavailable during a fault, **when** it is reachable again and the fault is still present, **then** Forge rechecks the alert and can deliver it even if repeat suppression would have blocked a new event. (FR-005)
2. **Given** the input is unavailable or stale and Forge can report an impairment of its own monitoring, **when** health is assessed, **then** the workflow can distinguish lost visibility from healthy inspection and the Forge-owned impairment is surfaced. (FR-007)

### Edge Cases

- A normal transient resembles the fault, the same fault is observed repeatedly, or a separate recurrence follows a recovery. Agree on fault boundaries and duplicate treatment with the OEM. [PD-004 and PD-006](../../docs/product/product-decisions.md)
- An undelivered incident clears during an outage, or Forge cannot tell whether it cleared. Historical reporting and handling of unknown state remain open. [PD-008](../../docs/product/product-decisions.md#pd-008--delayed-delivery-and-monitoring-failures)
- Forge stops entirely. OEM ownership of detecting silence is proposed. What Forge must expose and who responds remain open. [PD-008](../../docs/product/product-decisions.md#pd-008--delayed-delivery-and-monitoring-failures)
- An inspection fault occurs while the line continues running. Unreliable inspection time and units that ultimately lack valid inspection are distinct measures. Re-inspected units may have a valid outcome. [PD-005](../../docs/product/product-decisions.md#pd-005--pilot-measures-and-rollout-evidence)

## Requirements *(mandatory)*

### Functional Requirements

These are proposed pilot requirements derived from the approved source brief. The decision log identifies which details need further agreement.

| ID | Proposed requirement | Source decision |
| --- | --- | --- |
| FR-001 | Forge observes one agreed fault class in a representative existing installation. The pilot preserves normal inspection behavior and requires neither model changes nor pipeline redesign. | [PD-002](../../docs/product/product-decisions.md#pd-002--pilot-incident-and-buyer-value), [PD-009](../../docs/product/product-decisions.md#pd-009--production-fit-and-fleet-readiness) |
| FR-002 | Forge reports the affected inspection point, occurrence time, and agreed diagnostic context. It distinguishes observations from an uncertain cause. | [PD-004](../../docs/product/product-decisions.md#pd-004--evidence-and-incident-recovery) |
| FR-003 | Forge delivers structured incident information to the OEM’s existing tools. The pilot demonstrates receipt and distinguishes repeated observations of a fault from a separate recurrence under the agreed rules. | [PD-006](../../docs/product/product-decisions.md#pd-006--oem-workflow-and-forge-interfaces) |
| FR-004 | The pilot workflow distinguishes OEM receipt, human acknowledgement, and human verification of valid inspection recovery. It uses the OEM’s existing incident workflow. The closure role and which states need to return to Forge remain open. | [PD-004](../../docs/product/product-decisions.md#pd-004--evidence-and-incident-recovery), [PD-006](../../docs/product/product-decisions.md#pd-006--oem-workflow-and-forge-interfaces) |
| FR-005 | Forge rechecks undelivered alerts when the OEM destination returns. A confirmed ongoing fault remains eligible for delivery despite suppression of fresh repeat alerts. | [PD-008](../../docs/product/product-decisions.md#pd-008--delayed-delivery-and-monitoring-failures) |
| FR-006 | Forge supplies images or telemetry to the OEM where authorized and useful for diagnosis. The pilot handoff follows the agreed evidence, access, and destination boundaries. The OEM owns onward routing in the proposed workflow. | [PD-004](../../docs/product/product-decisions.md#pd-004--evidence-and-incident-recovery), [PD-010](../../docs/product/product-decisions.md#pd-010--evidence-access-and-onward-sharing) |
| FR-007 | Forge distinguishes unavailable or stale monitoring from healthy inspection and surfaces impairments of Forge-owned components when it can. | [PD-008](../../docs/product/product-decisions.md#pd-008--delayed-delivery-and-monitoring-failures) |

### Non-functional acceptance constraints

| Area | Validation needed before pilot acceptance |
| --- | --- |
| Production impact | Measure latency and resource use under representative load. Agree to acceptable limits, installation downtime, and a safe way for the site to disable Forge. |
| Reliability | Set alert timing, tolerated connectivity loss, recovery after restarts, evidence expiry, and expectations for monitoring health. Validate unavailable input, active and cleared faults during disconnection, and complete silence. |
| Security and data handling | Obtain site and OEM agreement on capture, storage, transfer, authorized access, OEM/factory separation, retention, deletion, and any audit needs. Determine if a site requires local-only evidence or restricted outbound connectivity. |
| Capacity | Assess sustained and burst behavior at the agreed pilot footprint. Define camera and system units, expected data volumes, and workload changes before setting fleet limits. |

These constraints are open acceptance inputs, with no numeric thresholds approved. [PD-008](../../docs/product/product-decisions.md#pd-008--delayed-delivery-and-monitoring-failures) · [PD-009](../../docs/product/product-decisions.md#pd-009--production-fit-and-fleet-readiness) · [PD-010](../../docs/product/product-decisions.md#pd-010--evidence-access-and-onward-sharing)

### Key Entities *(include if feature involves data)*

- **Inspection point** — The monitored camera or inspection position in an existing site and line.
- **Diagnostic event** — An observation associated with an inspection point, occurrence time, and diagnostic evidence or uncertainty.
- **Incident evidence** — Authorized imagery, telemetry, or other context relevant to the event.
- **Incident response** — The distinct outcomes of delivery, human acknowledgement, corrective action, and verified recovery.
- **Monitoring health** — The availability and freshness of observations and the condition of Forge-owned monitoring components.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001 — Time to correct diagnosis.** Compare elapsed time using the current and Forge-assisted workflows in matched, controlled exercises. Agree on the clock start, evidence of a correct diagnosis, treatment of timeouts or incorrect results, and limits on learning effects. The buyer sets the minimum improvement that would support expansion. This comparison is agreed in discovery. The target is open.
- **SC-002 — Inspection and recovery impact.** Record elapsed time from onset to verified restoration, duration the line runs with unreliable inspection, affected units ultimately lacking valid inspection after re-inspection, and actual line stoppage separately. Agree on how to reconcile units against re-inspection records.
- **SC-003 — Alert quality.** Count missed faults, false alerts, stale notifications, and duplicates in representative exercises once the fault and baseline are agreed. The acceptable rates and test coverage remain open.
- **SC-004 — Commercial evidence.** The CEO pitch targets faster resolution, fewer truck rolls, and fewer false-reject escalations. The buyer and Forge leadership define which evidence earns expansion. Quantified savings need a customer-approved cost and attribution method. Claims about precision or recall require verified inspection outcomes.

[Measurement decision and outstanding thresholds](../../docs/product/product-decisions.md#pd-005--pilot-measures-and-rollout-evidence) · [CEO pitch, slide 8](../../docs/product/forge-ceo-pitch.md#8-go-to-market-slide-8)

## Assumptions

**Pilot boundaries.** Proposed non-goals include model changes or retraining, replacement of the inspection pipeline, automated line intervention or confirmation of recovery, ownership or repair of customer infrastructure, and a parallel customer-facing Forge dashboard when the OEM workflow suffices. Direct factory integration, fleet control and SLA reporting, fully air-gapped support, and trend analysis are candidates for later scope or a separately approved pilot need. An internal support view is still a scope choice.

**Pilot dependencies.** A reference OEM and factory must agree on a fault worth diagnosing, provide a representative inspection environment and current workflow, authorize evidence access, and designate the responders. A controlled obstruction demo can exercise the workflow while customer discovery identifies the paid use case. The pilot’s diagnostic context, operating limits, and rollout bar depend on that customer input.

### Decision traceability and open approvals

| Decision | v0.1 position and remaining approval |
| --- | --- |
| [PD-001](../../docs/product/product-decisions.md#pd-001--initial-buyer-and-customer-profile) | OEM/integrator is the discovery preference. Confirm geography, reference site, and buyer authority. |
| [PD-002](../../docs/product/product-decisions.md#pd-002--pilot-incident-and-buyer-value) | Controlled obstruction is a demo candidate. Select the incident for a paid pilot using a documented OEM support case. |
| [PD-003](../../docs/product/product-decisions.md#pd-003--pilot-offer-and-commercial-sequence) | The pitch describes €30k, one site, three cameras, and a 50% conversion credit. The eight-week and 60-day descriptions, offer terms, sequence, and conversion rules are for Forge leadership to settle. |
| [PD-004](../../docs/product/product-decisions.md#pd-004--evidence-and-incident-recovery) | Use evidence that helps diagnosis and retain human verification of valid inspection in the proposed workflow. Confirm evidence content and closure authority. |
| [PD-005](../../docs/product/product-decisions.md#pd-005--pilot-measures-and-rollout-evidence) | Matched time-to-correct-diagnosis exercises and separate inspection impact measures were agreed in discovery. Thresholds and rollout evidence remain open. |
| [PD-006](../../docs/product/product-decisions.md#pd-006--oem-workflow-and-forge-interfaces) | Use the existing OEM workflow for customer-facing incident response in the proposed pilot. Confirm scope for internal support viewing and timing of a customer control plane. |
| [PD-007](../../docs/product/product-decisions.md#pd-007--long-term-incident-trends) | Trend analysis is a candidate. Establish the buyer decision it supports before committing scope. |
| [PD-008](../../docs/product/product-decisions.md#pd-008--delayed-delivery-and-monitoring-failures) | Recheck delayed alerts. Confirm cleared or indeterminate incident treatment, acceptable delays, monitoring handoff, and the OEM’s proposed ownership of silence detection. |
| [PD-009](../../docs/product/product-decisions.md#pd-009--production-fit-and-fleet-readiness) | Validate production fit at the reference site. Agree on limits and separate the pilot footprint from fleet expectations. |
| [PD-010](../../docs/product/product-decisions.md#pd-010--evidence-access-and-onward-sharing) | OEM receipt and onward routing are proposed. Site-approved capture, transfer, access, retention, and audit boundaries remain open. |

After the CEO meeting, record agreed outcomes and remaining conditions in the decision log and product brief, then revise this PRD against those sources.
