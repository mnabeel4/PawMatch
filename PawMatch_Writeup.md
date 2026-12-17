# PawMatch — Sponsor matching for animal shelters

A rescue can have a compelling case and a limited sponsor pool. PawMatch helps decide when a match is likely to change a visitor’s decision to donate. A supporter can still donate directly when a match is unavailable. The demo accepts new campaign inputs, scores them in the browser, and generates a simulated receipt showing the supporter’s gift, sponsor contribution and total for the shelter.

## Who pays and how shelters receive funds

Supporters choose their own gift amount. A local business or corporate sponsor could fund a capped match pool in exchange for an aggregate impact report showing the gifts matched, campaigns supported and sponsor budget spent. The demo offers a 1:1 match up to RM10 per gift and starts with a RM50 pool. A RM25 qualifying gift produces a simulated RM35 receipt. The demo processes no money, collects no payment details and uses fictional campaigns.

In a pilot, a verified shelter or its approved fiscal partner would receive the donor’s payment through its payment provider. The sponsor would commit a fixed budget to that beneficiary. A verified, settled payment would trigger a match credit against the sponsor ledger. A reviewer would reconcile credits and releases against provider receipts. Rescuers without an approved payment account could participate through a verified beneficiary. Refunds would reverse match credits and reduce the reported amount raised. The prototype simulates checkout, settlement, sponsor debits and receipts.

## Model and reproducibility

The notebook generates 60,000 synthetic visits with 50/50 randomized match offers. Inputs include campaign urgency, fraction funded, campaign type and whether the visitor is returning. One regularized logistic model with offer-feature interactions estimates donation probability with and without a match. The difference determines offer eligibility. Training uses the first 36,000 visits, and the next 6,000 determine the 75th-percentile offer threshold. The final 18,000 visits contain modest simulated drift and are held out from training and threshold fitting. Neither the model nor the app scrapes or queries PetFinder.my.

We estimate policy performance on the same holdout with inverse propensity weighting, using the known offer assignment probability of 0.5. Random matching and urgency-first matching offer the same number of matches as PawMatch on that holdout. Because gifts and redemptions differ, the policies do not spend equal sponsor amounts. Sponsor funds and incremental donor gifts are reported separately.

| Policy | Donor gifts / 1,000 visits | Sponsor credits / 1,000 visits | Incremental donor gifts |
| --- | ---: | ---: | ---: |
| No match | RM865.01 | RM0 | RM0 |
| Random offers | RM1,075.22 | RM148.35 | RM210.21 |
| Urgency first | RM1,177.93 | RM211.00 | RM312.91 |
| PawMatch | RM1,424.33 | RM350.80 | RM559.32 |

The synthetic holdout ROC AUC was 0.7113 and the Brier score was 0.04331 versus 0.04499 for a training-prevalence baseline. A paired bootstrap estimates RM559.32 more donor gifts per 1,000 visits versus no match, with a 95% interval of RM419.66–698.86. These results reflect the modeled donor behavior in one simulator. They cannot establish live donor lift, sponsor demand or equal-spend superiority. The highest predicted-probability bin averages 14.4% predicted versus 11.6% observed. The policy offers matches to 77.6% of returning visitors and 3.3% of new visitors, a gap to investigate before launch.

## Equal-budget stress test

A separate simulator-only benchmark froze each ranking and set the cutoff using simulator probabilities to spend the same expected RM150 per 1,000 visits. The table excludes sponsor credits and shows incremental donor MYR. This tests sensitivity to assumptions and is separate from the deployed threshold policy.

| Simulated response | Random | Urgency first | PawMatch ranking |
| --- | ---: | ---: | ---: |
| Original effect | 182.15 | 232.68 | 277.72 |
| Weaker effect | 70.31 | 99.34 | 123.71 |
| New visitors respond more | 140.82 | 201.42 | 8.88 |
| No match effect | 0.00 | 0.00 | 0.00 |

The relative performance depends on which visitors respond to a match. The zero-effect control generates no incremental donor gifts. This supports testing equal sponsor caps in a randomized partner pilot before any live rollout.

## Unit economics and pilot

The static demo runs inference in the browser. On a free static hosting tier such as Cloudflare Pages, the estimated monthly hosting and inference cost is US$0 per 1,000 active users, excluding an optional domain. A pilot can reserve RM25 per 1,000 active users for the ledger, event storage and monitoring. Illustrative assumptions for 1,000 visitors with one visit each are 3.5% conversion, an RM25 average gift and an RM10 match on 30% of gifts. That yields RM875 in gifts and RM105 in sponsor contributions. At an assumed 3% plus RM1 per gift, processing would cost RM61.25. After RM25 of infrastructure the illustrative amount reaching beneficiaries would be RM893.75, assuming the pilot deducts operating and payment costs from donations. Fees and sponsor commitment must be confirmed. Staff time, refunds, taxes, sponsor payout fees and domain costs are excluded. The scenario is a budget estimate, separate from the simulated holdout.

The public-facing prototype needs no paid API keys and cannot spend money. A live pilot should use verified campaign accounts, signed provider webhooks, idempotent event IDs, server-side sponsor budget reservations, rate limits, and manual review of suspicious repeat gifts and refunds. Match decisions should use verified campaign urgency and logged first-party events. Pressing a button or replaying an event would never earn a payout.

A shelter pilot would randomize eligible visitors between the model and an urgency-first policy under equal, separately enforced sponsor caps. It would log assignment, eligibility, settlement, refunds and sponsor spend. The primary outcome would be net donor MYR per eligible visitor. Sponsor spend, first-time visitor exposure and net MYR for the beneficiary would be reported alongside it. An exploration allocation would preserve coverage for weaker segments and provide data for recalibration.

Static hosting pricing reference  
https://developers.cloudflare.com/pages/functions/pricing/
