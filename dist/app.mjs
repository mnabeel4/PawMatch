import { probabilities, shouldOffer, matchAmount } from './model.mjs';

const get = id => document.getElementById(id);
const money = cents => new Intl.NumberFormat('en-MY', { style: 'currency', currency: 'MYR' }).format(cents / 100);
const percent = x => (100 * x).toFixed(1) + '%';
const poolLimit = 5000;
const campaign = get('campaign');
const checkout = get('checkout');
const pay = get('pay');
const modelResponse = await fetch('./model.json').catch(() => null);
let model;
try {
  if (!modelResponse?.ok) throw new Error('Model unavailable');
  model = await modelResponse.json();
} catch {
  get('decision').textContent = 'The model could not load. Reload to try again.';
}
let pool = poolLimit;
let current;

function details(rows) {
  const list = document.createElement('dl');
  for (const [label, value] of rows) {
    const term = document.createElement('dt');
    const description = document.createElement('dd');
    term.textContent = label;
    description.textContent = value;
    list.append(term, description);
  }
  return list;
}

function scoreCampaign() {
  const data = new FormData(campaign);
  const title = data.get('title').trim();
  if (!title) {
    campaign.elements.title.setCustomValidity('Enter a campaign name.');
    campaign.elements.title.reportValidity();
    return;
  }
  const features = [Number(data.get('urgency')) / 100, Number(data.get('progress')) / 100,
    Number(data.get('returning')), Number(data.get('medical'))];
  const [withoutMatch, withMatch] = probabilities(model, features);
  const open = features[1] < 1;
  const offered = open && shouldOffer(model, withoutMatch, withMatch, pool);
  current = { title, offered };
  get('donation-title').textContent = title;
  get('funded').value = features[1] * 100;
  get('progress-label').textContent = percent(features[1]) + ' of campaign goal funded';
  const message = document.createElement('strong');
  message.textContent = !open ? 'Campaign goal already reached' : offered
    ? 'Sponsor match available up to ' + money(Math.min(pool, model.matchCents))
    : pool ? 'Direct donation available' : 'Sponsor pool exhausted · Direct donation available';
  get('decision').replaceChildren(message, details([
    ['Without a match', percent(withoutMatch)],
    ['With a match', percent(withMatch)],
    ['Estimated change', (100 * (withMatch - withoutMatch)).toFixed(1) + ' percentage points'],
  ]));
  get('receipt').hidden = true;
  get('pool').textContent = 'Simulated sponsor pool remaining · ' + money(pool);
  pay.disabled = !open;
}

campaign.addEventListener('input', () => {
  campaign.elements.title.setCustomValidity('');
  pay.disabled = true;
  get('decision').textContent = 'Evaluate the edited campaign before continuing.';
  get('receipt').hidden = true;
});
campaign.addEventListener('submit', event => {
  event.preventDefault();
  if (model) scoreCampaign();
});
checkout.addEventListener('submit', event => {
  event.preventDefault();
  if (pay.disabled || !current) return;
  const gift = Math.round(100 * Number(checkout.elements.amount.value));
  if (!Number.isSafeInteger(gift) || gift < 100 || gift > 500000) return;
  const matched = matchAmount(gift, model.matchCents, pool, current.offered);
  pool -= matched;
  pay.disabled = true;
  const heading = document.createElement('strong');
  heading.textContent = 'Simulated receipt · ' + current.title;
  get('receipt').replaceChildren(heading, details([
    ['Supporter gift', money(gift)], ['Sponsor contribution', money(matched)],
    ['Total for the shelter', money(gift + matched)],
  ]));
  get('receipt').hidden = false;
  get('pool').textContent = 'Simulated sponsor pool remaining · ' + money(pool);
});
get('reset').addEventListener('click', () => {
  pool = poolLimit;
  campaign.elements.title.setCustomValidity('');
  campaign.reset();
  checkout.reset();
  if (model) scoreCampaign();
});
if (model) {
  scoreCampaign();
  const validation = model.validation;
  for (const [value, label] of [[validation.roc_auc.toFixed(2), 'Holdout ROC AUC'],
    [money(Math.round(validation.policies.PawMatch.incremental_donor_rm_per_1000 * 100)), 'Incremental donor gifts per 1,000 simulated visits'],
    ['0', 'Paid inference calls per visit']]) {
    const item = document.createElement('div');
    const amount = document.createElement('strong');
    const description = document.createElement('span');
    item.className = 'metric';
    amount.textContent = value;
    description.textContent = label;
    item.append(amount, description);
    get('metrics').append(item);
  }
}
