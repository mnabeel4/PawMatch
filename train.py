"""Train and validate PawMatch. No external data, API, or credentials required."""
import json
from pathlib import Path

import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

SEED = 81
FEATURES = ["urgency", "progress", "returning", "medical"]
OFFER_RATE = .25
MATCH_CENTS = 1000


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def design(x, offer):
    offer = np.broadcast_to(offer, len(x))
    return np.column_stack([x, offer, x * offer[:, None]])


def generate(seed=SEED, n=60000):
    rng = np.random.default_rng(seed)
    urgency = rng.beta(2, 2, n)
    progress = rng.beta(1.8, 2.8, n)
    returning = rng.binomial(1, .29, n)
    medical = rng.binomial(1, .45, n)
    x = np.column_stack([urgency, progress, returning, medical])
    # One randomized offer per simulated visitor, with 50% propensity.
    offer = rng.binomial(1, .5, n)
    late = np.arange(n) >= int(.7 * n)
    baseline = -4.15 + .8 * returning + .75 * progress + .3 * medical + .25 * urgency
    baseline -= late * .12
    uplift_logit = -.38 + 1.3 * urgency - .78 * progress + .75 * returning + .39 * medical
    uplift_logit += .24 * np.sin(np.pi * urgency) - late * .15
    outcome = rng.binomial(1, sigmoid(baseline + offer * uplift_logit))
    # Gross donor contribution excludes the sponsor credit. Amount is sampled independently
    # of offer assignment after conversion, an explicit simulator assumption.
    amount = outcome * np.minimum(100, np.round(rng.lognormal(np.log(23), .50, n), 2))
    return x, offer, outcome, amount


def evaluate(seed=SEED):
    x, offer, outcome, amount = generate(seed)
    train_stop, valid_stop = 36000, 42000
    model = LogisticRegression(max_iter=1000)
    model.fit(design(x[:train_stop], offer[:train_stop]), outcome[:train_stop])
    valid = x[train_stop:valid_stop]
    score = lambda rows: model.predict_proba(design(rows, 1))[:, 1] - model.predict_proba(design(rows, 0))[:, 1]
    threshold = float(np.quantile(score(valid), 1 - OFFER_RATE))
    test = x[valid_stop:]
    actual = offer[valid_stop:]
    observed = outcome[valid_stop:]
    donor = amount[valid_stop:]
    match = np.minimum(donor, MATCH_CENTS / 100)
    predicted = model.predict_proba(design(test, actual))[:, 1]
    rng = np.random.default_rng(seed + 1)
    ranked = (score(test) >= threshold) & (score(test) > 0)
    n_offers = int(ranked.sum())
    urgent_first = np.zeros(len(test), dtype=bool)
    urgent_first[np.argsort(-test[:, 0])[:n_offers]] = True
    random = np.zeros(len(test), dtype=bool)
    random[rng.choice(len(test), n_offers, replace=False)] = True
    none = np.zeros(len(test), dtype=bool)
    baseline = 2 * (actual == 0) * donor
    bootstrap = rng.integers(0, len(test), (300, len(test)))
    policies = {}
    for name, policy in [("No match", none), ("Random offers", random),
                         ("Urgency first", urgent_first), ("PawMatch", ranked)]:
        weight = 2 * (policy == actual)
        supporter = weight * donor
        sponsor = weight * policy * match
        delta = supporter - baseline
        lo, hi = np.quantile(delta[bootstrap].mean(axis=1) * 1000, [.025, .975])
        policies[name] = {
            "offer_rate": float(policy.mean()),
            "donor_rm_per_1000": round(float(supporter.mean() * 1000), 2),
            "sponsor_rm_per_1000": round(float(sponsor.mean() * 1000), 2),
            "incremental_donor_rm_per_1000": round(float(delta.mean() * 1000), 2),
            "incremental_donor_95ci": [round(float(lo), 2), round(float(hi), 2)],
        }
    comparisons = {}
    for name, alternative in [("Random offers", random), ("Urgency first", urgent_first)]:
        paired_difference = 2 * ((ranked == actual).astype(int) - (alternative == actual).astype(int)) * donor
        lo, hi = np.quantile(paired_difference[bootstrap].mean(axis=1) * 1000, [.025, .975])
        comparisons[name] = [round(float(paired_difference.mean() * 1000), 2), round(float(lo), 2), round(float(hi), 2)]
    groups = {}
    for name, keep in [("New visitors", test[:, 2] == 0), ("Returning visitors", test[:, 2] == 1),
                       ("Medical campaigns", test[:, 3] == 1), ("Other campaigns", test[:, 3] == 0)]:
        groups[name] = {"n": int(keep.sum()), "deposit_rate": round(float(observed[keep].mean()), 4),
                        "offer_rate": round(float(ranked[keep].mean()), 4),
                        "brier": round(float(brier_score_loss(observed[keep], predicted[keep])), 5)}
    monotone_observed, monotone_predicted = calibration_curve(observed, predicted, n_bins=5, strategy="quantile")
    result = {
        "source": "Synthetic randomized-offer simulator", "seed": seed,
        "training_count": train_stop, "calibration_count": valid_stop - train_stop, "test_count": len(test),
        "roc_auc": round(float(roc_auc_score(observed, predicted)), 4),
        "brier": round(float(brier_score_loss(observed, predicted)), 5),
        "brier_prevalence_baseline": round(float(brier_score_loss(observed, np.full(len(test), outcome[:train_stop].mean()))), 5),
        "log_loss": round(float(log_loss(observed, predicted)), 5),
        "calibration_pairs_predicted_observed": np.round(np.column_stack([monotone_predicted, monotone_observed]), 4).tolist(),
        "policies": policies, "paired_donor_gain_vs_baselines_mean_low_high": comparisons, "groups": groups,
    }
    export = {
        "features": FEATURES, "bias": float(model.intercept_[0]), "weights": model.coef_[0].tolist(),
        "threshold": threshold, "matchCents": MATCH_CENTS, "validation": result,
        "parity": [{"features": row.tolist(), "probabilities": model.predict_proba(
            design(np.array([row, row]), np.array([0, 1])))[:, 1].tolist()} for row in test[:5]],
    }
    return export


if __name__ == "__main__":
    artifact = evaluate()
    Path("dist").mkdir(exist_ok=True)
    Path("dist/model.json").write_text(json.dumps(artifact, indent=2) + "\n")
    print(json.dumps(artifact["validation"], indent=2))
