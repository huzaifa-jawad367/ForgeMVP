# Forge: research directions for model and data observability

Date: 2026-10-25. Status: exploratory analysis grounded in the current code and primary research sources. Proposed capabilities below have not been implemented or experimentally validated in Forge.

## 1. Recommended direction

My recommendation is to develop Forge into a system that observes **whether the model is still operating within conditions where its inspection results are reliable**. Keep physical monitoring, and add measurements of input distributions, learned representations, prediction behavior, and labeled performance.

The strongest first research question is:

> Can changes in learned image representations and anomaly-map structure identify deteriorating inspection performance more reliably than optical thresholds and anomaly-score monitoring alone?

This builds naturally on the current edge pipeline. It also gives us a measurable research problem instead of a dashboard full of statistics whose operational meaning is unclear.

I would prioritize feature distributions and a labeled failure atlas. Weight distributions are useful for model integrity and comparing model revisions. For the current frozen model, its weights stay unchanged as images change; activations and predictions are the quantities that respond to incoming data.

## 2. What the current implementation gives us

These are observations from the repository, rather than results from a new benchmark:

| Area | Current evidence | Research implication |
| --- | --- | --- |
| Model | [EfficientAD runner](../../app/inference/efficientad_runner.py) uses evaluation mode and `torch.no_grad()` | Start with a fixed model and study changing inputs; there is no online training in this path |
| Outputs | The runner returns detections, inference time, and an anomaly score through [InferenceResult](../../app/inference/model_wrapper.py) | We have a starting point for score monitoring, but no exported feature distributions or branch-level diagnostics |
| Spatial information | The runner uses an anomaly map to make boxes on anomalous frames | Retaining bounded map summaries for all sampled frames would preserve information lost by boxes and one scalar score |
| Monitoring | [Local alert machines](../../app/alerts/degradation.py) provide measured fault confirmation and notification cooldowns | Reuse their notification principles after designing valid distribution statistics and window policies |
| Transport | [Edge payloads](../../app/edge/buffer.py) and [frame storage](../../app/storage/database.py) carry payload, edge, boot, and sequence identities | Research observations can be linked to unique frames and reconciled after outages |
| Replay | [VisA streaming](../../app/ingestion/dataset_stream_loader.py) loops normal and anomalous images with an engineered schedule | Repeated images and synthetic class frequencies must be controlled during evaluation |
| Privacy | [Edge processing](../../app/edge/service.py) redacts before degradation and inference | Reference features must use the same redaction, cropping, resizing, and normalization pipeline as deployment |

Three prerequisites matter before interpreting research plots:

1. **Verify category-to-checkpoint routing.** The runner accepts a `category`, but currently resolves a fixed PCB1 Hugging Face repository and uses a fixed PCB1 model name. A PCB2 or capsules input therefore does not establish that a category-specific model was loaded. Cross-category runs can be useful deliberate out-of-distribution tests, but need that label.
2. **Record the effective model configuration.** Checkpoint loading uses `strict=False`; inspect and record missing/unexpected keys, checkpoint digest, normalization buffers, thresholds, package versions, and preprocessing identity. This review did not establish whether any keys are actually missing.
3. **Build a ground-truth join.** The loader chooses normal/anomaly files internally, but that label and image identity are not carried into the yielded `FrameData` in this path. Current frame records do not provide the labeled evaluation history needed to prove where the model performs well.

The [checkpoint publisher's model card](https://huggingface.co/thangkt/visionqc-efficientad-medium-pcb1) reports PCB1 training on 904 normal images, separate validation and test sets, Anomalib 2.6.0, and a custom batched training wrapper. Those are publisher-reported details, not results reproduced in Forge. Recover the exact split manifests and verify inference/postprocessing compatibility before using the looping image directory as an independent evaluation set or comparing with the original EfficientAD paper.

An EfficientAD score should be presented as an anomaly score. Its numeric value is not automatically a calibrated probability of a defect. The runner also copies this image-level score into each box's `confidence`; those are not independent region-confidence estimates. Normal frames with no boxes do not have a meaningful classification-confidence distribution merely because the code can assign zero to an empty detection list.

## 3. Which distributions are worth studying?

| Distribution | Question it answers | Main limitation |
| --- | --- | --- |
| Image measurements | Are color, frequency content, geometry, exposure, or object occupancy changing? | Changes can be harmless, product-specific, or caused by a valid recipe switch |
| Embeddings and intermediate activations | Are incoming parts different in a learned representation? | Distance depends on the representation and can miss small local defects |
| Anomaly scores and spatial maps | Is the model reacting differently, and where? | A higher defect rate can correctly change scores without any model failure |
| Labeled errors by operating region | Under which conditions does the model actually miss defects or reject good parts? | Requires trustworthy labels and adequate samples |
| Parameters and model buffers | Did a model artifact, quantization, normalization state, or trained revision change? | Static weight histograms cannot detect input shift in a frozen deployment |

For embeddings `z = f(x)`, compare a versioned reference population `P_ref(z)` with a current population `P_current(z)`. Separately estimate error rates on labeled examples. A distribution alert establishes evidence of population change; it does not by itself establish reduced accuracy or its cause. Changes in the relationship between images and labels require label evidence to validate.

## 4. Research directions, in priority order

### A. Distribution monitoring in learned feature space

Extract a compact descriptor from the existing EfficientAD teacher on sampled part images. Compare recent windows with a clean, frozen reference for the same product recipe and preprocessing version.

Start with simple baselines: anomaly-score quantiles, feature mean/covariance changes, regularized Mahalanobis distance, and nearest-reference distance. Then test maximum mean discrepancy, MMD, as a multivariate two-sample statistic. MMD compares sample distributions through a kernel; its statistical validity depends on the sampling and test construction. See [Gretton et al., A Kernel Two-Sample Test](https://www.jmlr.org/papers/v13/gretton12a.html). The empirical shift-detection comparisons in [Rabanser et al., Failing Loudly](https://papers.neurips.cc/paper_files/paper/2019/hash/846c260d715e5b854ffad5f70a516c88-Abstract.html) are a useful methodological starting point.

Forge-specific proposals:

- Monitor global descriptors for broad operating changes and sampled patch descriptors for local changes.
- Keep separate references for product, camera/view, recipe, and model version.
- Show reference distance, effect size, valid sample count, and representative changed examples together.
- Fit any projection and feature scaling on reference data only, then freeze them for evaluation.

Fix feature dimension and covariance shrinkage before final calibration. A sample covariance can be singular when there are fewer independent reference images than feature dimensions. Multiple patches from one image do not supply equivalent independent image samples. Compare diagonal, shrinkage, and reduced-dimensional baselines instead of assuming a full covariance inverse is reliable.

A DINOv2 descriptor is a useful later comparison with the existing teacher. Its general visual features provide an alternative representation, but its benefit and cost on our parts must be measured. See [Oquab et al., DINOv2](https://arxiv.org/abs/2304.07193).

**My assessment:** this is the best balance of deep-learning relevance, implementation feasibility, and a testable research contribution. Begin by reusing features the inspection model already computes.

### B. A labeled atlas of reliable and unreliable operating conditions

Your idea of studying images where the model performs well is particularly valuable. Build an evaluation atlas that connects image features to actual outcomes:

- True positives, false positives, false negatives, and true negatives.
- Product/defect type, defect size, location, camera/view, and acquisition batch.
- Optical condition, embedding neighborhood, anomaly score, and label provenance.
- Sample count and uncertainty for each reported performance slice.

The useful result is an actionable statement such as: "small defects in this image region have lower recall under this lighting range, based on these reviewed examples." The values must come from evaluation; this is an example of the intended output.

Fit neighborhoods or clusters using training/reference data, inspect them on validation data, and evaluate the selected findings on held-out data. PCA or UMAP can make the atlas navigable, but visual separation is not evidence of accuracy. Report numerical performance in the original or explicitly specified feature space.

Use reviewed nearest neighbors to explain coverage gaps. A nominal image memory bank is a useful baseline: [Roth et al., PatchCore](https://openaccess.thecvf.com/content/CVPR2022/html/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.html) models normal patch features through a representative memory bank. [Defard et al., PaDiM](https://arxiv.org/abs/2011.08785) provides a patch-level Gaussian distribution baseline. These are established anomaly-detection methods; adapting their ideas to Forge needs explicit evaluation.

**My assessment:** this should accompany feature monitoring early. Without labels, a reference-distance display describes familiarity, while claims about competence remain unverified.

### C. EfficientAD internal diagnostics and spatial failure signatures

EfficientAD combines teacher/student feature discrepancy with an autoencoder-related branch to detect local and logical anomalies. This gives us more informative signals than the final scalar alone. See [Batzner et al., EfficientAD](https://arxiv.org/abs/2303.14535).

The locally installed Anomalib implementation exposes branch maps through `compute_maps` and `get_maps` in `anomalib/models/image/efficient_ad/torch_model.py`. Forge currently consumes the combined result. A research instrumentation path could extract branch summaries during the same forward pass, after verifying normalization and postprocessing equivalence. Calling an additional forward pass per frame would introduce avoidable cost. The [official Anomalib EfficientAD reference](https://anomalib.readthedocs.io/en/latest/markdown/guides/reference/models/image/efficient_ad.html) is useful context; the installed version remains the implementation to verify.

One concrete compatibility trap: the installed inner `get_maps` defaults to `normalize=False`, while its inference `forward` defaults to normalized maps. The outer Anomalib wrapper also has preprocessing and postprocessing responsibilities. Instrumenting inner helpers requires reproducing the effective outer behavior or explicitly labeling the new measurements as a different representation.

Candidate signals include branch residual quantiles, anomalous area fraction, connected-region sizes, spatial dispersion, and whether high scores cover the background or concentrate on the part. Compute map summaries for nominal frames too.

Research hypotheses to test:

- Broad changes across both part and background may help identify acquisition problems.
- Localized changes may help characterize physical defects.
- Branch disagreement may identify difficult logical or unfamiliar cases.

These patterns are diagnostic hypotheses, not reliable root-cause rules yet. A large defect can be broad, and camera damage can be localized. Use controlled interventions and reviewed examples before assigning causal labels.

**My assessment:** this is the most model-specific direction and could become Forge's distinguishing capability if it improves attribution beyond existing quality metrics.

### D. Uncertainty, calibration, and a review decision

Add a separate notion of whether an inspection should be reviewed or marked uninspectable. This is useful when image quality collapses, the reference population is unfamiliar, or models disagree.

Possible experiments include independently trained model ensembles, a shadow model, and prediction sensitivity to carefully chosen transformations. [Lakshminarayanan et al., Deep Ensembles](https://arxiv.org/abs/1612.01474) provides a foundation for ensemble uncertainty. Repeating the same deterministic checkpoint does not create an ensemble. Transformation disagreement measures sensitivity; it is not automatically calibrated uncertainty, and transforms must preserve the part's valid geometry and defect label.

Calibration must be evaluated under shift. [Ovadia et al., Can You Trust Your Model's Uncertainty?](https://papers.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html) documents limitations of calibration under changed data conditions. For Forge, evaluate selective risk versus retained inspection coverage and review workload on held-out shifts.

Conformal outlier thresholds are another experiment using separate calibration data. Their usual guarantees require assumptions such as exchangeability; correlated conveyor frames and distribution shift require additional treatment. A conformal p-value is not a defect probability, and ordinary conformal calibration does not guarantee safety under arbitrary shift. See [Angelopoulos and Bates, A Gentle Introduction to Conformal Prediction](https://arxiv.org/abs/2107.07511).

**My assessment:** promising after the label pipeline exists. Start in shadow mode, without changing production accept/reject decisions.

### E. Weight, activation, and model-integrity analysis

For a model revision, record layer weight norms, quantiles, sparsity, finite-value checks, and selected singular-value diagnostics. Run these on model load or offline. Include non-parameter buffers and preprocessing settings in the model identity. Use a checkpoint digest and a fixed canary set to detect unexpected deployment changes.

Weight histograms discard structure: different arrangements of the same values can have identical histograms and different behavior. Layer statistics are therefore clues, not evidence that two models are functionally equivalent. A histogram across one checkpoint's scalar weights also differs from a Bayesian distribution over possible model parameters.

Activation distributions on reference and current images are more directly relevant to incoming data. Across model revisions, compare activations on the **same canary images**. Centered kernel alignment is one representation-comparison method; see [Kornblith et al., Similarity of Neural Network Representations Revisited](https://proceedings.mlr.press/v97/kornblith19a.html). Representation similarity still needs task-level performance checks.

If Forge later supports training, fine-tuning, pruning, or quantization, add parameter-update ratios, gradient statistics, and forgetting checks on earlier product categories. Those belong to offline model development and release evaluation.

**My assessment:** build provenance and canary checks early. Treat deeper parameter analysis as a secondary research track rather than the first live drift detector.

### Additional valuable extensions

| Extension | Practical value | Evidence required |
| --- | --- | --- |
| Coverage-aware labeling | Select diverse unfamiliar examples and known weak slices for review | Compare against random labeling; retain random audits to avoid selection bias |
| Controlled counterfactual replay | Re-run the same part with changed lighting, blur, orientation, or compression | Label-preserving interventions and paired performance comparisons |
| Spatial coverage monitoring | Detect shifts in where parts and anomalies appear | Product registration or robust ROI handling; geometry changes can invalidate position-specific references |
| Shadow-model comparison | Compare EfficientAD with PatchCore, PaDiM, or another encoder without replacing the live model | Fair training/calibration splits, comparable operating points, and latency/memory measurements |
| Reference-coverage and batch analysis | Recognize a valid recipe change or a new manufacturing batch | Recipe metadata and approved baseline versions; a new batch is not automatically a defect |

## 5. Experimental design that would make the work credible

### Data and splits

Start with one correctly matched product/model pair. Build separate training/reference, calibration, method-selection, and final test partitions. Audit overlap with the pretrained checkpoint's training data where provenance permits. If its training split is unknown, disclose that limitation and seek an independent holdout.

Split by original image or physical part, acquisition batch, and time where available. All corrupted variants of an image stay in the same partition. Replaying a file a thousand times does not provide a thousand independent examples. The current scripted anomaly schedule also does not estimate factory defect prevalence.

Keep both reviewed nominal references and a labeled defect evaluation set. Join labels through stable sample identities, distinguishing dataset labels, engineer corrections, and synthetic intervention metadata. Predictions must never serve as their own ground truth.

Distinguish the new monitor's calibration from EfficientAD's existing feature/map normalization and image-level or pixel-level decision thresholds. Freeze and version all of them independently. Audit which postprocessing runs in Forge's direct forward call before comparing its outputs with publisher evaluation results; sharing the same checkpoint name is insufficient.

### Test conditions and controls

| Condition | What it tests |
| --- | --- |
| Clean nominal parts and real defects | Basic false-positive rate and defect recall |
| Gradual and abrupt blur/noise/lighting changes | Detection delay, robustness, and physical-fault attribution |
| Same-quality unfamiliar product or layout | Feature-based sensitivity beyond optical thresholds |
| Harmless recipe/view changes | False alerts from legitimate variation |
| Higher real-defect prevalence | Whether a changing score distribution is mistaken for a malfunctioning model |
| Pure injected processing delay | Timing should change without an intentional image-distribution change |
| Backend outage followed by replay | Duplicate or delayed transport must not manufacture a population shift |
| Checkpoint or preprocessing change | Model/reference version mismatch detection |
| Near-black or otherwise uninspectable frames | Whether the system requests review instead of claiming reliable inspection |

Evaluate combinations as well as isolated corruptions. Some extreme transformations remove visible defect evidence; report those cases separately and define the expected uninspectable/review behavior.

Compare optical thresholds, score-only monitoring, simple feature statistics, feature two-sample tests, spatial diagnostics, and their combinations. Ablate each added signal. Measure performance at matched false-alert budgets so a more sensitive method cannot win just by notifying more often.

### Metrics

Report image-level AUROC and precision-recall performance, plus defect recall and false positives at an explicitly chosen operating point. For localization, use reviewed masks and region-aware metrics such as AUPRO where appropriate. Separate physical-quality alerts from product-defect decisions.

For monitoring, report false alert episodes per normal operating hour or per thousand unique parts, missed shifts, detection delay in samples and source time, and duplicate notifications per episode. For review policies, report retained coverage, error among retained decisions, and review volume. Include slice counts and uncertainty intervals, using resampling units that respect dependence.

Do not repeatedly test overlapping windows with an uncorrected significance threshold and call the resulting notifications statistically controlled. Calibrate the complete sequential policy on held-out normal streams. Where formal tests are used, their null assumptions, dependence treatment, multiplicity, and calibration must be specified. A cooldown reduces notification volume; it does not repair invalid statistics.

## 6. How this could fit Forge

The proposed flow is:

```text
Part ROI and versioned preprocessing
  -> normal inference + bounded sampled feature/map summaries
  -> reference comparison over valid source windows
  -> monitoring state and notification policy
  -> research dashboard and reviewed examples

Ground-truth labels join frame identities later for performance evaluation.
```

Keep feature collection close to inference. Perform heavier comparisons in a bounded worker or offline analysis path. Record sample drops and incomplete windows; an unavailable monitor should say unknown. Monitor source-time windows using unique payload/sample identities. Backend arrival bursts after an outage must not be interpreted as changes in what the camera saw.

A research observation needs model/checkpoint identity, feature-extractor version, preprocessing/redaction version, product/recipe, reference ID, window identity, valid sample count, capture ordering, effect size, test/calibration version, and optional reviewed-label association. A reference learned from one embedding or normalization version cannot silently be reused with another.

Use a frozen, approved baseline and quarantine candidate updates. Automatically learning a baseline from whatever the model currently calls normal can absorb defects and hide gradual failure.

Give distribution monitors their own window size, stride, minimum valid sample count, minimum effect size, and calibration policy. The existing five-second and 5% optical-alert rules are notification tools, not a statistical definition of multivariate drift. Use a calibrated monitoring statistic and its own policy before sending events through a state machine.

Start with an explicit sampling and resource budget. For illustration, 128 float32 feature values use 512 bytes before metadata; that arithmetic does not establish runtime cost. At the demo's configured 1 FPS, a 64-unique-frame window already requires roughly a minute before any extra confirmation. Distribution monitoring cannot promise the response time of a per-frame optical rule. Measure p50/p95 latency overhead, throughput, memory, storage, and sync traffic on the actual edge hardware.

Minimize retained data: use manufacturing ROIs, bounded summaries, and approved redacted examples. Embeddings and activations can retain information about their inputs; they should not automatically be treated as anonymous. Reference banks and review collections need explicit access and retention policies.

## 7. Suggested sequence and research contribution

| Stage | Deliverable | Gate before proceeding |
| --- | --- | --- |
| 1. Trustworthy evaluation | Model provenance, category routing, sample/label identities, independent splits | Reproducible results on one correctly matched product/model pair |
| 2. First research prototype | Teacher-feature distance, score distributions, and a labeled failure atlas | Adds useful detection or diagnosis at a matched false-alert budget |
| 3. Model-specific study | Branch-map summaries and local/global feature comparisons | Ablation demonstrates value beyond optical and score-only baselines |
| 4. Review policy | Calibrated review/abstention in shadow mode | Reduced retained error with acceptable review workload on held-out shifts |
| 5. Generalization | Multiple products, batches, cameras, and controlled model revisions | Results survive genuinely new operating conditions |

Established drift tests, feature encoders, and dashboards are useful engineering foundations. A stronger research contribution would establish whether **bounded, privacy-conscious, model-internal monitoring can separate acquisition problems, unfamiliar production inputs, and real defects at a practical edge cost**.

Pre-register falsifiable hypotheses: whether embeddings improve detection beyond scalar scores; whether branch/spatial summaries improve attribution; and whether a review policy lowers missed-defect risk at a fixed review budget. Publish negative results if the added machinery fails to outperform simple baselines.

My preferred first deliverable is a focused **Model Distribution and Failure Analysis Lab** for PCB1: correctly identified checkpoint, a fixed nominal reference, sampled teacher features, current/reference distributions, nearest reviewed examples, and labeled error slices. That would answer useful operational questions while giving the deeper research a defensible experimental foundation.
