# Forge Product Requirements Document

**Project summary.** Forge monitors existing industrial AI inspection systems and gives service engineers evidence to investigate when a camera, image, or inspection pipeline starts behaving differently. The proposed first customer is an OEM or systems integrator supporting installed systems.

**Key impact.** Help engineers correctly diagnose inspection incidents faster. Over time, give OEMs visibility into model and system behavior across customer sites so they can see which deployments need attention.

**Status.** Working prototype. The codebase includes a dashboard, fleet and telemetry APIs, a local edge demo, synthetic fault injection, alert and recovery events, and durable sync with deduplication. The customer API contract, OEM workflow integration, and field acceptance are open.

**Target.** February 2027 for a pilot-ready first release. This is a month-level target. Customer selection, deployment limits, and acceptance thresholds still need agreement.

## Overview and why Forge is needed

Industrial inspection can become unreliable while a production line keeps running. The CEO pitch identifies production reliability, diagnosing deployed systems remotely, and capturing evidence at the edge as opportunities. Forge should help an engineer reconstruct what changed and decide what to check first, using evidence that is available within the site’s agreed access boundaries.

The longer-term vision is fleet incident response for industrial inspection. Forge would spot drift or degradation across deployed vision systems, route actionable incidents to the right team, and help responders verify that valid inspection has resumed. First prove that the evidence changes a responder’s action at one inspection point, then validate detection and response across sites.

## Problem description

When rejects rise or inspection becomes unreliable, the OEM engineer may have to decide whether to investigate the optics, model, or processing system. Conditions may have returned to normal by the time someone checks. Existing tools may detect obvious obstruction already. The paid use case needs a real support incident where the tools left an important question unanswered and Forge’s additional evidence would have changed the response.

The OEM service team is the proposed first buyer and user. Factory responders take physical action and verify that valid inspection has resumed. A direct factory offering remains an open commercial decision.

<!-- page -->

## Proof of concept and initial settings

Use the existing Gaussian noise, defocus blur, lighting reduction, and processing delay controls for the February proof of concept. On a single inspection point, run a normal baseline, inject a controlled fault, and show the measured change, a confirmed alert, and observed recovery. These are repeatable tests of the workflow. Next, replace synthetic fault injection as the primary proof with a customer-selected field incident, such as intermittent fogging or a degraded feed, based on what existing tools miss.

![Cropped dashboard log showing a confirmed sensor-noise alert and a processing-delay recovery](assets/confirmed-alert-events.png)

*Figure 1. Recorded alert events showing fault confirmation and observed recovery.*

### Signals and current demo defaults

- **Gaussian sensor noise.** Residual noise score above 8 opens a fault after confirmation. A score of 6 or below qualifies for recovery.
- **Defocus blur.** Sharpness score below 50 qualifies as faulty. A score of 60 or higher qualifies for recovery.
- **Lighting reduction.** Mean grayscale brightness below 50 qualifies as faulty. A value of 60 or higher qualifies for recovery.
- **Processing delay.** Measured degradation plus inference time above 1,000 ms qualifies as faulty. A value of 900 ms or below qualifies for recovery. Model inference time is reported separately.

The demo policies use five-second confirmation and recovery windows, a five-percent stability band and change threshold, and a ten-minute per-category notification cooldown. These are starting settings for the demo. Calibration for a customer line is a pilot activity.

### Required behavior

- **FR-001 / FR-002.** Observe the existing inspection setup and emit the affected inspection point, event time, measured condition, and diagnostic context. Distinguish the observation from the suspected cause.
- **FR-003 / FR-004.** Deliver structured events to an agreed OEM destination. Distinguish system receipt, human acknowledgement, and human verification of recovery. Identify which states return to Forge and who owns closure.
- **FR-005 / FR-007.** Recheck undelivered alerts after the destination returns and keep an ongoing fault eligible for delivery. Treat stale or unavailable input as impaired visibility. Agree on the treatment of cleared or uncertain incidents and who detects complete Forge silence.
- **FR-006.** Attach only useful and authorized evidence or telemetry. Agree who can capture, access, retain, and route it.

<!-- page -->

## Settings and how they are managed

![Cropped dashboard panel showing the four fault injection controls](assets/fault-injection-controls.png)

*Figure 2. Local controls for blur, noise, reduced lighting, and delay.*

### What can be controlled today

- **Fault simulation.** On the opt-in loopback edge service, POST /api/demo/degradation accepts blur, brightness reduction, and noise from 0 to 1, plus latency from 0 to 2,000 ms. Send all four fields. GET /api/demo/inspection reports applied settings, policies, and measured events.
- **Alert recheck.** POST /api/demo/alerts/resolve takes the category and current event ID for a recheck. A fresh observation drives subsequent confirmation. This action does not verify valid production inspection.
- **Alert policies.** The current threshold, recovery, timing, and cooldown policies are JSON configuration per category. Update the configuration and restart the edge to apply it. The current API exposes these policies for reading.
- **Telemetry and operational controls.** The backend serves fleet status, metrics, incidents, evidence metadata, and audit records. Separate demo routes exercise sync pauses, lost acknowledgements, and storage behavior. These surfaces are prototype interfaces.

### Required customer API and dashboard parity

- Every customer-facing data view or action supported by the dashboard must have a documented API equivalent for the same authorized client and scope. This includes fleet and inspection health, metrics and alerts, incident history and authorized evidence, effective settings, permitted setting changes, and supported acknowledgement or recovery actions.
- Define one customer contract with explicit units, ranges, defaults, site and inspection-point scope, validation errors, and permissions. The UI should use the same acceptance rules as the API. For settings changes, return the effective value and show when the edge has applied it.
- For February, confirm which alert policies customers can change in the pilot. Proposed controls include thresholds, confirmation and recovery windows, and cooldown. Keep any fault-injection actions confined to controlled test environments.
- Verify parity against an inventory of pilot screens and actions. For each one, demonstrate equivalent API read or write behavior and consistent results for both authorized actions and invalid inputs.

<!-- page -->

## Goals and success metrics

### Customer outcomes

An OEM engineer can correctly diagnose the selected fault faster and route an actionable response. Factory responders can coordinate corrective action and confirm valid inspection. The site can distinguish an inspection problem from a loss of visibility into the system.

### Business outcomes

Secure an OEM sponsor, an authorized reference site, and an agreed paid-pilot path. Use pilot results to decide whether the customer will convert or expand. Reduced resolution time, truck rolls, and false-reject escalations are potential outcomes to evaluate with the buyer.

### Success metrics and release acceptance

- **Primary measure.** Compare elapsed time to correct diagnosis with and without Forge in matched exercises. Agree on the clock start, what counts as a correct diagnosis, and the buyer’s minimum improvement before the exercise.
- **Inspection outcomes.** Track onset to verified recovery, time spent with unreliable inspection, units still lacking valid inspection after re-inspection, and actual line stoppage as separate measures.
- **Reliability and usability.** Count missed faults, false alerts, duplicates, and stale notifications. Verify authorized API parity, acceptable production overhead, and predictable behavior during input and delivery interruptions.
- **Commercial acceptance.** Name the buyer and technical sign-off owner. Agree which evidence earns paid adoption, production rollout, or further validation.

## Proposed delivery plan

1. **January 2027 / Scope and preparation.** Confirm the reference OEM and site, the selected fault, the existing support workflow, permitted evidence, and acceptance thresholds. Agree on the pilot API contract and settings permissions.
2. **February 2027 / Pilot-ready first release.** Demonstrate synthetic controls end to end through the dashboard and equivalent customer API. Prove one authorized OEM handoff, exercise recovery and failure cases, measure production fit, and review the matched diagnostic exercise with the buyer.
3. **After February / Field incident and fleet validation.** Make a real diagnostic gap the primary proof. Validate repeatable onboarding and change detection across multiple deployments. Use the customer evidence to decide which dashboard, reporting, and scale capabilities to build.

<!-- page -->

## Limitations and open questions

### Priority decision: choose a paid-pilot use case

**Basic camera obstruction is a weak differentiator.** For OEMs that can modify their inspection pipeline, adding an obstruction class to the vision model and using a simple state machine to confirm persistent obstruction and recovery may already be reliable enough for routine blockage. Verify what the reference OEM can detect today before choosing the pilot fault.

Keep obstruction, Gaussian noise, blur, dimming, and delay as controlled demos. For the paid pilot, bring a real support case where the current tools left the engineer unsure what to do next. Intermittent fogging, recurring blur, and degraded feeds are candidates. Choose the case based on the cost of the diagnostic gap and what Forge could reveal.

### Product limitations

- A change in image quality or predictions is a signal to investigate. Confirming accuracy loss requires verified inspection outcomes.
- The prototype does not yet assemble a complete edge incident image dossier or surface the full timing history in the incident view.
- Customer API access, production overhead, alert thresholds, and fleet capacity still need validation at a representative site.

### Points for discussion

- **Product and buyer.** Agree on the OEM-first scope, the direct-factory option, and what Forge should own in fleet incident response.
- **Reference case.** Name the OEM, site, buyer, and incident, and identify what their tools already detect.
- **Pilot acceptance.** Set the minimum proof, baseline time to correct diagnosis, and threshold for paid adoption.
- **Integration and evidence.** Decide what goes through customer APIs, what needs a streaming or shared-storage path, and what evidence can leave the site.
- **Operating ownership.** Assign owners for stale inputs, delayed delivery, monitoring silence, and verified recovery.
- **Commercial path.** Confirm pilot terms, sign-off authority, and the evidence needed for rollout or fleet expansion.

### Source material

Forge PRD v0.1 (FR-001 through FR-007 and SC-001 through SC-004), CEO pitch (slides 1, 4–6 and 8), product decision log (PD-001 through PD-010), and product vision alignment draft. Implementation status comes from the dashboard hooks, app/api/routes.py, app/edge/demo_api.py, app/edge/demo.py, and the inspection alert configuration.
