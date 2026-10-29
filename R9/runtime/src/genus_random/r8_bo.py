"""Small deterministic GP/EI selector for the finite R8 pilot domain.

Standard library only. Hyperparameters are fixed, not fitted to R7 history.
Both BO methods share area/feasibility models; only cost-aware divides by the
posterior mean of full-trial wall time under a log-runtime GP.
"""
import math
import statistics

FIELDS = ('syn_generic_effort', 'syn_map_effort', 'syn_opt_effort')
MODEL = {'kernel': 'exp(-0.5 * Hamming_distance)', 'amplitude': 1.0,
         'noise_variance': 1e-6, 'length_scale': 1.0,
         'response_standardization': 'observed mean/population standard deviation',
         'feasibility': 'Gaussian worst-setup-slack >= 0; final eligibility uses all exact PPA/proof rules',
         'runtime_target': 'log(complete_trial_wall_seconds)',
         'calibrated_feasibility_probability': False}


def key(configuration):
    return tuple(configuration[name] for name in FIELDS)


def kernel(left, right):
    return math.exp(-0.5 * sum(a != b for a, b in zip(key(left), key(right))))


def _cholesky(matrix):
    n = len(matrix); lower = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            value = matrix[i][j] - sum(lower[i][k] * lower[j][k] for k in range(j))
            if i == j:
                if value <= 0:
                    raise ValueError('GP covariance is not positive definite')
                lower[i][j] = math.sqrt(value)
            else:
                lower[i][j] = value / lower[j][j]
    return lower


def _forward(lower, values):
    result = []
    for i, value in enumerate(values):
        result.append((value - sum(lower[i][j] * result[j] for j in range(i))) / lower[i][i])
    return result


def _backward(lower, values):
    result = [0.0] * len(values)
    for i in reversed(range(len(values))):
        result[i] = (values[i] - sum(lower[j][i] * result[j] for j in range(i + 1, len(values)))) / lower[i][i]
    return result


def predict(configurations, values, candidates, *, minimum_scale):
    if not values or len(values) != len(configurations) or any(not math.isfinite(x) for x in values):
        raise ValueError('Finite actual observations required by GP')
    mean = statistics.mean(values)
    scale = max(statistics.pstdev(values), minimum_scale)
    matrix = [[kernel(a, b) + (MODEL['noise_variance'] if i == j else 0.0)
               for j, b in enumerate(configurations)] for i, a in enumerate(configurations)]
    lower = _cholesky(matrix)
    alpha = _backward(lower, _forward(lower, [(x - mean) / scale for x in values]))
    result = []
    for candidate in candidates:
        covariance = [kernel(candidate, old) for old in configurations]
        projected = _forward(lower, covariance)
        variance = max(0.0, 1.0 - sum(x * x for x in projected)) * scale * scale
        result.append((mean + scale * sum(x * y for x, y in zip(covariance, alpha)), variance))
    return result


def normal_cdf(value):
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def expected_improvement(best, mean, variance):
    if variance <= 1e-24:
        return max(0.0, best - mean)
    sigma = math.sqrt(variance); z = (best - mean) / sigma
    return max(0.0, (best - mean) * normal_cdf(z) + sigma * math.exp(-0.5*z*z) / math.sqrt(2*math.pi))


def select(method, domain, observations):
    """Return one exact unseen point plus every acquisition value used to rank."""
    if method not in ('bo', 'cost_aware'):
        raise ValueError('Only the two declared BO methods use this selector')
    if len({key(x) for x in domain}) != len(domain):
        raise ValueError('Duplicate search-space configuration')
    consumed = {key(row['configuration']) for row in observations}
    candidates = sorted([x for x in domain if key(x) not in consumed], key=key)
    valid = [x for x in observations if x['classification'] in ('valid_feasible', 'valid_infeasible')]
    feasible = [x for x in valid if x['eligible']]
    if not candidates or not feasible:
        raise ValueError('Unseen configurations and an actual feasible incumbent required')
    xs = [x['configuration'] for x in valid]
    areas = [x['area_library_area'] for x in valid]
    slacks = [x['worst_setup_slack_s'] for x in valid]
    if any(x <= 0 or not math.isfinite(x) for x in areas):
        raise ValueError('Failed observations cannot supply zero or invented area')
    area_predictions = predict(xs, areas, candidates, minimum_scale=max(statistics.mean(areas)*0.01, 1e-12))
    slack_predictions = predict(xs, slacks, candidates, minimum_scale=5e-12)
    # Predict completion cost, not time to a failure/cutoff. Every failed cost
    # remains consumed in the owner/report, but censored/invalid trials never
    # become completed-runtime training samples.
    timed = [x for x in valid if x.get('terminal') is True and x.get('execution_status') == 'completed'
             and x.get('preservation_status') == 'pass' and x.get('complete_wall_s', 0) > 0]
    times = [x['complete_wall_s'] for x in timed]
    if any(not math.isfinite(x) for x in times):
        raise ValueError('Full-trial runtime must be finite')
    runtime_predictions = predict([x['configuration'] for x in timed], [math.log(x) for x in times],
                                  candidates, minimum_scale=0.1)
    best = min(x['area_library_area'] for x in feasible); rows = []
    for candidate, (mu, var), (slack_mu, slack_var), (time_mu, time_var) in zip(
            candidates, area_predictions, slack_predictions, runtime_predictions):
        probability = normal_cdf(slack_mu / math.sqrt(slack_var)) if slack_var > 0 else float(slack_mu >= 0)
        ei = expected_improvement(best, mu, var)
        expected_time = math.exp(min(700.0, time_mu + time_var / 2))
        constrained_ei = ei * probability
        score = constrained_ei / expected_time if method == 'cost_aware' else constrained_ei
        rows.append({'configuration': candidate, 'area_mean': mu, 'area_variance': var,
            'slack_mean_s': slack_mu, 'slack_variance_s2': slack_var, 'feasibility_probability': probability,
            'expected_improvement_area': ei, 'expected_full_trial_s': expected_time,
            'constrained_expected_improvement': constrained_ei, 'score': score})
    winner = min(rows, key=lambda row: (-row['score'], key(row['configuration'])))
    return {'method': method, 'configuration': winner['configuration'], 'model': MODEL,
            'observed_run_ids': [x['run_id'] for x in observations], 'best_feasible_area': best,
            'runtime_observed_run_ids': [x['run_id'] for x in timed],
            'tie_break': 'lexicographic configuration tuple', 'candidates': rows}
