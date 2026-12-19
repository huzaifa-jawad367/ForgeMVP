# Forge product decision log

This log records consultant proposals and CEO pitch positions. An open decision has no final resolution. When the CEO and relevant owners agree, record the decision, date, owner, rationale, and any effect on pilot scope. The pitch is authoritative for the stated vision and commercial direction. Illustrative capabilities and claims remain subject to pilot decisions.

## PD-001 — Initial buyer and customer profile

- **Classification and status.** Product and commercial decision. Consultant preference aligned with the proposed beachhead. Geography and qualification remain open. Final resolution pending.
- **CEO position.** Start with OEM/SI service leaders supporting AI inspection under SLA, with field service and L2/L3 as champions. Start in the Netherlands and expand to Germany. [CEO pitch, slide 8](context/forge-ceo-pitch.md#8-go-to-market-slide-8)
- **Consultant position.** Prefers an OEM or integrator as the first buyer, with a small or midsize factory that already uses AI inspection as a possible pilot site. Direct factory sales remain an option. Ease of access through the OEM and avoiding responsibility for installing new hardware motivate the preference.
- **Alternatives and implications.** OEM-led access may provide a path to more installed systems but introduces a partner dependency and requires cooperation from the site. Direct factory sales bring quality and production teams closer to the buying decision but could change sales effort, installation ownership, and the incident workflow. Choose a geography based on the commercial strategy and concrete site access.
- **Discussion.** Which OEM can share a support case, sponsor a paid pilot, and obtain factory authorization? Who owns the budget, SLA, and site relationship?

## PD-002 — Pilot incident and buyer value

- **Classification and status.** Ambiguous strategic objective and scope concern. Open for CEO and customer input. Final resolution pending.
- **CEO position.** Lead with remote diagnostics and incident forensics for AI inspection under SLA, with drift and degradation detection and local evidence among the proposed capabilities. [CEO pitch, slides 4 and 8](context/forge-ceo-pitch.md#4-drop-in-observability-for-existing-vision-pipelines-slide-4)
- **Consultant position.** Use a controlled obstruction for a demo. Experience elsewhere suggests simple obstruction may already be detectable by an OEM, so a stronger paid use case remains to be identified. Fogging, blur, color jitter, and faulty feeds are examples to investigate.
- **Alternatives and implications.** A simple fault makes the demo repeatable but may demonstrate little incremental value. A harder documented fault makes the commercial test stronger but may require richer evidence and stricter controls. Broad detection would make success and engineering scope harder to pin down before customer discovery.
- **Discussion.** Which real incident consumed meaningful support time? What did the incumbent tools show, what was missing, and what action would Forge evidence have changed? Which capability justifies payment?

## PD-003 — Pilot offer and commercial sequence

- **Classification and status.** Ambiguous commercial terms and CEO approval. Open. Final resolution pending.
- **CEO position.** The contract slide lists €30k, eight weeks, one site, three cameras, and a 50% conversion credit. The go-to-market slide describes a 60-day paid pilot. The fleet offer lists 75 systems and per-camera pricing. [CEO pitch, slides 6 and 8](context/forge-ceo-pitch.md#6-commercial-model-slide-6)
- **Consultant position.** Recommends a controlled demo as an evaluation tool and leaves pricing, commercial sequencing, and contract commitments to Forge leadership.
- **Alternatives and implications.** Qualify fit and run a demo before agreeing a paid pilot, which reduces scope uncertainty and adds a sales step. Sell a standard paid pilot after initial qualification, which simplifies packaging and requires a clearer entry bar. Case-specific terms can accommodate the partner but reduce repeatability. Define camera versus system before pricing or extrapolating capacity.
- **Discussion.** Which duration and conversion terms can sales quote? When does the controlled demo happen? What earns conversion and which party provides installation, incident access, and acceptance sign-off?

## PD-004 — Evidence and incident recovery

- **Classification and status.** Scope and feasibility. Open. Final resolution pending.
- **CEO position.** Capture incident evidence locally, monitor live inference, and support remote diagnostics. Inputs, outputs, and system snapshots are described as positioning. [CEO pitch, slides 4–5 and 9–10](context/forge-ceo-pitch.md#4-drop-in-observability-for-existing-vision-pipelines-slide-4)
- **Consultant position.** Use imagery when it proves an incident and telemetry when it helps detect or explain one. A human should verify valid inspection has resumed. A Forge resolve button was discussed before the preference for the OEM workflow. The exact record and ownership of closure remain open.
- **Alternatives and implications.** Structured context may be sufficient for some faults and limit noise and data volume. Images or higher-frequency telemetry may make a subtle fault actionable and increase access, storage, and transfer obligations. A human confirmation reduces the risk of recording a false recovery and requires a named responder and a workflow. Forge could report observed signal recovery while leaving closure with the OEM or factory.
- **Discussion.** What evidence makes the selected fault actionable? What distinguishes signal recovery from verified inspection recovery? Who confirms it, and what needs to be retained for follow-up?

## PD-005 — Pilot measures and rollout evidence

- **Classification and status.** Pilot measurement approach agreed in discovery. Customer thresholds and rollout judgment open. Final resolution pending.
- **CEO position.** Reduce MTTR, truck rolls, and false-reject escalations. Numeric pilot thresholds are unspecified. [CEO pitch, slide 8](context/forge-ceo-pitch.md#8-go-to-market-slide-8)
- **Consultant position.** Compare time to correctly identify the cause in matched, controlled exercises. Track time with unreliable inspection separately from units that ultimately miss valid inspection after re-inspection. Faster restoration and savings are desired outcomes.
- **Alternatives and implications.** Controlled tests establish comparable conditions and help when real incidents are uncommon. Field records speak to production impact and may lack consistent timestamps or comparable cases. Use each for what it can support. Model accuracy and financial claims require verified quality outcomes and cost evidence respectively.
- **Discussion.** What timing improvement earns rollout? Who validates the diagnosis, baseline, re-inspection records, and any public outcome claim?

## PD-006 — OEM workflow and Forge interfaces

- **Classification and status.** Proposed change to pilot delivery and scope. Open for CEO alignment. Final resolution pending.
- **CEO position.** Integrate into existing vision pipelines and offer an OEM control plane for multi-site monitoring and diagnostics. The pitch does not select an interface for the first pilot. [CEO pitch, slides 4–5 and 8](context/forge-ceo-pitch.md#5-enterprise-control-plane-for-oems-slide-5)
- **Consultant position.** Provide structured events to existing OEM tools for receipt and onward routing. Keep human acknowledgement and recovery verification in the established workflow. An internal Forge view could help support. A customer-facing Forge dashboard is not part of the proposed first pilot.
- **Alternatives and implications.** OEM-only delivery fits existing workflows and ties the demo to the partner’s integration readiness. A minimal Forge incident view gives responders an independent surface and creates a second place to check. An internal-only view can aid support and adds pilot scope if existing diagnostic access is adequate.
- **Discussion.** Can the OEM demonstrate the full workflow in its current tools? What must Forge expose for handoff and support? When is the pitched customer control plane needed?

## PD-007 — Long-term incident trends

- **Classification and status.** Proposed addition and prioritization concern. Open. Final resolution pending.
- **CEO position.** The deck proposes fleet monitoring and SLA reporting, without defining trend analysis for recurring causes of unreliable inspection. [CEO pitch, slide 5](context/forge-ceo-pitch.md#5-enterprise-control-plane-for-oems-slide-5)
- **Consultant position.** Long-term downtime patterns might provide additional customer value. No pilot commitment or buyer action has been identified.
- **Alternatives and implications.** Defer trend reporting until the buyer identifies a decision it would support, or include a narrow report if it is a driver for paid conversion. Early reporting adds retention and data-quality needs, and a short pilot may generate too few comparable incidents.
- **Discussion.** Who would act on the trend, and what would they change? Does it belong in the pilot or fleet expansion?

## PD-008 — Delayed delivery and monitoring failures

- **Classification and status.** Proposed addition and reliability scope. Open. Final resolution pending.
- **CEO position.** The deck positions Forge for restricted industrial networks and proposes remote diagnostics. It leaves delivery, recovery, and failure ownership unspecified. [CEO pitch, slides 5 and 9–10](context/forge-ceo-pitch.md#5-enterprise-control-plane-for-oems-slide-5)
- **Consultant position.** Recheck an undelivered incident when the OEM is reachable. An ongoing fault must still be eligible for delivery even if a repeat alert would normally be suppressed. Forge should report impairments in components it owns when possible. The OEM should own detection of complete Forge silence. Consider direct factory delivery as an additional integration.
- **Alternatives and implications.** Forward an active alert after rechecking, which limits stale interruptions but needs a rule for uncertain state. Provide a historical record of cleared incidents if useful to the buyer, which adds traceability and needs clear presentation. Routing straight to the factory could improve resilience when one destination is down and expands site permissions, support obligations, and duplicate-handling needs. An OEM-side liveness check can detect total Forge silence and requires a clear expectation of what the OEM observes.
- **Discussion.** What is acceptable delay? What happens when the fault clears or cannot be rechecked? Can the OEM deliver the liveness check for the pilot, and what does Forge need to provide? Who responds when input is unavailable but the source is owned by the OEM or factory?

## PD-009 — Production fit and fleet readiness

- **Classification and status.** Scope, prioritization, and feasibility. Open. Final resolution pending.
- **CEO position.** Drop into existing Python and C++ pipelines without model changes, retraining, or redesign. The pitch includes restricted and air-gapped deployments and later fleet expansion. [CEO pitch, slides 4–6 and 8](context/forge-ceo-pitch.md#4-drop-in-observability-for-existing-vision-pipelines-slide-4)
- **Consultant position.** Prioritize robust integration into an existing OEM pipeline. No reference environment or numeric production limits have been provided.
- **Alternatives and implications.** Qualify one representative setup with site-agreed performance and failover limits or broaden early coverage if the buyer requires it. A narrow pilot improves testability. A broader deployment commitment increases integration and support work. Air-gapped readiness and fleet-scale validation have different operating and acceptance conditions from a connected single-site pilot.
- **Discussion.** Which integration, network, load, and disablement constraints are hard gates at the reference site? What must be proven before fleet rollout?

## PD-010 — Evidence access and onward sharing

- **Classification and status.** Proposed addition and potential deployment tension. Open for site, OEM, and CEO input. Final resolution pending.
- **CEO position.** Capture evidence locally at the edge and support remote diagnostics and restricted environments. The pitch does not define which data may leave the site, who may access it, or which party controls onward sharing. [CEO pitch, slides 4–5 and 9–10](context/forge-ceo-pitch.md#4-drop-in-observability-for-existing-vision-pipelines-slide-4)
- **Consultant position.** Send relevant telemetry and incident evidence to the OEM and leave forwarding to the factory to that team. Obtain a reference customer before settling data boundaries. No continuous-feed export or permission to transfer site data was agreed.
- **Alternatives and implications.** Send structured details with evidence accessible only locally, which limits data movement but can slow remote diagnosis. Share authorized evidence with OEM responders, which helps remote triage and requires agreement on data classes, access, retention, and onward use. The physical deployment can also affect whether the OEM has access without data leaving site.
- **Discussion.** Who at the site authorizes capture and transfer? Which evidence can the OEM and Forge support access in each deployment? How are access, deletion, and any required audit records handled?
