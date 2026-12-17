export function probabilities(model, features) {
  return [0, 1].map(offer => {
    const row = [...features, offer, ...features.map(value => value * offer)];
    const score = model.weights.reduce((total, weight, i) => total + weight * row[i], model.bias);
    return 1 / (1 + Math.exp(-score));
  });
}

export function shouldOffer(model, withoutMatch, withMatch, remainingCents) {
  const uplift = withMatch - withoutMatch;
  return remainingCents > 0 && uplift > 0 && uplift >= model.threshold;
}

export function matchAmount(giftCents, capCents, remainingCents, offered) {
  return offered ? Math.min(giftCents, capCents, remainingCents) : 0;
}
