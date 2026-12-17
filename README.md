# PawMatch

**Sponsor-matched fundraising for animal shelters.** PawMatch estimates when a limited sponsor match could encourage a visitor to donate. It runs the model in the browser, so the prototype requires no API keys, inference server, or paid model calls.

Built for the [PetFinder.my AI Fur Good hackathon](https://www.kaggle.com/competitions/petfinder-ai-fur-good).

[Hosted demo](https://pawmatch-fur-good.beadedfeast32.chatgpt.site) · The local setup below also works if the hosted preview requires access.

## Try it locally

From the repository root, use Python 3.11 or later to serve the included site and model.

```bash
python -m http.server 8000 --directory dist
```

Open [localhost:8000](http://localhost:8000). Enter a campaign, choose its urgency, funding progress, campaign type and visitor type, then click **Evaluate campaign**. Enter a gift amount and click **Simulate donation**.

The demo starts with a **RM50 sponsor pool** and offers a **1:1 match up to RM10** on qualifying gifts. A qualifying RM25 gift produces a receipt for RM35. When the pool runs out, visitors can still simulate a direct gift. The pool is local to the open page. Campaigns, payments, match credits and receipts are simulated.

## How the model works

Regularized logistic regression estimates donation probability under two conditions, with and without a sponsor match. The difference between those estimates determines match eligibility, subject to the remaining sponsor budget. The browser scores inputs using the coefficients in `dist/model.json`.

```bash
python -m pip install -r requirements.txt
python train.py
```

Training regenerates the simulator, prints validation results, and writes `dist/model.json`. The companion notebook, `PawMatch_Validation.ipynb`, is included in the submission kit. It runs end to end without downloading data and adds the equal-budget stress test.

## Validation

The experiment used 60,000 synthetic visits with randomized match offers. It used 36,000 visits for training, 6,000 for threshold selection, and 18,000 for final evaluation. Held-out ROC AUC was **0.7113**, and the Brier score was **0.04331**, compared with **0.04499** for the training-prevalence baseline.

In the separate equal-budget stress test, all three policies used an expected **RM150 in sponsor credits per 1,000 visits**. The figures below are incremental donor gifts per 1,000 visits, excluding sponsor credits.

| Simulated response | Random offers | Urgency first | PawMatch ranking |
| --- | ---: | ---: | ---: |
| Original effect | RM182.15 | RM232.68 | **RM277.72** |
| Weaker effect | RM70.31 | RM99.34 | **RM123.71** |
| First-time visitors respond more | RM140.82 | **RM201.42** | RM8.88 |
| No match effect | RM0.00 | RM0.00 | RM0.00 |

The ranking is sensitive to shifts in who responds to a match. These results describe simulated behavior. A live pilot would randomize visitors under equal sponsor caps and measure settled donations, refunds, and offer exposure for new and returning visitors.

## Repository layout

| Path | Purpose |
| --- | --- |
| `dist/index.html`, `dist/style.css` | Campaign and checkout interface |
| `dist/app.mjs` | Campaign inputs, sponsor pool, and simulated receipts |
| `dist/model.mjs`, `dist/model.json` | Browser scoring and trained model coefficients |
| `train.py`, `requirements.txt` | Synthetic data generation, validation, and model export |

## Deployment

Publish the contents of `dist/` on a static host. Browser inference makes no external model calls. A live fundraising integration would also need a verified beneficiary, a payment provider, confirmed settlement events, and a server-side sponsor ledger to enforce caps and reconcile refunds.
