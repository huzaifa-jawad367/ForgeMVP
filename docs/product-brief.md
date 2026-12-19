# Forge product brief

**Status:** Discovery draft for consultant review and CEO alignment. The proposed pilot requirements below need approval before they become specification inputs.

## Product direction

Forge’s stated goal is to prevent vision-driven downtime in production. The CEO positions it as observability for existing edge AI inspection in European manufacturing, with remote diagnostics and incident forensics as the entry point for OEMs and systems integrators supporting installed systems under SLAs. The longer-term direction includes earlier detection, fleet operations, remote support, and SLA reporting. The pitch proposes preserving the existing model and inspection pipeline. [CEO pitch, slides 1, 3–5, and 8](context/forge-ceo-pitch.md)

The discovery preference is to start with an OEM or integrator serving a factory that already uses AI for quality inspection and has a gap in diagnostics. A small or midsize factory is a candidate pilot site. The Netherlands is the CEO’s proposed starting geography. No lead customer, site, industry vertical, or specific support case has been identified. A PCB anomaly dataset was mentioned as an optional demo asset. It does not constrain the customer profile or validate field performance.

## Customer problem and differentiation

The first commercial question is whether an OEM loses material time diagnosing an incident that its existing tools cannot explain. The consultant has seen straightforward obstruction detection implemented inside an inspection pipeline and doubts that basic obstruction detection alone would persuade an OEM to buy. A controlled obstruction is a candidate demo of the incident workflow. Fogging, recurring blur, color shifts, and faulty feeds are examples to test with a reference customer. The paid-pilot fault remains open. [PD-002](product-decisions.md#pd-002--pilot-incident-and-buyer-value)

The CEO proposes local incident evidence and hardware and environmental context as differentiators. Test whether that evidence changes the responder’s next action or removes a diagnostic step compared with the OEM’s existing alerts, logs, and service workflow. The pitch’s competitor comparisons are positioning claims. Customer validation should start with the OEM’s current way of handling the incident. [CEO pitch, slides 4 and 9–10](context/forge-ceo-pitch.md)

## Buyers, users, and journey

| Role | Proposed job in the pilot |
|---|---|
| OEM or integrator service lead | Sponsor the pilot, select the incident class, agree to the baseline and success threshold, and decide whether the improvement warrants expanding. The actual budget authority still needs confirmation. |
| OEM remote support engineer | Receive diagnostic context in an existing tool, identify the likely cause, and route the incident or coordinate the response. |
| Factory responder | Acknowledge the incident in the factory’s established workflow, arrange corrective action, and verify that valid inspection has resumed. The role authorized to close incidents is site-specific. |
| Forge support | Determine whether Forge monitoring and handoff are healthy and investigate delivery issues. The pilot needs a way to do this, with an internal dashboard as one candidate. |

The proposed journey starts with Forge monitoring the agreed inspection signal and handing off an actionable event to the OEM. The OEM confirms receipt through its existing workflow and decides how to route the event to the factory. A human acknowledges the incident and, after corrective action, verifies recovery. Delivery confirmation, human acknowledgement, and recovery confirmation have different meanings. The reference customer must establish who owns each step and which states, if any, need to return to Forge.

## Proposed pilot scope

| Area | Proposed requirement or boundary |
|---|---|
| Integration | Observe one agreed fault class in an existing inspection setup. Preserve normal inspection behavior and validate that the pilot can attach without model changes or pipeline redesign. Supported environments and the effort required for attachment remain open. |
| Detection and evidence | Identify the affected inspection point and when the issue occurred. Provide the diagnostic context the OEM needs to act, including images or telemetry where agreed and authorized. Express uncertainty when evidence shows degradation but cannot establish the cause. Agree on how to handle normal transient variations, recurring faults, and missing or stale input. |
| OEM handoff | Deliver structured events to the OEM’s existing tools. Agree on required event details, receipt semantics, and how to avoid duplicate interruptions while distinguishing separate recurrences. The proposed customer workflow uses the OEM’s tools for routing, human acknowledgement, and recovery verification. |
| Delivery after an outage | Before forwarding an undelivered alert, recheck whether the problem still exists. An active incident should remain eligible for delivery even if normal repeat suppression would otherwise prevent a fresh alert. Agree on the treatment of incidents that cleared while offline and those whose current state cannot be determined. |
| Monitoring failure | Distinguish unavailable or stale monitoring from healthy inspection. Forge should surface impaired components within its ownership when it can. The consultant proposes the OEM own detection of total Forge silence, with Forge-side work on that capability deferred unless requirements change. The pilot still needs an agreed handoff and an accountable owner for that case. |
| Incident data | The consultant proposes supplying the OEM with relevant telemetry and incident evidence and letting the OEM determine onward routing to factory users. Confirm with the site and OEM what may be captured, where it may be held, what may cross the site boundary, who can view it, and how long it is retained. The proposal grants no blanket authorization to transfer images or raw feeds. |

### Proposed non-goals for the first paid pilot

- Customer-facing Forge dashboard and parallel incident workflow, if the OEM’s existing tools can handle the response.
- Automated physical intervention, stopping or restarting the line, and automatic confirmation that valid inspection has resumed.
- Model training, inspection model changes, and replacing the factory’s quality inspection pipeline.
- Owning or repairing OEM or factory infrastructure.
- Direct factory integration, fleet-wide control and SLA reporting, long-term trend analysis, and fully air-gapped support unless a qualified pilot requires one and the Forge team approves it. An internal Forge support view remains an open scope choice.

## Pilot measurement

**Primary proposed measure:** Time for an engineer to correctly identify the incident cause. Compare the OEM’s current workflow with the Forge-assisted workflow in matched, controlled exercises. Agree on the clock start, what evidence qualifies as a correct diagnosis, rules for timeouts and incorrect answers, and how to limit learning effects between exercises. Set the improvement threshold and evidence required for a rollout with the buyer before the pilot.

**Secondary measures to validate:** Time from incident onset to verified restoration, time the line runs without reliable inspection, and units that ultimately lack a valid inspection after any re-inspection. Record actual line stoppage separately. Agree with the buyer on how to count affected units and match them to re-inspection records. Measure missed detections, false alerts, and stale or duplicate notifications as quality measures once a representative incident and baseline exist. Quantify savings only with a customer-approved cost and attribution method. Changes in recall or precision require verified inspection outcomes.

## Pilot acceptance constraints to agree

- **Production impact:** Define acceptable latency and resource use under representative line load, permissible installation downtime, and how the site can safely disable Forge. The pitch’s illustrative zero-latency wording supplies no measured target. [CEO pitch, slide 4](context/forge-ceo-pitch.md)
- **Reliability:** Set alert timeliness, supported periods of degraded connectivity, health signal expectations, recovery after restarts, and criteria for missing or expired evidence. Exercise temporary loss of input, the OEM destination going offline, repeated or cleared incidents, and total Forge silence.
- **Security:** Confirm site approval, deployment boundaries, authorized users, OEM and factory access separation, evidence retention and deletion, and any audit requirements. Determine whether local-only evidence capture or restricted outbound connectivity is a pilot condition.
- **Capacity:** Validate sustained and burst behavior at the actual pilot footprint. Determine camera and system definitions, representative data volumes, and what changes at fleet scale before setting fleet targets.

## Business objectives and approval

The CEO pitch proposes a paid pilot, conversion to production, then fleet expansion, with intended outcomes including reduced MTTR, fewer truck rolls, and fewer false-reject escalations. It lists a €30k pilot for one site and three cameras, a 50% conversion credit, and two duration descriptions. It also describes fleet pricing and an ARR target. The Forge team owns commercial terms and expansion criteria. The consultant can propose a repeatable evaluation and a technical fit checklist for a reference site. [CEO pitch, slides 6 and 8](context/forge-ceo-pitch.md)

The [CEO meeting agenda](ceo-meeting-agenda.md) prioritizes outstanding decisions. The [product decision log](product-decisions.md) records positions and alternatives. After the meeting, record the agreed resolutions in both this brief and the log, then seek the user’s explicit approval of the updated brief before beginning the Spec Kit specification workflow.
