# English manuscript source draft

**Source draft only. Results, abstract outcome sentences and the final conclusion await actual terminal R8 measurements. This is not a completed deliverable.**

## Working title

Equal-Budget Search for Timing-Constrained SHA256 Synthesis: A Single-Seed Pilot

## Research question and contribution

Synthesis settings influence both design quality and the time needed to observe it. Under a fixed compute allowance, a method that improves area per evaluation can still make slower progress in elapsed time. This study compares Random, constrained GP-EI and constrained GP-EI/E[T] on one fixed SHA256 RTL, library, clock target and finite effort domain. It evaluates the observed tradeoff without assuming a winner in advance.

The contribution is a reproducible experimental comparison with actual tool results, explicit failure costs and one independent confirmation of each method's observed winner. The present scope is seed 11 and a single design. It does not establish statistical superiority across seeds, generalize to other designs or complete the earlier three-seed Random C protocol.

## Actual implementation methods

Each method obtains its own fresh MMM and HHH controls, then admits up to twelve unseen configurations from the same frozen 36-point space. Random consumes the frozen seed-11 order. The two BO variants share independent area and reported-slack Gaussian processes with covariance exp(-0.5 times categorical Hamming distance), unit amplitude and diagonal noise variance 1e-6. Hyperparameters remain fixed. Responses use observed-mean and population-standard-deviation normalization with declared minimum scales: 1% of mean area, 5 ps for slack and 0.1 for log runtime.

Both BO variants use expected area improvement weighted by the predicted probability of nonnegative slack. The runtime-aware variant divides by the posterior mean of full-trial wall time under a lognormal model. This differs from the expected inverse-duration treatment in Snoek et al.; it is the practical EI/E[T] variant specified in the project proposal. The scalar-slack feasibility probability is uncalibrated.

Actual valid PPA and full-top equivalence determine eligibility. Predictions cannot create a feasible result. Failed output never supplies a zero area; failed/censored trials remain charged but do not train the runtime model. The run stops without a feasible fresh MMM. A single fresh confirmation reruns the observed winner, using the frozen area/slack consistency limits, with no reranking or fallback after failure.

## Experimental cost and reproducibility

The main curve uses owner search-phase elapsed time at each completed observation, including selection, transport and parsing. Each method receives the same 5400-second search work allowance and separate 300-second tail, plus a 3900-second confirmation-phase allowance. These are limits rather than measured use. A dashed curve extension to the common work-budget endpoint carries forward the last measured incumbent and represents no new experiment.

The report keeps actual per-trial wall, native wall, native CPU, phase charges and confirmation costs distinct. The nested measurements are not summed together. Prior R7 results and the R8 HME preparatory run do not provide free historical training samples. Failure, timing infeasibility, invalid evidence and never-run cases have distinct meanings and remain visible.

## Results to insert from actual data

The PDF and slides will read terminal campaign rows. They will include best feasible library_area versus actual cumulative search elapsed time, counts of valid/infeasible/other outcomes, search/confirmation measurements, and independently confirmed area and WNS. The text will describe ties as ties. It will not replace missing values with zero or use confirmation data as though it were known during selection.

## Limitations

The method order is fixed rather than randomized, so time-of-day and shared-host load can affect runtime. One seed provides no estimate of across-seed variance. The fixed kernel, finite effort space and uncalibrated feasibility model are modeling choices, not universal BO behavior. A reported zero WNS provides no positive-headroom claim. Area remains library_area because no supported conversion has been established. Logic synthesis, model qualification and LEC do not establish placement/routing, physical sign-off or silicon validation.

## References and final editing

Use the primary sources in [PRIMARY_SOURCE_GUIDANCE_ZH.md](../../research/PRIMARY_SOURCE_GUIDANCE_ZH.md) and the renderer's numbered bibliography. Fit the formal final report within the course's six-page maximum and prepare the separate classroom presentation. Replace this draft's results section only with measured outcomes, preserving incomplete cases.

